// Maintained, inflation-sensitive thresholds. These are DATA, not logic:
// updating a number here must never require touching rules.ts.
// See ../../../shared/fsma204-rules.md and PRD section 11.

export interface DatedThreshold<T> {
  value: T;
  /** When this value was last verified against the source. */
  asOf: string;
  sourceUrl: string;
  note: string;
}

/**
 * 1.1305(a)(1)(ii) small-produce-farm cutoff: $25,000 baseline (2020), adjusted
 * for inflation on a rolling basis. Verify the current figure against FDA's
 * "FSMA Inflation Adjusted Cut Offs" page before each release.
 */
export const PRODUCE_FARM_AVG_USD: DatedThreshold<number> = {
  value: 25000,
  asOf: "2020-baseline",
  sourceUrl:
    "https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-inflation-adjusted-cut-offs",
  note: "2020 baseline; adjust for inflation. A stale value flips verdicts near the boundary.",
};

/** 1.1305(i) small retail food establishment cutoff (fixed in the rule). */
export const SMALL_RFE_MAX_FTE_EMPLOYEES: DatedThreshold<number> = {
  value: 10,
  asOf: "2026-06-19",
  sourceUrl:
    "https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-final-rule-requirements-additional-traceability-records-certain-foods",
  note: "Fixed full-time-equivalent employee threshold under 1.1305(i); not inflation-adjusted.",
};
