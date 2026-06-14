"""Safety engine: per-compound dose-fraction vs the strictest upper limit,
plus a mechanism-tag interaction graph that flags dangerous stacks.

Dose fraction f = dose / SafeMax, where SafeMax = min(UL_US, UL_EFSA) when an
official UL exists. GREEN f<=0.5, YELLOW 0.5<f<=1.0, RED f>1.0. A RED interaction
rule hard-caps the stack safety to 0 regardless of doses.
"""
from __future__ import annotations

from typing import Optional

GREEN, YELLOW, RED = "green", "yellow", "red"
_RANK = {GREEN: 0, YELLOW: 1, RED: 2}


def worst(*flags: str) -> str:
    return max(flags, key=lambda f: _RANK.get(f, 0)) if flags else GREEN


def safe_max(compound: dict) -> Optional[float]:
    """Strictest authoritative upper limit (min of US and EFSA ULs). None if no UL."""
    s = compound.get("safety", {})
    uls = [s.get("ul_us"), s.get("ul_efsa")]
    uls = [u for u in uls if isinstance(u, (int, float))]
    return min(uls) if uls else None


def dose_fraction(compound: dict, dose: Optional[float] = None) -> dict:
    """Fraction of the safe ceiling a given dose represents."""
    s = compound.get("safety", {})
    if dose is None:
        dose = compound.get("dose", {}).get("typical")
    smax = safe_max(compound)
    if smax is None or dose is None:
        return {
            "dose": dose,
            "safe_max": smax,
            "fraction": None,
            "flag": GREEN if smax is None else YELLOW,
            "note": "No official Tolerable Upper Intake Level; dose judged on study range." if smax is None else "",
        }
    frac = dose / smax
    flag = GREEN if frac <= 0.5 else (YELLOW if frac <= 1.0 else RED)
    return {
        "dose": dose,
        "safe_max": smax,
        "unit": s.get("unit"),
        "fraction": round(frac, 3),
        "flag": flag,
        "note": f"{round(frac * 100)}% of the strictest upper limit ({smax} {s.get('unit')}).",
    }


def _matches(rule: dict, tag_counts: dict, present_tags_per_compound: list) -> bool:
    tags = rule["tags"]
    min_count = rule.get("min_count", 2)
    if rule.get("match") == "cross":
        # need at least one compound for each listed tag, across >=min_count compounds total
        have = [any(t in c for c in present_tags_per_compound) for t in tags]
        if not all(have):
            return False
        involved = sum(1 for c in present_tags_per_compound if any(t in c for t in tags))
        return involved >= min_count
    # default: a single tag appearing on >=min_count compounds
    total = sum(tag_counts.get(t, 0) for t in tags)
    return total >= min_count


def evaluate_stack(compounds: list, rules_doc: dict, doses: Optional[dict] = None) -> dict:
    """Evaluate a list of compound dicts as a stack.

    Returns per-compound dose flags, fired interaction rules, total caffeine, and
    an overall traffic-light flag with a 0-1 safety score for the BES.
    """
    doses = doses or {}
    per_compound = []
    tags_per_compound = []
    tag_counts: dict = {}
    caffeine_mg = 0.0

    for c in compounds:
        df = dose_fraction(c, doses.get(c["id"]))
        per_compound.append({"id": c["id"], "name": c["name"], **df})
        tags = set(c.get("mechanism_tags", []))
        tags_per_compound.append(tags)
        for t in tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1
        if c["id"] == "caffeine":
            caffeine_mg += doses.get("caffeine", c.get("dose", {}).get("typical", 0)) or 0

    fired = []
    for rule in rules_doc.get("rules", []):
        if _matches(rule, tag_counts, tags_per_compound):
            fired.append({
                "id": rule["id"],
                "severity": rule["severity"],
                "title": rule["title"],
                "detail": rule["detail"],
            })

    # global caps (caffeine)
    for cap in rules_doc.get("global_caps", []):
        if cap["id"] == "caffeine-total" and caffeine_mg > cap["max"]:
            fired.append({
                "id": cap["id"],
                "severity": cap["severity"],
                "title": "Total caffeine over limit",
                "detail": f"{round(caffeine_mg)} mg caffeine exceeds the {cap['max']} mg/day cap.",
            })

    dose_flags = [p["flag"] for p in per_compound]
    rule_flags = [f["severity"] for f in fired]
    overall = worst(*(dose_flags + rule_flags)) if (dose_flags or rule_flags) else GREEN

    # safety sub-score for BES: 1 - max dose fraction, hard 0 on any RED
    max_frac = max([p["fraction"] for p in per_compound if p["fraction"] is not None], default=0.0)
    safe_score = 0.0 if overall == RED else max(0.0, 1.0 - max_frac)

    return {
        "overall_flag": overall,
        "safety_score": round(safe_score, 3),
        "per_compound": per_compound,
        "interactions": fired,
        "caffeine_mg": round(caffeine_mg),
    }
