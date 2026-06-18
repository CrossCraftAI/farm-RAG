// Public entry point for the dependency-free FSMA 204 exemption engine.
export { evaluateExemption } from "./evaluate";
export { matchRules } from "./rules";
export {
  PRODUCE_FARM_AVG_USD,
  SMALL_RFE_MAX_FTE_EMPLOYEES,
  type DatedThreshold,
} from "./thresholds";
export type {
  EntityType,
  ExemptionResult,
  FtlStatus,
  MatchedRule,
  RuleScope,
  SalesChannel,
  SurveyAnswers,
  Verdict,
} from "./types";
