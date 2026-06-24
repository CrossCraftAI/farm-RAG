// Maintained, inflation-sensitive thresholds. These are DATA, not logic:
// updating a number here must never require touching rules.ts.
// See ../../../shared/fsma204-rules.md and PRD section 11.
// Last verified: 2026-06-25. Next check: 2026-12-25 (6-month cadence).

export interface DatedThreshold<T> {
  value: T;
  /** When this value was last verified against the source. */
  asOf: string;
  sourceUrl: string;
  note: string;
}

/**
 * 1.1305(a)(1)(ii) small-produce-farm cutoff: $25,000 baseline (2011), adjusted
 * for inflation on a rolling basis. Verify the current figure against FDA's
 * "FSMA Inflation Adjusted Cut Offs" page before each release.
 *
 * Per https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-inflation-adjusted-cut-offs
 * (verified 2026-06-25): the 2025 inflation-adjusted value for the "not covered farm"
 * threshold (baseline $25,000 / 2011) is $35,247 (3-yr rolling avg $34,324 for 2023-2025).
 * The FDA states traceability-specific (FSMA 204) inflation-adjusted values will be
 * posted in future updates, so the statutory $25,000 figure is retained here pending
 * those official postings.
 */
export const PRODUCE_FARM_AVG_USD: DatedThreshold<number> = {
  value: 25000,
  asOf: "2026-06-25",
  sourceUrl:
    "https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-inflation-adjusted-cut-offs",
  note: "2011 baseline (per FDA GDP deflator tables); FSMA 204-specific inflation-adjusted values pending from FDA. Verified 2026-06-25; $25k retained pending official traceability cut-offs.",
};

/** 1.1305(i) small retail food establishment cutoff (fixed in the rule). */
export const SMALL_RFE_MAX_FTE_EMPLOYEES: DatedThreshold<number> = {
  value: 10,
  asOf: "2026-06-19",
  sourceUrl:
    "https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-final-rule-requirements-additional-traceability-records-certain-foods",
  note: "Fixed full-time-equivalent employee threshold under 1.1305(i); not inflation-adjusted.",
};
