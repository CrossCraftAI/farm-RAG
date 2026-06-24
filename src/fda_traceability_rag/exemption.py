"""Deterministic FSMA 204 exemption engine (Python port).

This mirrors the canonical TypeScript engine in ``web/src/exemption`` and is
validated against the same labeled scenarios in
``shared/exemption-scenarios.json``. Keep the two in sync; the shared fixtures
fail loudly if they drift. Canonical spec: ``shared/fsma204-rules.md``.

The verdict is *informational*, grounded in FDA guidance, and not legal advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional

QA_GUIDANCE_URL = "https://www.fda.gov/media/191182/download"

# Inflation-adjusted thresholds per FSMA 204 (21 CFR Part 1, Subpart S).
# Source: https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-inflation-adjusted-cut-offs
# Last verified: 2026-06-25. Next check: 2026-12-25.
PRODUCE_FARM_AVG_USD: int = 25_000  # 1.1305(a)(1)(ii), 2011 baseline; adjust for inflation.
"""Average annual produce sales threshold for the small-produce-farm exemption.

The $25,000 baseline (2011) is inflation-adjusted on a rolling basis. Per the FDA's
"FSMA Inflation Adjusted Cut Offs" page (verified 2026-06-25), the 2025 inflation-adjusted
value for this "not covered farm" category is $35,247 (3-yr rolling avg $34,324 for 2023-2025).
FDA states traceability-specific (FSMA 204) inflation-adjusted values will be posted in
future updates, so the statutory $25,000 threshold is retained pending those postings.
"""

SMALL_RFE_MAX_FTE_EMPLOYEES: int = 10  # 1.1305(i), fixed in the rule.
"""Maximum full-time-equivalent employees for the small-RFE exemption.

