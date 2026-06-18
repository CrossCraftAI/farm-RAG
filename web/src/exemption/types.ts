// Public types for the FSMA 204 deterministic exemption engine.
// Canonical spec: ../../../shared/fsma204-rules.md

export type EntityType =
  | "produce_farm"
  | "other_farm"
  | "rfe"
  | "restaurant"
  | "fishing_vessel"
  | "manufacturer_processor"
  | "distributor";

export type FtlStatus = "yes" | "no" | "unsure";

export type SalesChannel =
  | "direct_consumer"
  | "direct_to_rfe_restaurant"
  | "wholesale_distribution";

/** Structured survey input (typically mapped from a Tally submission). */
export interface SurveyAnswers {
  entityType: EntityType;
  handlesFtlFood: FtlStatus;
  ftlCategories?: string[];
  produce3yrAvgUsd?: number | null;
  salesChannels?: SalesChannel[];
  rfeFullTimeEquivEmployees?: number | null;
  downstreamKillStep?: boolean;
  rarelyConsumedRawVariety?: boolean;
  shellfishUnderNssp?: boolean;
  farmToSchoolProgram?: boolean;
}

export type Verdict = "exempt" | "partially_exempt" | "not_exempt" | "needs_review";

export type RuleScope = "full" | "partial";

export interface MatchedRule {
  ruleId: string;
  subsection: string;
  label: string;
  scope: RuleScope;
  /** Plain-language rationale, echoing the user's own inputs where relevant. */
  rationale: string;
  citation: { sourceUrl: string };
}

export interface ExemptionResult {
  verdict: Verdict;
  matchedRules: MatchedRule[];
  nextSteps: string[];
  disclaimer: string;
}
