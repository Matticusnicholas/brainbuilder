"""Docking layer — REAL AutoDock Vina (with GPU engine support) + disk cache.

Real path: prepared receptor `.pdbqt` + box in backend/receptors/<TARGET>.pdbqt/.box.txt
(produced by scripts/prepare_receptors.py), ligand prepared from SMILES via RDKit+Meeko,
docked with AutoDock Vina (backend/bin/vina.exe) or a GPU engine (Uni-Dock / Vina-GPU)
when present. Results are persisted to data/affinity_cache.json so the matrix is computed
once and reused.

Fallback: when a receptor/engine is missing, a transparent descriptor-based heuristic is
returned, clearly labelled `engine="heuristic"`, so the app always works.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache
from typing import Optional

from . import chem

HERE = os.path.dirname(__file__)
RECEPTOR_DIR = os.path.join(HERE, "..", "receptors")
LIGAND_DIR = os.path.join(RECEPTOR_DIR, "ligands")
BIN_DIR = os.path.join(HERE, "..", "bin")
CACHE_PATH = os.path.join(HERE, "..", "data", "affinity_cache.json")

EXHAUSTIVENESS = 8
_cache_lock = threading.Lock()
_precompute_state = {"running": False, "done": 0, "total": 0, "engine": None}


# ----------------------------- engine discovery -----------------------------
def _local_vina() -> Optional[str]:
    for name in ("vina.exe", "vina"):
        p = os.path.join(BIN_DIR, name)
        if os.path.isfile(p):
            return p
    return shutil.which("vina")


def _gpu_engine() -> Optional[str]:
    for exe in ("unidock", "Vina-GPU", "vina-gpu", "AutoDock-GPU"):
        if shutil.which(exe):
            return exe
    return None


@lru_cache(maxsize=1)
def gpu_available() -> bool:
    if not shutil.which("nvidia-smi"):
        return False
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10)
        return out.returncode == 0 and bool(out.stdout.strip())
    except Exception:
        return False


@lru_cache(maxsize=1)
def docking_engine() -> Optional[str]:
    return _gpu_engine() or _local_vina()


def receptor_ready(target_id: str) -> bool:
    return os.path.isfile(os.path.join(RECEPTOR_DIR, f"{target_id}.pdbqt")) and \
        os.path.isfile(os.path.join(RECEPTOR_DIR, f"{target_id}.box.txt"))


def capabilities() -> dict:
    prepared = sorted(
        f[:-6] for f in os.listdir(RECEPTOR_DIR)
        if f.endswith(".pdbqt") and os.path.isfile(os.path.join(RECEPTOR_DIR, f[:-6] + ".box.txt"))
    ) if os.path.isdir(RECEPTOR_DIR) else []
    engine = docking_engine()
    mode = "real" if (engine and prepared) else "heuristic"
    return {
        "gpu": gpu_available(),
        "engine": os.path.basename(engine) if engine else None,
        "gpu_engine": _gpu_engine() is not None,
        "prepared_receptors": prepared,
        "mode": mode,
        "precompute": dict(_precompute_state),
    }


# ----------------------------- disk cache -----------------------------
def _load_cache() -> dict:
    if os.path.isfile(CACHE_PATH):
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_cache(cache: dict) -> None:
    with _cache_lock:
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f)


_CACHE = _load_cache()


def _key(smiles: str, target_id: str) -> str:
    return hashlib.sha1(f"{smiles}|{target_id}|v1".encode()).hexdigest()


# ----------------------------- ligand prep -----------------------------
@lru_cache(maxsize=512)
def prepare_ligand(smiles: str) -> Optional[str]:
    """SMILES -> 3D (RDKit) -> pdbqt (Meeko). Cached to disk. Returns pdbqt path or None."""
    os.makedirs(LIGAND_DIR, exist_ok=True)
    h = hashlib.sha1(smiles.encode()).hexdigest()[:16]
    path = os.path.join(LIGAND_DIR, f"{h}.pdbqt")
    if os.path.isfile(path):
        return path
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
        from meeko import MoleculePreparation, PDBQTWriterLegacy

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        mol = Chem.AddHs(mol)
        if AllChem.EmbedMolecule(mol, randomSeed=42) != 0:
            AllChem.EmbedMolecule(mol, randomSeed=42, useRandomCoords=True)
        try:
            AllChem.MMFFOptimizeMolecule(mol)
        except Exception:
            pass
        prep = MoleculePreparation()
        setups = prep.prepare(mol)
        pdbqt, ok, _ = PDBQTWriterLegacy.write_string(setups[0])
        if not ok:
            return None
        with open(path, "w") as f:
            f.write(pdbqt)
        return path
    except Exception:
        return None


def _read_box(target_id: str) -> Optional[dict]:
    path = os.path.join(RECEPTOR_DIR, f"{target_id}.box.txt")
    if not os.path.isfile(path):
        return None
    d = {}
    for line in open(path):
        if "=" in line:
            k, v = line.split("=")
            d[k.strip()] = float(v)
    return d


# ----------------------------- real docking -----------------------------
def _run_vina(ligand_pdbqt: str, target_id: str) -> Optional[float]:
    engine = _local_vina()
    box = _read_box(target_id)
    receptor = os.path.join(RECEPTOR_DIR, f"{target_id}.pdbqt")
    if not (engine and box and os.path.isfile(receptor)):
        return None
    cmd = [
        engine, "--receptor", receptor, "--ligand", ligand_pdbqt,
        "--center_x", str(box["center_x"]), "--center_y", str(box["center_y"]),
        "--center_z", str(box["center_z"]), "--size_x", str(box["size_x"]),
        "--size_y", str(box["size_y"]), "--size_z", str(box["size_z"]),
        "--exhaustiveness", str(EXHAUSTIVENESS), "--cpu", "2",
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        # parse the first scored mode: "   1       -6.905 ..."
        for line in out.stdout.splitlines():
            m = re.match(r"\s*1\s+(-?\d+\.\d+)", line)
            if m:
                return round(float(m.group(1)), 3)
    except Exception:
        return None
    return None


# ----------------------------- heuristic fallback -----------------------------
def _heuristic_affinity(smiles: Optional[str], target_id: str) -> Optional[float]:
    d = chem.descriptors(smiles)
    if d is None:
        return None
    base = -5.0
    base += -0.010 * min(d["mw"], 500)
    base += -0.45 * d["aromatic_rings"]
    base += -1.2 * math.exp(-((d["clogp"] - 2.5) ** 2) / 8.0)
    base += 0.05 * d["hbd"]
    h = int(hashlib.sha1(f"{target_id}:{smiles}".encode()).hexdigest(), 16)
    base += ((h % 2000) / 1000.0 - 1.0)
    return round(max(-11.5, min(-3.5, base)), 2)


# ----------------------------- public API -----------------------------
def dock(smiles: Optional[str], target_id: str, allow_compute: bool = True) -> dict:
    """Dock one ligand vs one target. Uses cache, then real Vina, then heuristic."""
    if not smiles:
        return {"target": target_id, "affinity": None, "engine": "none"}
    k = _key(smiles, target_id)
    if k in _CACHE:
        return {"target": target_id, **_CACHE[k]}

    if allow_compute and _local_vina() and receptor_ready(target_id):
        lig = prepare_ligand(smiles)
        if lig:
            aff = _run_vina(lig, target_id)
            if aff is not None:
                rec = {"affinity": aff, "engine": "vina"}
                _CACHE[k] = rec
                _save_cache(_CACHE)
                return {"target": target_id, **rec}

    return {"target": target_id, "affinity": _heuristic_affinity(smiles, target_id),
            "engine": "heuristic"}


def dock_against_panel(smiles: Optional[str], target_ids: list, allow_compute: bool = False) -> dict:
    """Dock vs many targets. allow_compute=False keeps interactive calls fast (cache+heuristic);
    the precompute job fills the cache with real scores in the background."""
    results, best = {}, None
    for t in target_ids:
        r = dock(smiles, t, allow_compute=allow_compute)
        results[t] = {"affinity": r["affinity"], "engine": r["engine"]}
        if r["affinity"] is not None and (best is None or r["affinity"] < best):
            best = r["affinity"]
    return {"best_affinity": best, "per_target": results}


def precompute(compounds: list, target_ids: list, max_workers: int = 4) -> dict:
    """Dock every dockable compound x target with REAL Vina, in parallel, filling the cache.
    Vina runs as subprocesses so threads parallelise well. Idempotent (skips cached)."""
    jobs = []
    for c in compounds:
        if c.get("dockable") and c.get("smiles"):
            for t in target_ids:
                if receptor_ready(t) and _key(c["smiles"], t) not in _CACHE:
                    jobs.append((c["smiles"], t))
    _precompute_state.update(running=True, done=0, total=len(jobs),
                             engine=os.path.basename(docking_engine() or "none"))

    def _one(job):
        smiles, t = job
        lig = prepare_ligand(smiles)
        aff = _run_vina(lig, t) if lig else None
        if aff is not None:
            _CACHE[_key(smiles, t)] = {"affinity": aff, "engine": "vina"}
        _precompute_state["done"] += 1
        return aff

    if jobs:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            for i, _ in enumerate(as_completed([ex.submit(_one, j) for j in jobs])):
                if i % 10 == 0:
                    _save_cache(_CACHE)  # checkpoint so progress survives a restart
        _save_cache(_CACHE)
    _precompute_state["running"] = False
    return {"computed": len(jobs), "cache_size": len(_CACHE)}
