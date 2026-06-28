# PRD — Productizing FDA Traceability RAG as a Web Assistant (FarmersFront integration)

| | |
|---|---|
| **Status** | Draft for review (rev. 2026-06-19) |
| **Created** | 2026-06-06 |
| **Last revised** | 2026-06-19 — added the deterministic exemption checker and the lightweight-embed packaging strategy |
| **About this repo** | A path to turn this demo (`RAG-fda-demo`) into an embeddable, production "Ask about FSMA 204" assistant |
| **Worked example consumer** | FarmersFront — an external Next.js landing page for FSMA 204 / Food Traceability compliance |

> **⚠️ Architecture update (2026-06-29).** This PRD describes both tiers as one repo.
> Since then, **Tier A (the deterministic exemption checker)** — the TypeScript engine
> + React widget, the Python engine, and the Tally `/webhooks/tally` lead-gen flow —
> has been split into its own repo, **farm-Survey**, with the canonical spec + parity
> fixtures in **fsma204-shared** (consumed as a git submodule). This repo (`farm-RAG`)
> is now **Tier B only** (the RAG `/ask` service). The two-tier design and rationale
> below still hold; only the repo boundary changed.

---

## 0. Why this doc lives here

This repo is a strong, **verified** local-first RAG over the FDA Food Traceability
Rule guidance. This PRD proposes how to productize it — wrap it in a service, host
it, and embed it in a real web product — using **FarmersFront** (a separate Next.js
FSMA 204 landing page) as the concrete first consumer. The intent is to give this
demo a credible productization path while keeping its core (ingestion, hybrid
retrieval, citation-aware generation) intact and reusable for any consumer.

