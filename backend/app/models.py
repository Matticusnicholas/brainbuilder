"""Pydantic request/response schemas."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class StackRequest(BaseModel):
    compound_ids: list[str] = Field(..., description="IDs of compounds in the stack")
    doses: dict[str, float] = Field(default_factory=dict, description="Optional per-compound dose overrides")


class OptimizeRequest(BaseModel):
    min_size: int = 2
    max_size: int = 4
    top_n: int = 10
    require_green: bool = False
    pool: Optional[list[str]] = Field(default=None, description="Restrict the search to these compound IDs")


class DockRequest(BaseModel):
    compound_id: str
    target_ids: Optional[list[str]] = None
