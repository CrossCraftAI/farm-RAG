# farm-RAG — "Ask about FSMA 204" Food Traceability RAG (Tier B)

A local-first hybrid RAG over the FDA Food Traceability Rule (FSMA 204, 21 CFR
Part 1, Subpart S) guidance, for free-text questions, served as a microservice.
The LLM answers questions grounded in retrieved FDA passages with citations — it
**never decides exemption**.

> **Tier A lives elsewhere.** The deterministic FSMA 204 exemption checker (the
> TypeScript engine + React widget, the Python engine, and the Tally lead-gen
> webhook) was split into its own dependency-light, farmer-facing service:
> **[farm-Survey](../farm-Survey)**. The canonical exemption spec + parity fixtures
> now live in the **fsma204-shared** repo, consumed by farm-Survey as a git submodule.
> This repo is the heavy (PyTorch + embedding model) RAG service only.

Full design: [`docs/prd-farmersfront-integration.md`](docs/prd-farmersfront-integration.md).

## RAG source documents

- Questions and Answers About the Requirements for Additional Traceability Records for Certain Foods
- Small Entity Compliance Guide: Requirements for Additional Traceability Records for Certain Foods

The RAG follows a hybrid retrieval design: Q&A-aware chunking, paragraph-window chunking for narrative guidance, Chroma dense vectors, BM25 keyword matching for regulatory acronyms and section numbers, metadata boosts, optional reranking, and citation-aware answer generation.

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

A thin FastAPI wrapper exposes the RAG:

```bash
pip install -e ".[service]"
uvicorn service.app:app --reload --port 8000
```

`GET /health`, `GET /status`, and `POST /ask`. See [`service/README.md`](service/README.md).
Provider-portable (OpenAI and DeepSeek via `OPENAI_BASE_URL`, no code change). A
`Dockerfile` builds the heavy RAG image.

> The deterministic `/exempt` endpoint and the Tally `/webhooks/tally` lead-gen flow
> moved to the **[farm-Survey](../farm-Survey)** service. n8n calls farm-Survey as a
> checkpoint; for `not_exempt` / `needs_review` verdicts it can optionally hand the
> farmer's free-text questions to this RAG's `/ask`.

## Productizing this demo

The full productization design — two-tier architecture, the deterministic exemption
engine, the embeddable widget, API contract, phased plan, and risks — is in
[`docs/prd-farmersfront-integration.md`](docs/prd-farmersfront-integration.md). Note
that Tier A has since been extracted into the separate farm-Survey repo.