The engine itself was cloned, built, and exercised end-to-end before writing this;
see [§13 Appendix](#13-appendix--evaluation-of-this-repo).

**Revision note (2026-06-19).** Two product requirements now drive the design:

1. **Deterministic exemption answers.** "Is my farm exempt from FSMA 204?" must be
   answered by a **rules engine**, not the LLM — computed from structured **Tally
   survey** inputs so the result is reproducible, auditable, and citable to the exact
   subsection of § 1.1305. The RAG remains for open-ended *informational* questions.
2. **It must be embeddable.** The heavyweight RAG stack (`torch` / `chromadb` /
   `sentence-transformers`, ~2 GB image) cannot ship in the
   farmersfront.com landing page. The exemption checker, by contrast, is pure logic
   with **no ML dependencies**, so it can ship as a tiny client-side widget. The
   architecture below splits the two tiers accordingly.

---

## 1. TL;DR

Add two complementary FSMA 204 surfaces to a web product:

- **A. Deterministic exemption checker (lightweight, embeddable).** A visitor fills a
  short **Tally** survey (entity type, FTL foods, 3-year produce value, sales
  channels, …). On submit, a **client-side TypeScript rules engine** maps the answers
  to § 1.1305 and returns a *deterministic* verdict — **Exempt / Partially exempt /
  Not exempt / Needs review** — with the matching subsection, a plain-language
  rationale, and FDA citations. No backend, no ML, no API keys; ~10–20 KB. This is
  the piece that actually drops into the landing page.

- **B. "Ask about FSMA 204" RAG assistant (heavyweight, optional).** For free-text
  questions ("What is a CTE? What KDEs do I track?"), a grounded, **citation-backed**
  answer drawn only from official FDA guidance — served by the existing hybrid RAG
  engine running as a **separate microservice** the page calls server-side.

The retrieval engine already exists in this repo. The exemption engine is **new but
small** (a rule spec + a pure function). The work here is **productization,
integration, and one new deterministic module** — not building RAG from scratch.

FSMA 204 = 21 CFR Part 1, Subpart S = the "Food Traceability Rule" this repo already
covers, so its out-of-the-box content is directly usable for a farm-compliance
audience.

---

## 2. Background & context

**This repo (`RAG-fda-demo`).** A local-first hybrid RAG pipeline over the FDA Q&A
guidance and the Small Entity Compliance Guide. Ingestion prefers linked PDFs;
chunking is document-specific (Q&A pairs vs. paragraph windows); retrieval combines
Chroma dense vectors (`bge-base-en-v1.5`) with BM25 plus section/entity boosts;
generation is citation-aware with a scope guardrail (see [`README.md`](../README.md)).

**The worked-example consumer (FarmersFront).** A conversion-focused waitlist
landing page for FSMA 204 compliance and Walmart-ready traceability for small/
mid-size farms (separate Next.js 15 / React 19 / Tailwind / shadcn/ui repo). Its
audience already asks the exact questions this RAG answers (exemptions, CTEs, KDEs,
lot codes), at the point of highest intent. **"Am I even subject to this rule?" is
the single highest-intent question** — and it is deterministic, which is why it gets
its own purpose-built surface rather than being routed to the LLM.

---

## 3. Problem statement

Prospective users (small/mid-size produce farms) are anxious and confused about
FSMA 204: **who is exempt**, what records (KDEs) they must keep, what a CTE is, and
what retail buyers will require.

Two distinct failure modes today:

- **Exemption is a yes/no compliance fact, not a vibe.** Asking an LLM "am I exempt?"
  risks a confidently wrong, unciteable answer about a legal threshold. The
  $25,000-produce-farm and other § 1.1305 exemptions are **rule-based and
  computable** from a handful of facts — they should be *computed*, not *generated*.
- **The page can't carry a 2 GB RAG stack.** A useful exemption check must run where
  the user is (the landing page), which rules out shipping the heavy engine to the
  client.

We want to answer the exemption question **deterministically and on-page**, and
answer everything else **accurately, with citations** — without giving legal advice
or hallucinating regulatory requirements.

---

## 4. Goals, non-goals, success metrics

### 4.1 Goals
- **G1 (new).** Deterministic exemption verdict from structured Tally inputs, mapped
  to the exact § 1.1305 subsection(s), with rationale + citations — same inputs always
  yield the same verdict.
- **G2 (new).** The exemption checker ships as a **self-contained client-side widget**
  small enough to embed in the farmersfront.com landing page (no backend, no ML).
- G3. Free-text FSMA 204 question → grounded answer with citations to FDA source
  documents, embeddable in a web page (RAG assistant).
- G4. Never present a *generated* answer not grounded in retrieved FDA guidance
  (refuse / deflect instead of guessing).
- G5. Usable as a conversion + qualification surface in the consumer app.
- G6. Keep the consumer app's deploy model (Vercel/static-friendly) intact — the
  heavyweight RAG runs as an external service; the exemption checker runs in-page.

### 4.2 Non-goals (this phase)
- Multi-turn memory / full conversational chatbot.
- FDA domains outside the Food Traceability Rule (drug, device, cosmetic, labeling).
- Authenticated / per-account compliance workflows.
- Replacing professional/legal compliance advice. The exemption verdict is
  **informational**, derived from FDA guidance, and explicitly *not* a legal
  determination.
- Auto-detecting whether a specific food is on the Food Traceability List from a
  free-text product name (the survey asks the user to self-identify FTL categories;
  an FTL lookup table is a fast-follow, see §6.3).

### 4.3 Success metrics
- **Exemption-checker completion:** ≥ 40% of users who start the Tally survey finish it.
- **Verdict trust:** exemption logic validated against a labeled scenario set
  (see §8) with **100% match** — it is deterministic, so anything less is a bug.
- **Engagement:** ≥ 15% of sessions interact with one of the two surfaces.
- **Conversion lift:** measurable signup increase for assistant users vs. not (A/B).
- **RAG answer quality:** ≥ 90% of a labeled question set judged faithful in offline eval.
- **Refusal correctness:** out-of-scope questions refused ≥ 95% of the time.
- **Latency:** exemption verdict renders < 100 ms (in-page); RAG p95 < 6 s (warm).
- **Bundle budget:** exemption widget adds < 30 KB gzipped to the host page.

---

## 5. Users & key use cases

| User | Question | Surface | What good looks like |
|---|---|---|---|
| Small produce farm owner | "Is a farm with $20k in tomato sales exempt?" | **Exemption checker** | Deterministic "Exempt under § 1.1305(a)(1)(ii)" + the rolling-3-yr-$25k rationale + CTA |
| Direct-market grower | "I only sell at my farm stand — am I in?" | **Exemption checker** | "Exempt under § 1.1305(b)" (direct-to-consumer) |
| Compliance-curious grower | "What is a CTE? What KDEs do I track?" | RAG assistant | Plain-language definition grounded in guidance |
| Buyer-pressured supplier | "What records will a retailer require under FSMA 204?" | RAG assistant | Scoped answer + product nudge |
| Off-topic visitor | "What are FDA rules on drug labeling?" | RAG assistant | Polite refusal, redirect to in-scope topics |

---

## 6. Solution overview

Two tiers, deliberately split by weight and by determinism:

```
 Consumer web app (FarmersFront — Next.js / React)
 │
 ├── TIER A — Exemption checker  (in-page, no backend) ◀── the embeddable piece
 │     <ExemptionChecker/>
 │       ├─ embedded Tally form  (survey questions)
 │       ├─ on submit → map answers → fsma204-exemption (pure TS rules engine)
 │       └─ render verdict + § citation + rationale + CTA
 │     ~10–20 KB, deterministic, zero network dependency, zero secrets
 │
 └── TIER B — "Ask about FSMA 204" RAG  (free-text, server-side)
       chat card → POST /api/ask (same-origin)
         │
         ▼
       Consumer route handler  app/api/ask/route.ts
         │  validates + rate-limits; injects service auth; forwards
         ▼
       RAG microservice  (FastAPI over THIS repo; separate always-warm host)
         │  POST /ask { question } -> { answer, citations[], mode, in_scope }
         │  HybridRetriever (Chroma + BM25) + AnswerGenerator (OpenAI-compatible)
         ▼
       Prebuilt index (Chroma + chunks.jsonl) + LLM provider (OpenAI/DeepSeek)
```

### 6.1 Why this split

- **Determinism where it matters.** Exemption is a legal yes/no; computing it from
  rules gives reproducible, auditable, citeable verdicts. The LLM never decides
  exemption.
- **Weight where it's tolerable.** `torch` + `sentence-transformers` + `chromadb`
  (~2 GB, slow cold start) cannot run on Vercel/edge/serverless or in a browser
  bundle. It lives in one small always-warm container. The exemption checker has
  **no such dependencies** and runs in the page.
- **Independent failure domains.** If the RAG service is down, the exemption checker
  (the highest-intent surface) still works. The widget is always additive.

### 6.2 Tier A — the deterministic exemption engine (new module)

Authored **client-side in TypeScript** as a standalone, dependency-free package
(working name `@farmersfront/fsma204-exemption`) so it can be tree-shaken into the
landing page. This repo keeps a **mirror of the rule spec + the labeled scenario set**
as the source of truth for tests (and, if a `/exempt` API is ever wanted, a Python
port validated against the same scenarios).

**Inputs** (collected by the Tally survey, mapped to a typed `SurveyAnswers` object):

| Field | Type | Drives |
|---|---|---|
| `entityType` | `produce_farm \| other_farm \| rfe \| restaurant \| fishing_vessel \| manufacturer_processor \| distributor` | which rules apply |
| `handlesFtlFood` | `yes \| no \| unsure` | threshold gate: rule only covers FTL foods |
| `ftlCategories` | `string[]` | rationale + downstream KDE guidance |
| `produce3yrAvgUsd` | `number` | § 1.1305(a)(1)(ii) $25k test |
| `salesChannels` | `(direct_consumer \| direct_to_rfe_restaurant \| wholesale_distribution)[]` | § 1.1305(b), (j) |
| `rfeFullTimeEquivEmployees` | `number` | § 1.1305(i) small-RFE test |
| `downstreamKillStep` | `boolean` | § 1.1305(d) |
| `rarelyConsumedRawVariety` | `boolean` | § 1.1305(e) |
| `shellfishUnderNssp` | `boolean` | § 1.1305(f) |
| `farmToSchoolProgram` | `boolean` | § 1.1305(l) |

**Output** (`ExemptionResult`):

```ts
{
  verdict: "exempt" | "partially_exempt" | "not_exempt" | "needs_review",
  matchedRules: Array<{
    subsection: string,        // e.g. "§ 1.1305(a)(1)(ii)"
    label: string,             // "Small produce farm ($25k average) exemption"
    scope: "full" | "partial",
    rationale: string,         // plain-language, uses the user's own numbers
    citation: { chunkId?: string, sourceUrl: string }
  }>,
  // when not exempt: what they likely must do next (CTEs/KDEs), routed to the RAG/CTA
  nextSteps: string[],
  disclaimer: string          // "Informational, based on FDA guidance — not legal advice."
}
```

**Decision logic** (evaluated as an ordered set of independent predicates; the engine
collects *all* matching exemptions and picks the broadest `scope`). Each rule is a
small pure predicate over `SurveyAnswers`, grounded in the indexed guidance:

| # | Predicate | Verdict contribution | Cite |
|---|---|---|---|
| R0 | `handlesFtlFood === "no"` | The rule's additional records don't apply to non-FTL foods → **exempt (for those foods)**; if `unsure` → **needs_review** (point to FTL) | FTL scope, § 1.1305 |
| R1 | `entityType==="produce_farm"` && `produce3yrAvgUsd <= THRESHOLD_USD` | **exempt (full)** | § 1.1305(a)(1)(ii) |
| R2 | farm && `salesChannels` are **only** `direct_consumer` | **exempt (full)** | § 1.1305(b) |
| R3 | `entityType==="fishing_vessel"` | **exempt (full)**, until sold by owner/operator | § 1.1305(m) |
| R4 | `shellfishUnderNssp === true` | **exempt (full)** | § 1.1305(f) |
| R5 | `rarelyConsumedRawVariety === true` | **exempt (full)** for that food | § 1.1305(e) |
| R6 | `entityType==="rfe"` && `rfeFullTimeEquivEmployees <= RFE_EMP_THRESHOLD` | **exempt (full)** | § 1.1305(i) |
| R7 | `farmToSchoolProgram === true` | **partially_exempt** | § 1.1305(l) |
| R8 | RFE/restaurant receiving food produced+sold+shipped directly by a farm | **partially_exempt** | § 1.1305(j) |
| R9 | `downstreamKillStep === true` | **partially_exempt** (kill-step record still required) | § 1.1305(d) |
| — | none of the above | **not_exempt** → show CTE/KDE next steps + CTA | § 1.1315 / § 1.1325 |

Two values are **maintained data, not hardcoded magic numbers**, because the statute
ties them to inflation:

- `THRESHOLD_USD` — the § 1.1305(a)(1)(ii) figure is **$25,000 baseline (2020),
  adjusted for inflation on a rolling basis**. The engine reads it from a dated config
  constant (e.g. `{ value, asOf, sourceUrl }`) pointing at FDA's *FSMA Inflation
  Adjusted Cut Offs* page, and surfaces `asOf` in the UI. A stale figure is a tracked
  risk (§11).
- `RFE_EMP_THRESHOLD` — the small-RFE full-time-equivalent employee cutoff under
  § 1.1305(i), same config treatment.

Anything the survey can't resolve (e.g. mixed FTL/non-FTL operations,
commingling § 1.1305(h), consolidator-of-backyard-farms § 1.1305(n)) returns
**needs_review** with a nudge to the RAG assistant rather than a false negative.

