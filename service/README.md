# farm-RAG service (Tier B)

A thin FastAPI layer over the RAG engine in [`../src`](../src) plus the deterministic
exemption engine. See the architecture in
[`../docs/prd-farmersfront-integration.md`](../docs/prd-farmersfront-integration.md).

## Run locally

```bash
pip install -e ".[service]"
fda-rag ingest            # build the index once (or mount a prebuilt DATA_DIR)
uvicorn service.app:app --reload --port 8000
```

## Endpoints

| Method | Path | Purpose | Needs index? |
|---|---|---|---|
| GET | `/health` | liveness + whether the RAG index is loadable | no |
| GET | `/status` | chunk count, index presence, chat model | no |
| POST | `/ask` | hybrid retrieval + citation-aware answer | **yes** |
| POST | `/exempt` | deterministic FSMA 204 exemption verdict | no |

`/exempt` has no ML / index dependency, so it stays available even when the heavy RAG
stack is absent or warming. In most deployments the embeddable widget computes the
verdict client-side and never calls this endpoint; `/exempt` exists for server-side
use, logging, and parity testing against the TypeScript engine.

### POST /ask

```json
{ "question": "What is a CTE?", "top_k": 6 }
```
→
```json
{
  "answer": "…",
  "mode": "llm",
  "in_scope": true,
  "citations": [
    { "chunk_id": "qa_guidance:0007", "section": "Farms", "title": "…", "source_url": "https://www.fda.gov/…" }
  ]
}
```

### POST /exempt

Body is the camelCase `SurveyAnswers` shape (see
[`../shared/fsma204-rules.md`](../shared/fsma204-rules.md)):

```json
{ "entityType": "produce_farm", "handlesFtlFood": "yes",
  "produce3yrAvgUsd": 20000, "salesChannels": ["wholesale_distribution"] }
```
→
```json
{ "verdict": "exempt",
  "matchedRules": [ { "ruleId": "small_produce_farm", "subsection": "§ 1.1305(a)(1)(ii)", "scope": "full", "rationale": "…", "citation": { "sourceUrl": "…" } } ],
  "nextSteps": [],
  "disclaimer": "Informational only … not legal advice." }
```

## Config (env)

| Var | Default | Notes |
|---|---|---|
| `OPENAI_API_KEY` | _(empty)_ | empty → extractive answers |
| `OPENAI_BASE_URL` | _(OpenAI)_ | point at a compatible provider (e.g. DeepSeek) |
| `CHAT_MODEL` | `gpt-4o-mini` | |
| `DATA_DIR` | `data` | index location |
| `ALLOWED_ORIGINS` | `*` | comma-separated CORS allowlist |

## Docker

```bash
docker build -t farm-rag .          # ingests the index at build time (needs network)
docker run -p 8000:8000 --env-file .env farm-rag
```
