"""Map a Tally webhook submission (the FarmersFront lead-gen form) into the
deterministic engine's inputs plus a customer profile.

The live form asks about crops, revenue bands, and channels rather than the
engine's clean SurveyAnswers, so this is the translation layer. Keeping it here
(server-side, tested) means n8n only has to shuttle data and deliver results.

Conservative by design: where the form is ambiguous near the $25k threshold, we
never declare exemption — we leave the produce value unset so the engine treats
the operation as subject to the rule (the safe direction for a compliance tool).
"""

from __future__ import annotations

import re
from typing import Any, Optional

from fda_traceability_rag.ftl import crops_on_ftl

# Substrings used to locate each field by its (long) Tally label.
_LABELS = {
    "first_name": "first name",
    "last_name": "last name",
    "email": "email",                          # was "best email" — form label changed
    "phone": "phone number",
    "state": "state of your main farm",
    "farm_size": "farm size",
    "revenue": "annual produce sales",          # was "annual farm revenue" — form now asks produce-specific
    "crops": "main crop type",
    "volume_unit": "preferred unit",
    "volume_lbs": "shipping volume (lbs)",
    "volume_bushels": "shipping volume (bushels)",
    "steps": "which steps do you handle",
    "recordkeeping": "current recordkeeping method",
    "software": "farm management software",
    "channels": "distribution channel",
    "headache": "headache",
    "willingness_to_pay": "price feels fair",   # was "willing to pay", then "monthly price range"
    "rarely_consumed_raw": "rarely or never consumed raw",
    "farm_to_school": "school meal",
    "kill_step": "kill step",
    "other_crop": "other",                       # free-text when "Other" selected in crop multi-select;
                                                 # Tally sends fields in page order so the crop "Other"
                                                 # (page 2) appears before any channel "Other" (page 3)
}


def _resolve_value(field: dict[str, Any]) -> Any:
    """Resolve a Tally field value; map checkbox/choice option ids to their text."""
    value = field.get("value")
    options = field.get("options")
    if options and isinstance(value, list):
        by_id = {opt["id"]: opt.get("text", opt["id"]) for opt in options}
        return [by_id.get(v, v) for v in value]
    if options and isinstance(value, str):
        by_id = {opt["id"]: opt.get("text", opt["id"]) for opt in options}
        return by_id.get(value, value)
    return value


def _index_fields(fields: list[dict[str, Any]]) -> dict[str, Any]:
    """Build {logical_key: resolved_value} by matching field labels."""
    resolved = [(str(f.get("label", "")).lower(), _resolve_value(f)) for f in fields]
    out: dict[str, Any] = {}
    for key, needle in _LABELS.items():
        for label, value in resolved:
            if needle in label:
                out[key] = value
                break
    return out


def _as_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


_MULTIPLIER = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}


def _parse_money(token: str) -> Optional[float]:
    m = re.search(r"\$?\s*([\d,.]+)\s*([kmb])?", token.strip().lower())
    if not m:
        return None
    number = float(m.group(1).replace(",", ""))
    return number * _MULTIPLIER.get(m.group(2) or "", 1)


def revenue_band_max(band: Optional[str]) -> Optional[float]:
    """Upper bound of a revenue band, or None. '$1M – $5M' -> 5_000_000.

    Open-ended bands ('$5M+') return None (no finite max). We use the *max* so we
    never under-state revenue and therefore never falsely declare a farm exempt.
    """
    if not band:
        return None
    amounts = [a for a in (_parse_money(t) for t in re.split(r"[–-]", band)) if a is not None]
    if not amounts:
        return None
    if "+" in band and len(amounts) == 1:
        return None  # open-ended; treat as "not small"
    return max(amounts)