### 6.3 Tier A data dependency — FTL membership (fast-follow)

`handlesFtlFood` is self-reported in v1. A fast-follow ships a small **Food
Traceability List lookup** (static JSON of FTL categories/commodities) so the survey
can offer a checklist and the rationale can name the exact FTL category. This is
still pure client-side data; it does not pull in the RAG stack.

### 6.4 Tier B — unchanged

The RAG assistant maps directly onto the existing `AnswerGenerator.answer(...)` output
(`text`, `citations`, `used_llm`) in
[`generation.py`](../src/fda_traceability_rag/generation.py) and the `status` command
in [`cli.py`](../src/fda_traceability_rag/cli.py). See §7.2.

---

## 7. Detailed requirements

### 7.1 Exemption checker (Tier A — new, client-side)
- **FR-A1** Pure-TS rules engine `evaluateExemption(answers: SurveyAnswers):
  ExemptionResult`, **no network calls, no ML, no secrets**, deterministic and
  synchronously evaluable.
- **FR-A2** Embedded **Tally** form supplies the inputs; on submit (Tally embed
  callback / `Tally.on('submit')` or hidden-redirect payload), answers are mapped to
  `SurveyAnswers` and the verdict renders **inline** with no page navigation.
- **FR-A3** Render: verdict badge, matched § subsection(s), plain-language rationale
  that **echoes the user's own numbers** (e.g. "$18,000 average is below the $25,000
  threshold"), citation links to FDA source URLs, and a persistent
  **"informational, not legal advice"** disclaimer.
