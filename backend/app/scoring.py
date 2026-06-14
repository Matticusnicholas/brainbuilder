"""Composite Brain-Enhancement Score (BES).

BES = 100 * (w_evid*EVID + w_safe*SAFE + w_bbb*BBB + w_dock*DOCK)

All sub-scores are 0-1 and surfaced individually so the number is auditable.
The score is a transparent heuristic for exploration - NOT a measure of real-world
efficacy. Evidence and safety deliberately dominate the weighting.
"""
from __future__ import annotations

from typing import Optional

from . import chem

DEFAULT_WEIGHTS = {"evid": 0.35, "safe": 0.30, "bbb": 0.20, "dock": 0.15}

_EVID_MAP = {"A": 1.0, "B": 0.8, "C": 0.4, "D": 0.15}


def evidence_score(grade: str) -> float:
    return _EVID_MAP.get((grade or "D").upper(), 0.15)


def dose_response(compound: dict, dose: Optional[float]) -> float:
    """Saturating dose-response: benefit rises with dose up to the studied effective
    (typical) dose, then plateaus. Below typical, benefit scales down (floor 0.2).
    Transparent stand-in for a real dose-response curve."""
    typ = compound.get("dose", {}).get("typical")
    if not typ or not dose:
        return 1.0
    return max(0.2, min(1.0, dose / typ))


def dock_score(best_affinity: Optional[float]) -> float:
    """Map a Vina ΔG (kcal/mol, more negative = stronger) onto 0-1.
    -6 -> 0, -12 -> 1. None -> 0."""
    if best_affinity is None:
        return 0.0
    return max(0.0, min(1.0, (-best_affinity - 6.0) / (12.0 - 6.0)))


def bbb_score(smiles: Optional[str]) -> float:
    b = chem.bbb_heuristic(smiles)
    return b["score"] if b else 0.0


def compound_bes(
    compound: dict,
    safety_score: float,
    best_affinity: Optional[float] = None,
    weights: Optional[dict] = None,
    dose: Optional[float] = None,
) -> dict:
    w = weights or DEFAULT_WEIGHTS
    evid = evidence_score(compound.get("evidence_grade")) * dose_response(compound, dose)
    bbb = bbb_score(compound.get("smiles"))
    dock = dock_score(best_affinity)
    bes = 100.0 * (w["evid"] * evid + w["safe"] * safety_score + w["bbb"] * bbb + w["dock"] * dock)
    return {
        "bes": round(bes, 1),
        "subscores": {
            "evidence": round(evid, 3),
            "safety": round(safety_score, 3),
            "bbb": round(bbb, 3),
            "docking": round(dock, 3),
        },
        "weights": w,
    }
