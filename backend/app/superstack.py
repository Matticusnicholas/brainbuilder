"""Superstack optimizer.

Searches combinations of compounds (default size 2-4) to maximise a synergy-adjusted
group BES subject to hard safety constraints (no RED interaction, no UL breach, total
caffeine <=400 mg). This is the combinatorial brute-force the GPU docking pre-compute
feeds: docking affinities are computed once per compound and reused across combinations.

Honest framing: a high group score means "plausible, safe, evidence-leaning combination
worth a human expert's attention" - not a validated formulation.
"""
from __future__ import annotations

import itertools
from typing import Optional

from . import docking, safety, scoring, store

# Documented/known synergies get a small bonus; mechanistic-clash gets nothing extra.
KNOWN_SYNERGIES = {
    frozenset({"caffeine", "l-theanine"}): 1.15,   # the canonical evidence-backed stack
    frozenset({"caffeine", "l-tyrosine"}): 1.05,
    frozenset({"omega-3-dha", "citicoline"}): 1.05,
    frozenset({"omega-3-dha", "phosphatidylserine"}): 1.05,
}


def _group_safety(members: list) -> dict:
    return safety.evaluate_stack(members, store.interactions_doc())


def _synergy_multiplier(ids: frozenset) -> float:
    mult = 1.0
    for combo, bonus in KNOWN_SYNERGIES.items():
        if combo.issubset(ids):
            mult *= bonus
    # diversity bonus: stacks that hit several distinct mechanism categories
    return mult


def _group_safety_dosed(members: list, doses: Optional[dict]) -> dict:
    return safety.evaluate_stack(members, store.interactions_doc(), doses=doses)


def score_stack(members: list, affinities: Optional[dict] = None, doses: Optional[dict] = None) -> dict:
    """Score one specific stack at the given per-compound doses (defaults to typical)."""
    sft = _group_safety_dosed(members, doses)
    ids = frozenset(m["id"] for m in members)
    per = []
    dose_map = {}
    raw_total = 0.0
    for m in members:
        best_aff = (affinities or {}).get(m["id"])
        dose = (doses or {}).get(m["id"], m.get("dose", {}).get("typical"))
        dose_map[m["id"]] = {"dose": dose, "unit": m.get("dose", {}).get("unit")}
        cb = scoring.compound_bes(m, sft["safety_score"], best_aff, dose=dose)
        per.append({"id": m["id"], "name": m["name"], **cb})
        raw_total += cb["bes"]
    mult = _synergy_multiplier(ids)
    group_bes = round((raw_total / len(members)) * mult, 1)
    return {
        "members": [m["id"] for m in members],
        "group_bes": group_bes,
        "synergy_multiplier": round(mult, 3),
        "safety": sft,
        "per_compound": per,
        "doses": dose_map,
    }


def _dose_candidates(c: dict) -> list:
    """A few dose points to test, never exceeding the strictest UL."""
    d = c.get("dose", {})
    lo, typ, hi = d.get("min"), d.get("typical"), d.get("max")
    smax = safety.safe_max(c)
    pts = set()
    raw = [lo, (lo + typ) / 2 if (lo and typ) else None, typ, hi]
    for v in raw:
        if v is None:
            continue
        if smax is not None and v > smax:
            v = smax  # cap at the upper limit
        pts.add(round(v, 3))
    return sorted(pts) or ([typ] if typ else [])


def optimize_doses(members: list, affinities: Optional[dict] = None, max_combos: int = 400) -> dict:
    """Grid-search per-compound doses to maximise group BES while staying safe.
    Ascending candidate order + first-best keep => returns the LOWEST dose that achieves
    the best score (no benefit from over-dosing), and trims shared-limit breaches."""
    import itertools

    grids = [_dose_candidates(m) for m in members]
    # guard against blow-up: if too many combos, keep only [min(cap), typical] per compound
    if grids and _prod_size(grids) > max_combos:
        grids = [[g[0], g[-1]] if len(g) > 1 else g for g in grids]

    best = None
    for combo in itertools.product(*grids):
        doses = {m["id"]: dv for m, dv in zip(members, combo)}
        sc = score_stack(members, affinities, doses)
        if sc["safety"]["overall_flag"] == "red":
            continue
        if best is None or sc["group_bes"] > best["group_bes"]:
            best = sc
    # fall back to typical doses if every dose combo was red
    return best or score_stack(members, affinities)


def _prod_size(grids: list) -> int:
    n = 1
    for g in grids:
        n *= max(1, len(g))
    return n


def _precompute_affinities(candidates: list, target_ids: list) -> dict:
    """Dock every candidate once against the panel; reuse across all combinations.
    This is the step the GPU brute-forces on the 4090."""
    aff = {}
    for c in candidates:
        if c.get("dockable") and c.get("smiles"):
            aff[c["id"]] = docking.dock_against_panel(c["smiles"], target_ids)["best_affinity"]
        else:
            aff[c["id"]] = None
    return aff


def optimize(
    min_size: int = 2,
    max_size: int = 4,
    top_n: int = 10,
    require_green: bool = False,
    pool: Optional[list] = None,
) -> dict:
    """Brute-force search for the best safe superstacks."""
    candidates = pool or [c for c in store.compounds()]
    target_ids = store.ship_target_ids()
    affinities = _precompute_affinities(candidates, target_ids)

    results = []
    evaluated = 0
    for size in range(min_size, max_size + 1):
        for combo in itertools.combinations(candidates, size):
            evaluated += 1
            members = list(combo)
            sc = score_stack(members, affinities)
            flag = sc["safety"]["overall_flag"]
            if flag == "red":
                continue
            if require_green and flag != "green":
                continue
            results.append(sc)

    results.sort(key=lambda r: r["group_bes"], reverse=True)
    top = results[:top_n]

    # refine the finalists: search dose combinations for the optimal daily dose of each
    members_by_id = {c["id"]: c for c in candidates}
    refined = []
    for r in top:
        members = [members_by_id[mid] for mid in r["members"]]
        refined.append(optimize_doses(members, affinities))
    refined.sort(key=lambda r: r["group_bes"], reverse=True)

    return {
        "evaluated": evaluated,
        "returned": len(refined),
        "docking_mode": docking.capabilities()["mode"],
        "top_stacks": refined,
    }
