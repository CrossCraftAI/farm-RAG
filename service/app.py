"""FastAPI wrapper over the FDA Food Traceability RAG (PRD Tier B).

Endpoints:
  GET  /health   - liveness + whether the RAG index is loadable
  GET  /status   - chunk count and index presence
  POST /ask       - hybrid-retrieval + citation-aware answer (heavy: loads the index)

The deterministic FSMA 204 exemption checker (Tier A) lives in its own service,
``farm-Survey`` — it has no ML/index dependency and is deployed separately. The LLM
here never decides exemption.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, List, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Configure structured JSON logging before anything else creates a logger, so
# import-time records from the RAG modules below inherit the JSON formatter.
from service.logging_config import setup_logging

setup_logging()

from service.middleware import RequestIDMiddleware, rate_limiter, require_api_key  # noqa: E402

logger = logging.getLogger("farm-rag")

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")

# Empty = deny all origins by default; "*" must be set explicitly for dev.
_ALLOWED_ORIGINS_RAW = os.getenv("ALLOWED_ORIGINS", "")
_ALLOWED_ORIGINS = [o.strip() for o in _ALLOWED_ORIGINS_RAW.split(",") if o.strip()]
_MAX_QUESTION_LEN = 1000

app = FastAPI(
    title="farm-RAG service",
    version="0.1.0",
    description="FDA Food Traceability Rule (FSMA 204) RAG assistant.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
# Tag every request with an X-Request-Id and bind it to the logging context var.
app.add_middleware(RequestIDMiddleware)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- models
class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=_MAX_QUESTION_LEN)
    top_k: int = Field(6, ge=1, le=20)


class Citation(BaseModel):
    chunk_id: str
    section: str
    title: str
    source_url: str


class AskResponse(BaseModel):
    answer: str
    mode: Literal["llm", "extractive"]
    in_scope: bool
    citations: List[Citation]


# --------------------------------------------------------------------------- RAG deps
@lru_cache(maxsize=1)
def _retriever():
    """Lazily build the (heavy) hybrid retriever once, on first /ask."""
    from fda_traceability_rag.retrieval import HybridRetriever

    return HybridRetriever(DATA_DIR)


@lru_cache(maxsize=1)
def _generator():
    from fda_traceability_rag.generation import AnswerGenerator

    return AnswerGenerator(model=CHAT_MODEL)


def _chunk_count() -> int:
    from fda_traceability_rag.storage import ChunkStore

    path = DATA_DIR / "processed" / "chunks.jsonl"
    if not path.exists():
        return 0
    return len(ChunkStore(path).read())


# --------------------------------------------------------------------------- routes
@app.get("/health")
def health() -> dict[str, Any]:
    chunks_present = (DATA_DIR / "processed" / "chunks.jsonl").exists()
    index_present = (DATA_DIR / "chroma").exists()
    return {
        "status": "ok",
        "rag_index_present": chunks_present and index_present,
    }


@app.get("/status")
def status() -> dict[str, Any]:
    return {
        "chunks": _chunk_count(),
        "chunk_file_present": (DATA_DIR / "processed" / "chunks.jsonl").exists(),
        "chroma_present": (DATA_DIR / "chroma").exists(),
        "chat_model": CHAT_MODEL,
    }


@app.post("/ask", response_model=AskResponse)
def ask(
    req: AskRequest,
    request: Request,
    _auth: None = Depends(require_api_key),
) -> AskResponse:
    # /ask is the expensive LLM path: gate it behind an API key (skipped when
    # API_KEY is unset, e.g. local dev/tests) and a per-IP rate limit.
    rate_limiter.check(request)

    from fda_traceability_rag.generation import _is_in_scope

    try:
        results = _retriever().retrieve(req.question, top_k=req.top_k)
    except RuntimeError as exc:  # index not built
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    answer = _generator().answer(req.question, results)
    in_scope = bool(results) and results[0].score >= 0.08 and _is_in_scope(req.question, results)
    citations = [
        Citation(
            chunk_id=r.chunk.chunk_id,
            section=r.chunk.section,
            title=r.chunk.title,
            source_url=r.chunk.source_url,
        )
        for r in results
    ]
    return AskResponse(
        answer=answer.text,
        mode="llm" if answer.used_llm else "extractive",
        in_scope=in_scope,
        citations=citations,
    )