- **FR-A4** Inflation-tied thresholds live in a **dated config constant** with an
  `asOf` date shown in the UI; updating the number is a one-line, no-logic change.
- **FR-A5** `needs_review` path for anything the rules can't deterministically
  resolve — never emit a confident verdict on ambiguous input; route to the RAG
  assistant / human follow-up.
- **FR-A6** Ship as a tree-shakeable package with a typed public API; the engine is
  importable headless (for tests / future server use) independent of the React
  widget.
- **FR-A7** Bundle budget: widget + engine < 30 KB gzipped added to the host page.
- **FR-A8** A11y: keyboard-navigable, screen-reader labels on the verdict, reduced
  motion respected.

### 7.2 RAG service (Tier B — thin HTTP layer over this repo)
- **FR-1** `POST /ask` accepting `{ "question": string, "top_k"?: int }`, returning:
  ```json
  {
    "answer": "string",
    "mode": "llm" | "extractive",
    "in_scope": true,
    "citations": [
      { "chunk_id": "qa_guidance:0007:…", "section": "Farms",
        "title": "…", "source_url": "https://www.fda.gov/…" }
    ]
  }
  ```
  Maps onto the existing `AnswerGenerator.answer(...)` output in
  [`generation.py`](../src/fda_traceability_rag/generation.py).
