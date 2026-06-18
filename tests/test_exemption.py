"""Validate the Python exemption engine against the shared canonical scenarios.

The same JSON drives the TypeScript suite (web/src/exemption/scenarios.test.ts),
so a divergence between the two implementations fails here.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fda_traceability_rag.exemption import (
    SurveyAnswers,
    evaluate_exemption,
)

SCENARIOS_PATH = Path(__file__).resolve().parents[1] / "shared" / "exemption-scenarios.json"
_FIXTURE = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
_SCENARIOS = _FIXTURE["scenarios"]


@pytest.mark.parametrize("scenario", _SCENARIOS, ids=[s["id"] for s in _SCENARIOS])
def test_shared_scenarios(scenario):
    answers = SurveyAnswers.from_camel(scenario["answers"])
    result = evaluate_exemption(answers)
    assert result.verdict == scenario["expected"]["verdict"]
    assert sorted(r.rule_id for r in result.matched_rules) == sorted(
        scenario["expected"]["ruleIds"]
    )


def test_thresholds_match_fixture():
    from fda_traceability_rag.exemption import (
        PRODUCE_FARM_AVG_USD,
        SMALL_RFE_MAX_FTE_EMPLOYEES,
    )

    thresholds = _FIXTURE["thresholds"]
    assert PRODUCE_FARM_AVG_USD == thresholds["produce_farm_avg_usd"]
    assert SMALL_RFE_MAX_FTE_EMPLOYEES == thresholds["small_rfe_max_fte_employees"]


def test_is_deterministic():
    answers = SurveyAnswers.from_camel(
        {
            "entityType": "produce_farm",
            "handlesFtlFood": "yes",
            "produce3yrAvgUsd": 20000,
            "salesChannels": ["wholesale_distribution"],
        }
    )
    assert evaluate_exemption(answers).to_dict() == evaluate_exemption(answers).to_dict()


def test_disclaimer_present():
    result = evaluate_exemption(
        SurveyAnswers.from_camel({"entityType": "distributor", "handlesFtlFood": "yes"})
    )
    assert "not legal advice" in result.disclaimer.lower()