Fixed threshold under 1.1305(i); not inflation-adjusted.
"""

DISCLAIMER = (
    "Informational only, based on FDA Food Traceability Rule guidance — not legal "
    "advice. Confirm your status with the FDA guidance or a qualified advisor."
)

_FARM_TYPES = {"produce_farm", "other_farm"}


@dataclass(frozen=True)
class SurveyAnswers:
    entity_type: str
    handles_ftl_food: str  # "yes" | "no" | "unsure"
    ftl_categories: List[str] = field(default_factory=list)
    produce_3yr_avg_usd: Optional[float] = None
    sales_channels: List[str] = field(default_factory=list)
    rfe_full_time_equiv_employees: Optional[float] = None
    downstream_kill_step: bool = False
    rarely_consumed_raw_variety: bool = False
    shellfish_under_nssp: bool = False
    farm_to_school_program: bool = False

    @classmethod
    def from_camel(cls, data: dict[str, Any]) -> "SurveyAnswers":
        """Build from the camelCase shape used by the shared fixtures / API."""
        return cls(
            entity_type=data.get("entityType", "distributor"),
            handles_ftl_food=data.get("handlesFtlFood", "unsure"),
            ftl_categories=list(data.get("ftlCategories", []) or []),
            produce_3yr_avg_usd=data.get("produce3yrAvgUsd"),
            sales_channels=list(data.get("salesChannels", []) or []),
            rfe_full_time_equiv_employees=data.get("rfeFullTimeEquivEmployees"),
            downstream_kill_step=bool(data.get("downstreamKillStep", False)),
            rarely_consumed_raw_variety=bool(data.get("rarelyConsumedRawVariety", False)),
            shellfish_under_nssp=bool(data.get("shellfishUnderNssp", False)),
            farm_to_school_program=bool(data.get("farmToSchoolProgram", False)),
        )


@dataclass(frozen=True)
class MatchedRule:
    rule_id: str
    subsection: str
    label: str
    scope: str  # "full" | "partial"
    rationale: str
    source_url: str = QA_GUIDANCE_URL


@dataclass(frozen=True)
class ExemptionResult:
    verdict: str  # "exempt" | "partially_exempt" | "not_exempt" | "needs_review"
    matched_rules: List[MatchedRule]
    next_steps: List[str]
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "matchedRules": [
                {
                    "ruleId": r.rule_id,
                    "subsection": r.subsection,
                    "label": r.label,
                    "scope": r.scope,
                    "rationale": r.rationale,
                    "citation": {"sourceUrl": r.source_url},
                }
                for r in self.matched_rules
            ],
            "nextSteps": self.next_steps,
            "disclaimer": self.disclaimer,
        }


def _usd(n: float) -> str:
    return f"${n:,.0f}"


def _is_farm(a: SurveyAnswers) -> bool:
    return a.entity_type in _FARM_TYPES


# Each rule: (rule_id, subsection, label, scope, predicate, rationale builder).
_Rule = tuple[str, str, str, str, Callable[[SurveyAnswers], bool], Callable[[SurveyAnswers], str]]

_RULES: List[_Rule] = [
    (
        "not_on_ftl",
        "§ 1.1305 (FTL scope)",
        "No foods on the Food Traceability List",
        "full",
        lambda a: a.handles_ftl_food == "no",
        lambda a: (
            "You indicated you handle no foods on the Food Traceability List, so the "
            "rule's additional traceability recordkeeping does not apply to your operation."
        ),
    ),
    (
        "small_produce_farm",
        "§ 1.1305(a)(1)(ii)",
        "Small produce farm (average-value exemption)",
        "full",
        lambda a: (
            a.entity_type == "produce_farm"
            and a.produce_3yr_avg_usd is not None
            and a.produce_3yr_avg_usd <= PRODUCE_FARM_AVG_USD
        ),
        lambda a: (
            f"Your reported {_usd(a.produce_3yr_avg_usd)} rolling 3-year average produce "
            f"value is at or below the {_usd(PRODUCE_FARM_AVG_USD)} threshold (2011 baseline, "
            "adjusted for inflation), so the rule does not apply to your produce."
        ),
    ),
    (
        "direct_to_consumer",
        "§ 1.1305(b)",
        "Farm selling directly to consumers",
        "full",
        lambda a: (
            _is_farm(a)
            and len(a.sales_channels) > 0
            and all(c == "direct_consumer" for c in a.sales_channels)
        ),
        lambda a: (
            "Food your farm produces and sells or donates directly to consumers is exempt "
            "from the rule."
        ),
    ),
    (
        "fishing_vessel",
        "§ 1.1305(m)",
        "Fishing vessel",
        "full",
        lambda a: a.entity_type == "fishing_vessel",
        lambda a: (
            "Food obtained from a fishing vessel is exempt until it is sold by the vessel's "
            "owner, operator, or agent."
        ),
    ),
    (
        "nssp_shellfish",
        "§ 1.1305(f)",
        "Raw bivalve molluscan shellfish under NSSP",
        "full",
        lambda a: a.shellfish_under_nssp is True,
        lambda a: (
            "Raw bivalve molluscan shellfish covered by the National Shellfish Sanitation "
            "Program (or part 123 subpart C / § 1240.60) is exempt."
        ),
    ),
    (
        "rarely_consumed_raw",
        "§ 1.1305(e)",
        "Rarely-consumed-raw variety",
        "full",
        lambda a: a.rarely_consumed_raw_variety is True,
        lambda a: (
            "A commodity variety that is rarely consumed raw is exempt for the entirety of "
            "the supply chain."
        ),
    ),
    (
        "small_rfe",
        "§ 1.1305(i)",
        "Small retail food establishment",
        "full",
        lambda a: (
            a.entity_type == "rfe"
            and a.rfe_full_time_equiv_employees is not None
            and a.rfe_full_time_equiv_employees <= SMALL_RFE_MAX_FTE_EMPLOYEES
        ),
        lambda a: (
            f"A retail food establishment with {a.rfe_full_time_equiv_employees:g} "
            f"full-time-equivalent employees is at or below the {SMALL_RFE_MAX_FTE_EMPLOYEES}-"
            "employee threshold for the small-RFE exemption."
        ),
    ),
    (
        "farm_to_school",
        "§ 1.1305(l)",
        "Farm-to-school / child-nutrition program",
        "partial",
        lambda a: a.farm_to_school_program is True,
        lambda a: (
            "Food produced on a farm and sold or donated to a school or child-nutrition "
            "program qualifies for a partial exemption."
        ),
    ),
    (
        "downstream_kill_step",
        "§ 1.1305(d)",
        "Downstream kill step",
        "partial",
        lambda a: a.downstream_kill_step is True,
        lambda a: (
            "Food that will undergo a kill step qualifies for a partial exemption, provided "
            "the kill step is recorded as described in § 1.1305(d)(3)."
        ),
    ),
]

_NOT_EXEMPT_NEXT_STEPS = [
    "Your operation appears subject to the Food Traceability Rule for foods on the FTL.",
    "Identify your Critical Tracking Events (CTEs): harvesting, cooling, initial packing, "
    "shipping, receiving, transformation (§ 1.1315).",
    "Maintain the Key Data Elements (KDEs) required for each CTE, including a Traceability "
    "Lot Code (§ 1.1325).",
    "Ask the assistant which KDEs apply to your specific foods and role.",
]

_NEEDS_REVIEW_NEXT_STEPS = [
    "We could not deterministically confirm your status from these answers.",
    "First confirm whether any food you handle is on the Food Traceability List (FTL).",
    "Then re-run this check, or ask the assistant about your specific situation.",
]

_PARTIAL_NEXT_STEPS = [
    "A partial exemption applies — some records are still required.",
    "Ask the assistant which obligations remain for your situation.",
]


def match_rules(answers: SurveyAnswers) -> List[MatchedRule]:
    matched: List[MatchedRule] = []
    for rule_id, subsection, label, scope, predicate, rationale in _RULES:
        if predicate(answers):
            matched.append(
                MatchedRule(rule_id, subsection, label, scope, rationale(answers))
            )
    return matched


def evaluate_exemption(answers: SurveyAnswers) -> ExemptionResult:
    matched = match_rules(answers)
    has_full = any(r.scope == "full" for r in matched)
    has_partial = any(r.scope == "partial" for r in matched)

    if has_full:
        return ExemptionResult("exempt", matched, [])
    if has_partial:
        return ExemptionResult("partially_exempt", matched, _PARTIAL_NEXT_STEPS)
    if answers.handles_ftl_food == "unsure":
        return ExemptionResult("needs_review", matched, _NEEDS_REVIEW_NEXT_STEPS)
    return ExemptionResult("not_exempt", matched, _NOT_EXEMPT_NEXT_STEPS)