- **FR-2** `GET /health` (index present, model loadable) and `GET /status` (chunk
  count, build time) — `status` already exists in
  [`cli.py`](../src/fda_traceability_rag/cli.py).
- **FR-3** Ship a **prebuilt index** (image/volume); do not fetch fda.gov at request
  time. Re-ingest is an offline/scheduled job (`fda-rag ingest`).
- **FR-4** Generation provider configurable via env (`OPENAI_API_KEY`,
  `OPENAI_BASE_URL`, model) — verified with OpenAI **and** DeepSeek, no code change.
- **FR-5** Preserve the existing **scope guardrail** and **citation contract** in
  [`generation.py`](../src/fda_traceability_rag/generation.py).
- **FR-6** Stateless; horizontally scalable; bounded input length.
- **FR-7 (consideration)** Evaluate swapping local `sentence-transformers` embeddings
  ([`storage.py`](../src/fda_traceability_rag/storage.py)) for a hosted embedding API
  to shrink the image and cold start — only if it does not regress retrieval quality
  (`fda-rag eval`).

### 7.3 Consumer integration (e.g. FarmersFront / any Next.js app)
- **FR-8** The exemption checker mounts directly in the page (Tier A); the RAG chat
  proxies through a server route handler that injects the service token server-side
  and applies per-IP rate limiting (Tier B).