_CHANNEL_MAP = [
    ("direct to consumer", "direct_consumer"),
    ("farmers market", "direct_consumer"),
    ("csa", "direct_consumer"),
    ("farm stand", "direct_consumer"),
    ("wholesaler", "wholesale_distribution"),
    ("distributor", "wholesale_distribution"),
    ("grocery", "wholesale_distribution"),
    ("retail", "wholesale_distribution"),
    ("local grocery", "wholesale_distribution"),
    ("foodservice", "direct_to_rfe_restaurant"),
    ("restaurant", "direct_to_rfe_restaurant"),
    ("school", "direct_to_rfe_restaurant"),
    ("hospital", "direct_to_rfe_restaurant"),
    ("food processor", "wholesale_distribution"),
    ("manufacturer", "wholesale_distribution"),
]


def _map_channels(channels: list[str]) -> list[str]:
    out: list[str] = []
    for raw in channels:
        low = raw.lower()
        for needle, mapped in _CHANNEL_MAP:
            if needle in low and mapped not in out:
                out.append(mapped)
    return out


def map_submission(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return (answers_camel, profile) from a Tally webhook ``data`` object."""
    fields = data.get("fields", [])
    f = _index_fields(fields)

    crops = _as_list(f.get("crops"))
    # Merge "Other" free-text into crops so user-typed crops get FTL keyword checked.
    # Tally sends the "Other" INPUT_TEXT field right after the parent MULTI_SELECT.
    other_crop = f.get("other_crop")
    if other_crop and isinstance(other_crop, str) and other_crop.strip():
        crops.append(other_crop.strip())
    ftl_hits = crops_on_ftl(crops)
    if not crops:
        handles_ftl = "unsure"
    else:
        handles_ftl = "yes" if ftl_hits else "no"

    channels = _map_channels(_as_list(f.get("channels")))
    rev_max = revenue_band_max(f.get("revenue") if isinstance(f.get("revenue"), str) else None)
    # Only a band whose entire range is <= $25k can support the small-farm exemption.
    produce_avg = rev_max if (rev_max is not None and rev_max <= 25_000) else None
    # If the band is clearly above the threshold we still pass it through so the
    # rationale is accurate; otherwise leave it None (ambiguous -> not exempt).
    if produce_avg is None and rev_max is not None:
        produce_avg = rev_max  # > 25k, makes the small-farm rule cleanly fail

    # New exemption questions (added 2026-06-25 form update)
    rarely_raw = str(f.get("rarely_consumed_raw") or "").lower()
    rarely_raw_bool = "yes" in rarely_raw  # True for "Yes", False for "No"/"Maybe"

    farm_to_school = str(f.get("farm_to_school") or "").lower()
    farm_to_school_bool = "yes" in farm_to_school

    kill_step = str(f.get("kill_step") or "").lower()
    kill_step_bool = "yes" in kill_step and "documented" in kill_step
    # Conservative: only True when "Yes, and the kill step is documented"

    answers = {
        "entityType": "produce_farm",  # the form is farm-facing; refine if expanded
        "handlesFtlFood": handles_ftl,
        "ftlCategories": ftl_hits,
        "produce3yrAvgUsd": produce_avg,
        "salesChannels": channels,
        "rfeFullTimeEquivEmployees": None,
        "downstreamKillStep": kill_step_bool,
        "rarelyConsumedRawVariety": rarely_raw_bool,
        "shellfishUnderNssp": "molluscan_shellfish" in ftl_hits,
        "farmToSchoolProgram": farm_to_school_bool,
    }

    profile = {
        "firstName": f.get("first_name"),
        "lastName": f.get("last_name"),
        "email": f.get("email"),
        "phone": f.get("phone"),
        "state": f.get("state"),
        "farmSize": f.get("farm_size"),
        "annualRevenue": f.get("revenue"),
        "crops": crops,
        "ftlCategories": ftl_hits,
        "stepsHandled": _as_list(f.get("steps")),
        "recordkeeping": _as_list(f.get("recordkeeping")),
        "software": f.get("software"),
        "channels": _as_list(f.get("channels")),
        "headache": f.get("headache"),
        "willingnessToPay": f.get("willingness_to_pay"),
        "rarelyConsumedRaw": f.get("rarely_consumed_raw"),
        "farmToSchool": f.get("farm_to_school"),
        "killStep": f.get("kill_step"),
        "submissionId": data.get("submissionId") or data.get("responseId"),
    }
    return answers, profile
