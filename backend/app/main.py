"""BrainBuilder FastAPI app.

Local-first nootropic superstack engine: RDKit cheminformatics + CNS MPO + BBB,
UL-based safety with a mechanism-interaction graph, GPU/heuristic docking, and a
combinatorial superstack optimizer over a curated, citation-backed compound DB.

Educational/research tool. NOT medical advice. AI-generated and may contain errors.
"""
from __future__ import annotations

import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import chem, docking, safety, scoring, store, superstack
from .models import DockRequest, OptimizeRequest, StackRequest

DISCLAIMER = (
    "BrainBuilder is an educational/research tool. It is AI-generated and may contain "
    "errors. Nothing here is medical advice. Compound doses are theoretical study ranges, "
    "not recommendations. Supplements can interact with medications and health conditions. "
    "Docking/BES scores are exploratory heuristics, not measures of real-world efficacy. "
    "Consult a qualified healthcare professional before taking any supplement."
)

app = FastAPI(title="BrainBuilder", version="0.1.0", description=DISCLAIMER)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _enrich(compound: dict) -> dict:
    """Attach computed cheminformatics + per-compound safety to a stored compound."""
    out = dict(compound)
    out["chem"] = chem.analyze(compound.get("smiles"))
    out["safe_max"] = safety.safe_max(compound)
    out["dose_fraction"] = safety.dose_fraction(compound)
    return out


@app.get("/")
def root():
    return {
        "name": "BrainBuilder",
        "version": "0.1.0",
        "disclaimer": DISCLAIMER,
        "docking": docking.capabilities(),
        "counts": {"compounds": len(store.compounds()), "targets": len(store.targets())},
    }


@app.get("/disclaimer")
def disclaimer():
    return {"disclaimer": DISCLAIMER}


@app.get("/capabilities")
def capabilities():
    return docking.capabilities()


@app.get("/compounds")
def list_compounds(category: str | None = None):
    items = store.compounds()
    if category:
        items = [c for c in items if c.get("category") == category]
    return {"count": len(items), "compounds": [_enrich(c) for c in items]}


@app.get("/compounds/{compound_id}")
def get_compound(compound_id: str):
    c = store.compound_by_id(compound_id)
    if not c:
        raise HTTPException(404, f"Unknown compound '{compound_id}'")
    enriched = _enrich(c)
    # also dock it against the ship panel for a single-compound view
    if c.get("dockable") and c.get("smiles"):
        enriched["docking"] = docking.dock_against_panel(c["smiles"], store.ship_target_ids())
    return enriched


@app.get("/targets")
def list_targets():
    return {"count": len(store.targets()), "targets": store.targets(), "docking": docking.capabilities()}


@app.get("/synergy-graph")
def synergy_graph():
    """Network of compounds: green edges = documented synergies, yellow/red edges =
    pairwise interaction risks from the safety engine. Powers the synergy graph view."""
    import itertools

    from .superstack import KNOWN_SYNERGIES

    comps = store.compounds()
    nodes = [{
        "id": c["id"], "name": c["name"], "category": c["category"],
        "grade": c["evidence_grade"], "dockable": c["dockable"],
        "tags": c.get("mechanism_tags", []),
    } for c in comps]

    edges = []
    seen = set()
    for combo, mult in KNOWN_SYNERGIES.items():
        ids = sorted(combo)
        if len(ids) == 2:
            edges.append({"source": ids[0], "target": ids[1], "type": "synergy", "weight": mult, "severity": "green"})
            seen.add((ids[0], ids[1]))

    rank = {"green": 0, "yellow": 1, "red": 2}
    rules = store.interactions_doc()
    for a, b in itertools.combinations(comps, 2):
        ev = safety.evaluate_stack([a, b], rules)
        if ev["interactions"]:
            top = max(ev["interactions"], key=lambda r: rank[r["severity"]])
            key = tuple(sorted((a["id"], b["id"])))
            if top["severity"] in ("yellow", "red"):
                edges.append({"source": a["id"], "target": b["id"], "type": "risk",
                              "severity": top["severity"], "title": top["title"]})
    return {"nodes": nodes, "edges": edges,
            "counts": {"synergy": sum(e["type"] == "synergy" for e in edges),
                       "risk": sum(e["type"] == "risk" for e in edges)}}


@app.post("/dock/precompute")
def precompute(background: bool = True):
    """Dock the whole dockable library x prepared receptors with REAL Vina, in parallel,
    filling the disk cache. Returns immediately when background=True."""
    caps = docking.capabilities()
    if caps["mode"] != "real":
        raise HTTPException(400, "No real docking engine / prepared receptors available.")
    compounds = store.compounds()
    targets = [t for t in store.ship_target_ids() if docking.receptor_ready(t)]
    if background:
        if docking._precompute_state["running"]:
            return {"status": "already running", "state": docking.capabilities()["precompute"]}
        threading.Thread(target=docking.precompute, args=(compounds, targets), daemon=True).start()
        return {"status": "started", "targets": targets}
    return docking.precompute(compounds, targets)


@app.get("/dock/precompute/status")
def precompute_status():
    return docking.capabilities()["precompute"]


@app.get("/docking-matrix")
def docking_matrix():
    """Compound x ship-target affinity matrix for the heatmap. Uses cached docking."""
    target_ids = store.ship_target_ids()
    rows = []
    for c in store.compounds():
        if not (c.get("dockable") and c.get("smiles")):
            continue
        res = docking.dock_against_panel(c["smiles"], target_ids)
        rows.append({
            "id": c["id"],
            "name": c["name"],
            "category": c["category"],
            "best_affinity": res["best_affinity"],
            "affinities": {t: res["per_target"][t]["affinity"] for t in target_ids},
        })
    rows.sort(key=lambda r: r["best_affinity"] if r["best_affinity"] is not None else 0)
    targets = [{"id": t, "name": next((x["name"] for x in store.targets() if x["id"] == t), t)} for t in target_ids]
    return {"targets": targets, "rows": rows, "mode": docking.capabilities()["mode"]}


@app.post("/dock")
def dock(req: DockRequest):
    c = store.compound_by_id(req.compound_id)
    if not c:
        raise HTTPException(404, f"Unknown compound '{req.compound_id}'")
    if not (c.get("dockable") and c.get("smiles")):
        raise HTTPException(400, f"'{req.compound_id}' is not a dockable discrete molecule")
    targets = req.target_ids or store.ship_target_ids()
    return {"compound": c["id"], **docking.dock_against_panel(c["smiles"], targets, allow_compute=True)}


@app.post("/score-stack")
def score_stack(req: StackRequest):
    members = []
    for cid in req.compound_ids:
        c = store.compound_by_id(cid)
        if not c:
            raise HTTPException(404, f"Unknown compound '{cid}'")
        members.append(c)
    affinities = {}
    for m in members:
        if m.get("dockable") and m.get("smiles"):
            affinities[m["id"]] = docking.dock_against_panel(m["smiles"], store.ship_target_ids())["best_affinity"]
    return superstack.score_stack(members, affinities)


@app.post("/optimize")
def optimize(req: OptimizeRequest):
    pool = None
    if req.pool:
        pool = [store.compound_by_id(cid) for cid in req.pool]
        pool = [c for c in pool if c]
    return superstack.optimize(
        min_size=req.min_size,
        max_size=req.max_size,
        top_n=req.top_n,
        require_green=req.require_green,
        pool=pool,
    )