- **FR-9** Chat card + exemption card built from the host app's UI primitives, placed
  near the FAQ; the exemption card is the primary, above-the-fold conversion surface.
- **FR-10** Render citations as links to the FDA source URLs (both tiers).
- **FR-11** Persistent **"Not legal advice — based on FDA guidance"** disclaimer and a
  visible **"draft guidance"** note where applicable (the Q&A is the Feb 2026 draft).
- **FR-12** Surface the app's primary CTA after a verdict / answer — especially after
  a **not_exempt** verdict (highest-intent moment).
- **FR-13** Graceful degradation: RAG down/slow → friendly fallback; exemption checker
  has no remote dependency and should keep working regardless.
- **FR-14** Suggested-question chips (RAG) + a one-tap "Check if I'm exempt" entry to
  the survey.

### 7.4 Cross-cutting
- **NFR-1** No secrets in client bundle; all RAG/LLM keys server-side. The exemption
  engine needs none.
- **NFR-2** Abuse protection on the RAG endpoint (rate limit, max length, optional
  CAPTCHA if abused).
- **NFR-3** Log RAG question + retrieved chunk ids + mode, and (privacy-reviewed,
  consented) Tally responses + verdict, for offline quality review and lead
  qualification.
- **NFR-4** Accessibility across both surfaces.

---

## 8. Validating the deterministic engine

Because the engine is deterministic, correctness is testable as a fixture table, not
a faithfulness judgement. Ship a **labeled scenario set** (mirrored in this repo)
covering, at minimum:

- $20k tomatoes only (produce farm) → **exempt § 1.1305(a)(1)(ii)** (below $25k).
- $20k tomatoes + $20k soft cheese → cheese is non-produce; produce portion $20k →
  **exempt for produce**; the guidance's own worked example (the README's
  "$20k + $20k = $40k" scenario) is encoded as a fixture.
- Direct-to-consumer farm stand only → **exempt § 1.1305(b)**.
- Fishing vessel → **exempt § 1.1305(m)**.
- Raw bivalve molluscan shellfish under NSSP → **exempt § 1.1305(f)**.
- Mid-size wholesale produce farm, $2M, FTL foods → **not_exempt** → CTE/KDE next
  steps.
- Mixed / unsure FTL membership → **needs_review**.

Gate: the fixture suite must pass **100%** (a deterministic engine that disagrees with
its labeled cases is simply wrong). Keep the suite in CI.

---

## 9. Phased delivery plan

| Phase | Scope | Deliverable | Rough effort |
|---|---|---|---|
| **P0 — Decisions** | Resolve licensing (§11), confirm threshold-config ownership, pick host + LLM provider | Go/no-go | 0.5–1 day |
| **P1 — Exemption engine** | Pure-TS `fsma204-exemption` rules module + § citations + dated thresholds + scenario fixtures (100% pass) | Tested, embeddable package | 1.5–2.5 days |
| **P2 — Exemption widget** | Tally form embed + on-submit mapping + verdict UI + disclaimer + CTA, behind a flag | Embeddable widget in the consumer app | 1.5–2 days |
| **P3 — RAG service** | FastAPI wrapper (`/ask`, `/health`, `/status`), Dockerfile, prebuilt index, env provider | Deployable container | 2–3 days |
| **P4 — RAG deploy** | Render/Railway/Fly; secrets; health checks; warm instance | Live service URL + monitoring | 1 day |
| **P5 — RAG frontend** | Route handler + chat widget + citations + disclaimers + CTA | Feature behind a flag | 2–3 days |
| **P6 — Hardening** | Rate limiting, abuse protection, graceful degradation, logging, a11y | Production-ready | 1–2 days |
| **P7 — Eval & launch** | RAG faithfulness + refusal eval, exemption fixture gate in CI, A/B wiring, launch | Metrics + GA | 1–2 days |
| **P8 — Ops** | Scheduled re-ingest, inflation-threshold review cadence, alerting, disclaimer/content review | Runbook | 0.5 day |

