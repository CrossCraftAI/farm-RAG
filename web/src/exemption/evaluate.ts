// Verdict resolution. Pure, synchronous, deterministic: same input -> same output.
// Canonical spec: ../../../shared/fsma204-rules.md

import { matchRules } from "./rules";
import type { ExemptionResult, SurveyAnswers, Verdict } from "./types";

const DISCLAIMER =
  "Informational only, based on FDA Food Traceability Rule guidance — not legal advice. " +
  "Confirm your status with the FDA guidance or a qualified advisor.";

const NOT_EXEMPT_NEXT_STEPS = [
  "Your operation appears subject to the Food Traceability Rule for foods on the FTL.",
  "Identify your Critical Tracking Events (CTEs): harvesting, cooling, initial packing, shipping, receiving, transformation (§ 1.1315).",
  "Maintain the Key Data Elements (KDEs) required for each CTE, including a Traceability Lot Code (§ 1.1325).",
  "Ask the assistant which KDEs apply to your specific foods and role.",
];

const NEEDS_REVIEW_NEXT_STEPS = [
  "We could not deterministically confirm your status from these answers.",
  "First confirm whether any food you handle is on the Food Traceability List (FTL).",
  "Then re-run this check, or ask the assistant about your specific situation.",
];

export function evaluateExemption(answers: SurveyAnswers): ExemptionResult {
  const matchedRules = matchRules(answers);
  const hasFull = matchedRules.some((r) => r.scope === "full");
  const hasPartial = matchedRules.some((r) => r.scope === "partial");

  let verdict: Verdict;
  let nextSteps: string[] = [];

  if (hasFull) {
    verdict = "exempt";
  } else if (hasPartial) {
    verdict = "partially_exempt";
    nextSteps = [
      "A partial exemption applies — some records are still required.",
      "Ask the assistant which obligations remain for your situation.",
    ];
  } else if (answers.handlesFtlFood === "unsure") {
    verdict = "needs_review";
    nextSteps = NEEDS_REVIEW_NEXT_STEPS;
  } else {
    verdict = "not_exempt";
    nextSteps = NOT_EXEMPT_NEXT_STEPS;
  }

  return { verdict, matchedRules, nextSteps, disclaimer: DISCLAIMER };
}
