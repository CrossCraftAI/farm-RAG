// The deterministic rule set. Each rule is a pure predicate over SurveyAnswers
// that returns a MatchedRule when it fires, or null. Order is irrelevant: the
// engine collects every match and resolves the verdict in evaluate.ts.
// Canonical spec: ../../../shared/fsma204-rules.md

import type { MatchedRule, RuleScope, SurveyAnswers } from "./types";
import { PRODUCE_FARM_AVG_USD, SMALL_RFE_MAX_FTE_EMPLOYEES } from "./thresholds";

const QA_GUIDANCE_URL = "https://www.fda.gov/media/191182/download";

const usd = (n: number) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

const isFarm = (a: SurveyAnswers) =>
  a.entityType === "produce_farm" || a.entityType === "other_farm";

interface RuleDef {
  ruleId: string;
  subsection: string;
  label: string;
  scope: RuleScope;
  predicate: (a: SurveyAnswers) => boolean;
  rationale: (a: SurveyAnswers) => string;
}

const RULES: RuleDef[] = [
  {
    ruleId: "not_on_ftl",
    subsection: "§ 1.1305 (FTL scope)",
    label: "No foods on the Food Traceability List",
    scope: "full",
    predicate: (a) => a.handlesFtlFood === "no",
    rationale: () =>
      "You indicated you handle no foods on the Food Traceability List, so the rule's " +
      "additional traceability recordkeeping does not apply to your operation.",
  },
  {
    ruleId: "small_produce_farm",
    subsection: "§ 1.1305(a)(1)(ii)",
    label: "Small produce farm (average-value exemption)",
    scope: "full",
    predicate: (a) =>
      a.entityType === "produce_farm" &&
      typeof a.produce3yrAvgUsd === "number" &&
      a.produce3yrAvgUsd <= PRODUCE_FARM_AVG_USD.value,
    rationale: (a) =>
      `Your reported ${usd(a.produce3yrAvgUsd as number)} rolling 3-year average produce value is at ` +
      `or below the ${usd(PRODUCE_FARM_AVG_USD.value)} threshold (2011 baseline, adjusted for inflation), ` +
      "so the rule does not apply to your produce.",
  },
  {
    ruleId: "direct_to_consumer",
    subsection: "§ 1.1305(b)",
    label: "Farm selling directly to consumers",
    scope: "full",
    predicate: (a) =>
      isFarm(a) &&
      Array.isArray(a.salesChannels) &&
      a.salesChannels.length > 0 &&
      a.salesChannels.every((c) => c === "direct_consumer"),
    rationale: () =>
      "Food your farm produces and sells or donates directly to consumers is exempt from the rule.",
  },
  {
    ruleId: "fishing_vessel",
    subsection: "§ 1.1305(m)",
    label: "Fishing vessel",
    scope: "full",
    predicate: (a) => a.entityType === "fishing_vessel",
    rationale: () =>
      "Food obtained from a fishing vessel is exempt until it is sold by the vessel's owner, operator, or agent.",
  },
  {
    ruleId: "nssp_shellfish",
    subsection: "§ 1.1305(f)",
    label: "Raw bivalve molluscan shellfish under NSSP",
    scope: "full",
    predicate: (a) => a.shellfishUnderNssp === true,
    rationale: () =>
      "Raw bivalve molluscan shellfish covered by the National Shellfish Sanitation Program " +
      "(or part 123 subpart C / § 1240.60) is exempt.",
  },
  {
    ruleId: "rarely_consumed_raw",
    subsection: "§ 1.1305(e)",
    label: "Rarely-consumed-raw variety",
    scope: "full",
    predicate: (a) => a.rarelyConsumedRawVariety === true,
    rationale: () =>
      "A commodity variety that is rarely consumed raw is exempt for the entirety of the supply chain.",
  },
  {
    ruleId: "small_rfe",
    subsection: "§ 1.1305(i)",
    label: "Small retail food establishment",
    scope: "full",
    predicate: (a) =>
      a.entityType === "rfe" &&
      typeof a.rfeFullTimeEquivEmployees === "number" &&
      a.rfeFullTimeEquivEmployees <= SMALL_RFE_MAX_FTE_EMPLOYEES.value,
    rationale: (a) =>
      `A retail food establishment with ${a.rfeFullTimeEquivEmployees} full-time-equivalent employees is at or ` +
      `below the ${SMALL_RFE_MAX_FTE_EMPLOYEES.value}-employee threshold for the small-RFE exemption.`,
  },
  {
    ruleId: "farm_to_school",
    subsection: "§ 1.1305(l)",
    label: "Farm-to-school / child-nutrition program",
    scope: "partial",
    predicate: (a) => a.farmToSchoolProgram === true,
    rationale: () =>
      "Food produced on a farm and sold or donated to a school or child-nutrition program qualifies for a partial exemption.",
  },
  {
    ruleId: "downstream_kill_step",
    subsection: "§ 1.1305(d)",
    label: "Downstream kill step",
    scope: "partial",
    predicate: (a) => a.downstreamKillStep === true,
    rationale: () =>
      "Food that will undergo a kill step qualifies for a partial exemption, provided the kill step is recorded as described in § 1.1305(d)(3).",
  },
];

export function matchRules(answers: SurveyAnswers): MatchedRule[] {
  return RULES.filter((r) => r.predicate(answers)).map((r) => ({
    ruleId: r.ruleId,
    subsection: r.subsection,
    label: r.label,
    scope: r.scope,
    rationale: r.rationale(answers),
    citation: { sourceUrl: QA_GUIDANCE_URL },
  }));
}