**Estimated total:** ~11–16 engineering days to production. **The exemption checker
(P1+P2) is independently shippable in ~3–4 days** and delivers the highest-intent
surface without any of the RAG service/deploy work — recommended as the first
milestone.

---

## 10. Technical decisions & trade-offs

- **Rules engine vs. LLM for exemption.** Chosen: deterministic rules. Exemption is a
  legal yes/no tied to thresholds and entity type; a rules engine is reproducible,
  auditable, citeable, and testable to 100%. The LLM never decides exemption.
- **Client-side TS engine vs. Python `/exempt` API.** Chosen: client-side TS. It
  removes the embed's hard blocker (the 2 GB stack), needs no backend or keys, and
  renders in < 100 ms in-page. Cost: rule logic now lives in TS; this repo keeps the
  canonical rule spec + scenario fixtures (and may carry a Python port validated
  against the same fixtures if a server endpoint is ever needed).
- **Tally flow.** Two paths now exist, by surface:
  - *In-page widget* — embed + compute-on-submit: instant client-side verdict, no
    server round-trip, no answers in the URL.
  - *Lead-gen form* — **Tally → n8n → service `/webhooks/tally`**: the live
    FarmersFront form is a qualification form (name, email, revenue band, crops,
    willingness-to-pay), so its submissions go through **n8n** (which holds the
    Google/Gmail OAuth), which calls the service to map + evaluate and then fans the
    result out to **Google Sheets** (lead log), **Gmail** (customer response), and
    Slack. The service holds no Google/email credentials. See
    [`n8n-tally-integration.md`](./n8n-tally-integration.md). This is the lead-capture
    path foreshadowed in NFR-3, now implemented because the form carries PII and
    intent signals worth routing server-side.
- **Separate Python service vs. TS rewrite of RAG.** Chosen: separate service. Reusing
  the verified RAG beats rewriting hybrid retrieval in TS. Cost: another deployable.
- **Local embeddings vs. hosted embedding API.** Start local (proven), measure,
  consider hosted to cut image size / cold start (FR-7).
- **Provider portability.** DeepSeek verified via `OPENAI_BASE_URL` with no code
  change; provider choice is config/cost, not code.

---

## 11. Risks, legal & compliance

| Risk | Severity | Mitigation |
|---|---|---|
| **This repo has no LICENSE file** | **High / blocker** | Add an explicit license (or clarify intended terms) before any commercial reuse/integration. Top open item. |
| **Wrong exemption verdict (legal harm)** | **High** | Deterministic engine + 100%-passing scenario fixtures in CI; `needs_review` on any ambiguity; persistent "informational, not legal advice" disclaimer; cite the exact § subsection so users can verify. |
| **Stale inflation-adjusted threshold** | **High** | Threshold is a dated config constant with `asOf` shown in UI; scheduled review against FDA's *FSMA Inflation Adjusted Cut Offs* page (P8); a wrong number flips verdicts near the boundary. |
| Presents *draft* guidance as final | High | Indexed Q&A is the Feb 2026 **draft**. Label clearly; prefer finalized guidance; re-ingest on updates. |
| Perceived as legal advice | High | Persistent disclaimer (FR-11/FR-A3); scope to "general information from FDA guidance." |
| Self-reported FTL membership is wrong | Medium | `unsure → needs_review`; ship FTL lookup fast-follow (§6.3); rationale names the FTL category so users can sanity-check. |
| Hallucination / wrong RAG answer | High | Citation contract + scope guardrail; offline faithfulness eval gates launch; show sources. RAG never answers exemption. |
| Stale index | Medium | Scheduled re-ingest (P8) + `status` surfacing build date. |
| LLM cost / endpoint abuse | Medium | Server-side keys, rate limiting, input caps, cheaper model default. (Exemption checker has no such cost surface.) |
| Service downtime degrades host page | Medium | Graceful fallback (FR-13); both widgets additive; exemption checker has no remote dependency. |

