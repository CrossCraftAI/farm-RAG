# farm-RAG service (Tier B)

A thin FastAPI layer over the RAG engine in [`../src`](../src). The deterministic
FSMA 204 exemption checker (Tier A) is a separate service, **farm-Survey**. See the
architecture in [`../docs/prd-farmersfront-integration.md`](../docs/prd-farmersfront-integration.md).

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

The deterministic `POST /exempt` verdict and the Tally `POST /webhooks/tally` lead-gen
flow moved to the separate **farm-Survey** service (no ML/index dependency).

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
