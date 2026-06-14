"""RDKit cheminformatics: descriptors, CNS MPO score, and a BBB-penetration heuristic.

CNS MPO follows Wager et al. (ACS Chem Neurosci 2010) - six desirability functions
summed to 0-6; >=4.0 indicates a high probability of CNS penetration.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

from rdkit import Chem
from rdkit.Chem import Crippen, Descriptors, Lipinski, rdMolDescriptors


def _mol(smiles: Optional[str]):
    if not smiles:
        return None
    return Chem.MolFromSmiles(smiles)


def _hump(x: float, lo_zero: float, lo_one: float, hi_one: float, hi_zero: float) -> float:
    """Trapezoidal desirability: 0 below lo_zero, ramps to 1 across [lo_zero,lo_one],
    1 across [lo_one,hi_one], ramps back to 0 across [hi_one,hi_zero]."""
    if x <= lo_zero or x >= hi_zero:
        return 0.0
    if lo_one <= x <= hi_one:
        return 1.0
    if x < lo_one:
        return (x - lo_zero) / (lo_one - lo_zero)
    return (hi_zero - x) / (hi_zero - hi_one)


def _mono_decr(x: float, one_below: float, zero_above: float) -> float:
    """Monotonic decreasing desirability: 1 at/below one_below, 0 at/above zero_above."""
    if x <= one_below:
        return 1.0
    if x >= zero_above:
        return 0.0
    return (zero_above - x) / (zero_above - one_below)


@lru_cache(maxsize=2048)
def descriptors(smiles: Optional[str]) -> Optional[dict]:
    """Core RDKit descriptors relevant to CNS drug-likeness."""
    mol = _mol(smiles)
    if mol is None:
        return None
    return {
        "mw": round(Descriptors.MolWt(mol), 2),
        "clogp": round(Crippen.MolLogP(mol), 2),
        "tpsa": round(Descriptors.TPSA(mol), 2),
        "hbd": Lipinski.NumHDonors(mol),
        "hba": Lipinski.NumHAcceptors(mol),
        "rotatable_bonds": Descriptors.NumRotatableBonds(mol),
        "aromatic_rings": rdMolDescriptors.CalcNumAromaticRings(mol),
        "heavy_atoms": mol.GetNumHeavyAtoms(),
        "fraction_csp3": round(rdMolDescriptors.CalcFractionCSP3(mol), 3),
    }


@lru_cache(maxsize=2048)
def cns_mpo(smiles: Optional[str]) -> Optional[dict]:
    """CNS MPO score (0-6). pKa term is approximated from the most-basic-nitrogen
    heuristic since RDKit lacks a robust pKa predictor; flagged in the output."""
    d = descriptors(smiles)
    if d is None:
        return None

    # ClogD ~ ClogP for non-ionizable; we approximate ClogD with ClogP (transparent simplification).
    t_clogp = _mono_decr(d["clogp"], one_below=3.0, zero_above=5.0)
    t_clogd = _mono_decr(d["clogp"], one_below=2.0, zero_above=4.0)
    t_mw = _mono_decr(d["mw"], one_below=360.0, zero_above=500.0)
    t_tpsa = _hump(d["tpsa"], lo_zero=20.0, lo_one=40.0, hi_one=90.0, hi_zero=120.0)
    t_hbd = _mono_decr(d["hbd"], one_below=0.5, zero_above=3.5)

    # crude basic-pKa proxy: count basic nitrogens; more basic centres -> lower desirability
    mol = _mol(smiles)
    basic_n = sum(
        1 for a in mol.GetAtoms()
        if a.GetSymbol() == "N" and a.GetTotalNumHs() >= 0 and not a.GetIsAromatic()
    )
    approx_pka = 6.0 + 1.5 * basic_n  # heuristic
    t_pka = _mono_decr(approx_pka, one_below=8.0, zero_above=10.0)

    total = t_clogp + t_clogd + t_mw + t_tpsa + t_hbd + t_pka
    return {
        "score": round(total, 2),
        "max": 6.0,
        "cns_likely": total >= 4.0,
        "components": {
            "clogp": round(t_clogp, 2),
            "clogd_approx": round(t_clogd, 2),
            "mw": round(t_mw, 2),
            "tpsa": round(t_tpsa, 2),
            "hbd": round(t_hbd, 2),
            "pka_approx": round(t_pka, 2),
        },
        "pka_note": "pKa term approximated from basic-nitrogen count; not a measured value.",
    }


@lru_cache(maxsize=2048)
def bbb_heuristic(smiles: Optional[str]) -> Optional[dict]:
    """Rule-based BBB-penetration likelihood (TPSA<90, MW<450, logP 1-3, HBD<=3).
    Returns a 0-1 score = fraction of rules passed, plus per-rule detail."""
    d = descriptors(smiles)
    if d is None:
        return None
    rules = {
        "tpsa_lt_90": d["tpsa"] < 90,
        "mw_lt_450": d["mw"] < 450,
        "logp_1_to_3": 1.0 <= d["clogp"] <= 3.0,
        "hbd_le_3": d["hbd"] <= 3,
        "rotatable_le_8": d["rotatable_bonds"] <= 8,
    }
    passed = sum(rules.values())
    return {
        "score": round(passed / len(rules), 2),
        "rules": rules,
        "verdict": "likely" if passed >= 4 else ("borderline" if passed == 3 else "unlikely"),
    }


@lru_cache(maxsize=512)
def analyze(smiles: Optional[str]) -> Optional[dict]:
    """Full cheminformatics bundle for one molecule (cached)."""
    if not smiles:
        return None
    d = descriptors(smiles)
    if d is None:
        return None
    return {
        "descriptors": d,
        "cns_mpo": cns_mpo(smiles),
        "bbb": bbb_heuristic(smiles),
    }
