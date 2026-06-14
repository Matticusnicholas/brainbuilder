"""Loads the curated JSON data layer and provides lookup helpers."""
from __future__ import annotations

import json
import os
from functools import lru_cache

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def _load(name: str) -> dict:
    with open(os.path.join(DATA_DIR, name), "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def compounds_doc() -> dict:
    return _load("compounds.json")


@lru_cache(maxsize=1)
def targets_doc() -> dict:
    return _load("targets.json")


@lru_cache(maxsize=1)
def interactions_doc() -> dict:
    return _load("interactions.json")


def compounds() -> list:
    return compounds_doc()["compounds"]


def targets() -> list:
    return targets_doc()["targets"]


def ship_target_ids() -> list:
    return [t["id"] for t in targets() if t.get("ship")]


@lru_cache(maxsize=256)
def compound_by_id(cid: str) -> dict | None:
    for c in compounds():
        if c["id"] == cid:
            return c
    return None