---

## 12. Open questions

1. **Licensing** of this repo — what terms allow reuse/integration? (Blocks P0.)
2. Who **owns the inflation-threshold config** and review cadence (FR-A4, P8)?
3. ~~Do we ship the **FTL lookup** (§6.3) in v1 or as a fast-follow?~~ **Shipped**
   for the server path (`shared/ftl-categories.json`, used by the Tally webhook
   mapper); the in-widget crop checklist remains a fast-follow.
4. Production LLM provider — OpenAI vs. DeepSeek (cost, data handling, latency)?
5. Hosting target for the RAG service — Render / Railway / Fly / other?
6. Gate either surface behind email capture, or keep fully open?
7. Should the **not_exempt** verdict tie directly into the product CTA / onboarding?

---

## 13. Appendix — evaluation of this repo

`RAG-fda-demo` was cloned, installed, and exercised end-to-end before writing this:

- **Build/tests:** clean install (Python 3.12); 5/5 unit tests pass.
- **Ingest:** fetched the real FDA PDFs (`fda.gov/media/191182` Q&A draft Feb 2026;
  `fda.gov/media/168142` Small Entity Compliance Guide May 2023) → **193 chunks**
  (23 Q&A pairs + 36 Q&A context + 134 paragraph windows) with rich metadata.
- **Retrieval:** `search "TLC"` ranks "Traceability Lot Codes" chunks first; `eval`
  routes representative questions to correct sections (Farms / Shellfish / Critical
  Tracking Events).
- **Generation (LLM path, via DeepSeek):** the $20k-tomato exemption question
  produced a faithful answer citing § 1.1305(a)(1)(ii) and the guidance's own
  $20k-tomatoes + $20k-squash worked example, with real chunk-id + URL citations.
  *(This is exactly the kind of question the new deterministic engine will answer
  without the LLM — the guidance text confirms the rule the engine encodes.)*
- **Guardrail:** "drug labeling" question correctly refused (`mode: extractive`, no
  LLM call).
- **Portability:** ran against DeepSeek unchanged via `OPENAI_BASE_URL`.

**Exemption rules grounding.** The § 1.1305 subsections encoded by the Tier-A engine
are present in the indexed guidance: (a)(1)(ii) $25k produce-farm threshold,
(b) direct-to-consumer, (c)/(d) packaging/kill-step partial exemptions, (e) rarely
consumed raw, (f) NSSP shellfish, (h) commingling, (i) small RFE, (j)/(k) RFE/
restaurant, (l) farm-to-school, (m) fishing vessel, (n) consolidator of unpacked
produce — verified by scanning `data/raw/qa_guidance.json`.

**Applicability to other FDA sources:** the fetch/storage/retrieval scaffolding is
generic, but domain knobs are hardcoded to the Food Traceability Rule
(`SECTION_KEYWORDS`, `ENTITY_KEYWORDS` in
[`chunking.py`](../src/fda_traceability_rag/chunking.py);
`DOMAIN_TERMS`/`OUT_OF_SCOPE_TERMS` in
[`generation.py`](../src/fda_traceability_rag/generation.py); the eval set in
[`cli.py`](../src/fda_traceability_rag/cli.py)). Reusable for traceability-adjacent
sources; an unrelated FDA domain requires editing those dictionaries. Making it
config-driven / multi-domain is a possible future enhancement, out of scope here.
