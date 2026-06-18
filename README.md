# farm-RAG — FSMA 204 exemption checker + Food Traceability RAG

Two complementary FSMA 204 (FDA Food Traceability Rule, 21 CFR Part 1, Subpart S)
surfaces, deliberately split by weight and determinism:

- **Tier A — deterministic exemption checker** ([`web/`](web/)): a tiny,
  dependency-free TypeScript engine + embeddable React widget. A visitor fills a
  Tally survey; on submit it returns a **reproducible verdict** — Exempt / Partially
  exempt / Not exempt / Needs review — mapped to the exact § 1.1305 subsection, with
  a rationale and FDA citation. No backend, no ML, no API keys. This is the piece
  that embeds in a landing page.
- **Tier B — "Ask about FSMA 204" RAG** ([`src/`](src/) + [`service/`](service/)):
  a local-first hybrid RAG over the FDA guidance for free-text questions, served as a
  separate microservice. The LLM **never decides exemption**.

The exemption rules are authored once as a canonical spec
([`shared/fsma204-rules.md`](shared/fsma204-rules.md)) with a labeled scenario set
([`shared/exemption-scenarios.json`](shared/exemption-scenarios.json)) that **both**
the TypeScript and Python implementations are tested against, so they cannot drift.

Full design: [`docs/prd-farmersfront-integration.md`](docs/prd-farmersfront-integration.md).

## RAG source documents

- Questions and Answers About the Requirements for Additional Traceability Records for Certain Foods
- Small Entity Compliance Guide: Requirements for Additional Traceability Records for Certain Foods

The RAG follows a hybrid retrieval design: Q&A-aware chunking, paragraph-window chunking for narrative guidance, Chroma dense vectors, BM25 keyword matching for regulatory acronyms and section numbers, metadata boosts, optional reranking, and citation-aware answer generation.

## Exemption checker (Tier A)

```bash
cd web
npm install
npm test        # validates the engine against shared/exemption-scenarios.json
npm run demo    # interactive demo at http://localhost:5173 (drives the engine live)
```

Embed in a host app:

```tsx
import { ExemptionChecker } from "@farmersfront/fsma204-exemption";

<ExemptionChecker
  tallyFormId="wAbCdE"
  cta={{ label: "Get FSMA-ready with FarmersFront", href: "/signup" }}
/>;
```

Use the engine headless (browser or server):

```ts
import { evaluateExemption } from "@farmersfront/fsma204-exemption/engine";

evaluateExemption({
  entityType: "produce_farm",
  handlesFtlFood: "yes",
  produce3yrAvgUsd: 20000,
  salesChannels: ["wholesale_distribution"],
}); // -> { verdict: "exempt", matchedRules: [§ 1.1305(a)(1)(ii)], ... }
```

## RAG Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Build the local index:

```bash
fda-rag ingest
```

Ask a question:

```bash
fda-rag ask "What is a CTE?"
```

Without an API key, `ask` returns an extractive answer from retrieved passages. To enable a synthesized answer:

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY
fda-rag ask "Is a farm with $20k in tomato sales exempt?"
```

## Commands

```bash
fda-rag ingest              # fetch FDA sources, chunk, embed, and index
fda-rag ingest --from-cache # rebuild from data/raw/*.json
fda-rag search "TLC"        # inspect retrieved chunks only
fda-rag ask "What is a KDE?"# retrieve + generate an answer with citations
fda-rag eval                # small retrieval smoke test
fda-rag status              # show local index status
```

## Pipeline Design

Ingestion downloads the FDA landing pages and prefers linked PDF downloads when available. PDFs are extracted with `pypdf`; HTML fallback extraction uses `BeautifulSoup`.

Chunking is document-specific:

- Q&A guidance is split into question-answer pairs whenever possible.
- The compliance guide is split into paragraph windows with token overlap.
- Each chunk gets metadata for source, section, entity type, document type, chunk id, and original URL.

Retrieval combines:

- Chroma dense search with `BAAI/bge-base-en-v1.5`.
- BM25 sparse search for exact terms such as `CTE`, `KDE`, `TLC`, and `§1.1305`.
- Section and entity boosts inferred from the user query.
- Optional cross-encoder reranking via `--rerank`.

Generation uses `OPENAI_API_KEY` when present. The prompt requires answers to stay inside retrieved FDA context and cite chunk ids and sections. When no key is set, the CLI returns the top retrieved passages as an extractive answer.

## Project Layout

```text
src/fda_traceability_rag/
  sources.py      # FDA fetch and PDF/HTML extraction
  chunking.py     # Q&A and narrative chunking with metadata
  storage.py      # JSONL chunk store and Chroma vector index
  retrieval.py    # hybrid dense + BM25 retrieval
  generation.py   # optional LLM synthesis with citation guardrails
  cli.py          # Typer CLI
tests/
  test_chunking.py
  test_retrieval.py
```

## Evaluation Ideas

Start with:

```bash
fda-rag eval
```

Then manually inspect faithfulness and retrieval recall for targeted questions:

- "Is a farm with $20k in tomato sales exempt?"
- "What records does a small retailer need for shellfish?"
- "What is a CTE?"
- "Does the rule apply to foreign firms?"
- "What are FDA rules on drug labeling?"

For a production-grade evaluation suite, add labeled expected chunks and run faithfulness, answer relevance, and context recall with a tool such as RAGAS.

## Service (Tier B)

A thin FastAPI wrapper exposes the RAG and the exemption engine:

```bash
pip install -e ".[service]"
uvicorn service.app:app --reload --port 8000
```

`GET /health`, `GET /status`, `POST /ask`, `POST /exempt`, and `POST /webhooks/tally`.
`/exempt` and `/webhooks/tally` have no ML/index dependency. See
[`service/README.md`](service/README.md). Provider-portable (OpenAI and DeepSeek via
`OPENAI_BASE_URL`, no code change). A `Dockerfile` builds the heavy RAG image; the
Tier-A widget needs none of it.

### Tally lead-gen form → n8n → engine

The FarmersFront lead-gen Tally form is wired through **n8n** (which holds the
Google/Gmail OAuth) to `POST /webhooks/tally`, which maps the submission (crop →
[FTL lookup](shared/ftl-categories.json), revenue band, channels), runs the
deterministic engine, and returns a customer email + a flat Google-Sheets lead row +
a Slack string for n8n to deliver. The service holds no Google/email secrets. Full
wiring: [`docs/n8n-tally-integration.md`](docs/n8n-tally-integration.md).

## Productizing this demo

The full productization design — two-tier architecture, the deterministic exemption
engine, the embeddable widget, API contract, phased plan, and risks — is in
[`docs/prd-farmersfront-integration.md`](docs/prd-farmersfront-integration.md).
