# FSMA 204 exemption rules — canonical spec

This is the single source of truth for the deterministic exemption engine. It is
implemented twice — in TypeScript ([`web/src/exemption/`](../web/src/exemption/)) for
the embeddable widget, and in Python
([`src/fda_traceability_rag/exemption.py`](../src/fda_traceability_rag/exemption.py))
for the service `/exempt` endpoint — and both implementations are validated against
the same labeled scenarios in [`exemption-scenarios.json`](./exemption-scenarios.json).

The engine answers **"is this operation exempt from the FDA Food Traceability Rule
(21 CFR Part 1, Subpart S / FSMA 204)?"** It is *informational*, grounded in FDA
guidance, and **not legal advice**.

## Inputs (`SurveyAnswers`)

| Field | Type | Notes |
|---|---|---|
| `entityType` | `produce_farm \| other_farm \| rfe \| restaurant \| fishing_vessel \| manufacturer_processor \| distributor` | |
| `handlesFtlFood` | `yes \| no \| unsure` | Does the operation handle any food on the Food Traceability List? |
| `ftlCategories` | `string[]` | Self-reported FTL categories (rationale only in v1) |
| `produce3yrAvgUsd` | `number \| null` | Rolling 3-year average monetary value of produce (sales + market value) |
| `salesChannels` | `(direct_consumer \| direct_to_rfe_restaurant \| wholesale_distribution)[]` | |
| `rfeFullTimeEquivEmployees` | `number \| null` | Full-time-equivalent employees (RFE test) |
| `downstreamKillStep` | `boolean` | Food receives a kill step downstream |
| `rarelyConsumedRawVariety` | `boolean` | An FTL commodity variety rarely consumed raw |
| `shellfishUnderNssp` | `boolean` | Raw bivalve molluscan shellfish under NSSP / part 123 subpart C / §1240.60 |
| `farmToSchoolProgram` | `boolean` | Food sold/donated into a child-nutrition / farm-to-school program |

Boolean and array fields default to `false` / `[]` when omitted; numeric fields
default to `null` (which never satisfies a threshold test).

## Maintained thresholds

- **`produce_farm_avg_usd = 25000`** — §1.1305(a)(1)(ii), **2020 baseline, adjusted
  for inflation on a rolling basis**. Treated as a *dated config value*; the current
  inflation-adjusted figure must be checked against FDA's *FSMA Inflation Adjusted Cut
  Offs* page. A stale value flips verdicts near the boundary (see PRD §11).
- **`small_rfe_max_fte_employees = 10`** — §1.1305(i). Fixed in the rule (not
  inflation-adjusted), but kept in config alongside the threshold above.

## Rules (each is a pure predicate; the engine collects **all** matches)

| Rule id | Predicate | Scope | Subsection |
|---|---|---|---|
| `not_on_ftl` | `handlesFtlFood === "no"` | full | §1.1305 (FTL scope) |
| `small_produce_farm` | `entityType==="produce_farm"` and `produce3yrAvgUsd <= produce_farm_avg_usd` | full | §1.1305(a)(1)(ii) |
| `direct_to_consumer` | farm and every `salesChannels` entry is `direct_consumer` (non-empty) | full | §1.1305(b) |
| `fishing_vessel` | `entityType==="fishing_vessel"` | full | §1.1305(m) |
| `nssp_shellfish` | `shellfishUnderNssp === true` | full | §1.1305(f) |
| `rarely_consumed_raw` | `rarelyConsumedRawVariety === true` | full | §1.1305(e) |
| `small_rfe` | `entityType==="rfe"` and `rfeFullTimeEquivEmployees <= small_rfe_max_fte_employees` | full | §1.1305(i) |
| `farm_to_school` | `farmToSchoolProgram === true` | partial | §1.1305(l) |
| `downstream_kill_step` | `downstreamKillStep === true` | partial | §1.1305(d) |

## Verdict resolution

1. Collect every matching rule.
2. If any **full**-scope rule matched → **`exempt`**.
3. Else if any **partial**-scope rule matched → **`partially_exempt`**.
4. Else if `handlesFtlFood === "unsure"` → **`needs_review`** (cannot confirm the
   operation is even subject to the rule).
5. Else → **`not_exempt`** (subject to the rule; surface CTE/KDE next steps).

A full exemption always wins, even when `handlesFtlFood === "unsure"` — e.g. a
direct-to-consumer farm is exempt under §1.1305(b) regardless of FTL status.

## Not modeled (deliberately → `needs_review` or `not_exempt`)

Commingling §1.1305(h), consolidator-of-backyard-farms §1.1305(n), the various
packaging/labeling partial exemptions §1.1305(c), and ad-hoc RFE/restaurant purchases
§1.1305(k) are not deterministically resolved from the v1 survey. They route to the
RAG assistant rather than producing a confident verdict.
