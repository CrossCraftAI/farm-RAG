"""Food Traceability List (FTL) membership lookup.

Derives whether a self-reported crop/product type is on the FTL, so the exemption
engine can resolve ``handlesFtlFood`` from a lead-gen survey that asks about crops
rather than FTL status directly. Data: ``shared/ftl-categories.json``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Iterable, List

_FTL_PATH = Path(__file__).resolve().parents[2] / "shared" / "ftl-categories.json"


@lru_cache(maxsize=1)
def _categories() -> list[dict]:
    return json.loads(_FTL_PATH.read_text(encoding="utf-8"))["categories"]


def ftl_category_for(crop: str) -> str | None:
    """Return the FTL category id a crop/product string maps to, or None."""
    text = crop.strip().lower()
    if not text:
        return None
    for category in _categories():
        if any(keyword in text for keyword in category["keywords"]):
            return category["id"]
    return None


def crops_on_ftl(crops: Iterable[str]) -> List[str]:
    """Return the distinct FTL category ids covered by the given crops."""
    found: list[str] = []
    for crop in crops:
        category = ftl_category_for(crop)
        if category and category not in found:
            found.append(category)
    return found
