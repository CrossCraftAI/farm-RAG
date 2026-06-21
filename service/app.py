"""FastAPI wrapper over this repo (PRD Tier B) plus the deterministic exemption
engine (PRD Tier A's Python mirror).

Endpoints:
  GET  /health   - liveness + whether the RAG index is loadable
  GET  /status   - chunk count and index presence
  POST /ask       - hybrid-retrieval + citation-aware answer (heavy: loads the index)
  POST /exempt    - deterministic FSMA 204 exemption verdict (no ML, no index)

The /exempt path deliberately has no dependency on the vector index or any model,
so it stays available even when the RAG stack is absent or warming.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, List, Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from fda_traceability_rag.exemption import SurveyAnswers, evaluate_exemption
from service.responses import build_customer_message, build_lead_row, build_slack_text
from service.tally_mapping import map_submission

logger = logging.getLogger("farm-rag")

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")

# M15: None = unset (refuse webhooks); "" = explicit opt-out (skip verification);
# any other value = the HMAC-SHA256 signing secret.
_TSS_RAW = os.getenv("TALLY_SIGNING_SECRET")
TALLY_SIGNING_SECRET: Optional[str] = None if _TSS_RAW is None else _TSS_RAW

# M16: empty = deny all by default; "*" must be set explicitly for dev.
_ALLOWED_ORIGINS_RAW = os.getenv("ALLOWED_ORIGINS", "")
_ALLOWED_ORIGINS = [o.strip() for o in _ALLOWED_ORIGINS_RAW.split(",") if o.strip()]
_MAX_QUESTION_LEN = 1000

app = FastAPI(
    title="farm-RAG service",
    version="0.1.0",
    description="FSMA 204 exemption checker + FDA Food Traceability Rule RAG assistant.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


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


class ExemptRequest(BaseModel):
    # camelCase to match the shared fixtures / the TS engine.
    entityType: str
    handlesFtlFood: Literal["yes", "no", "unsure"] = "unsure"
    ftlCategories: List[str] = []
    produce3yrAvgUsd: Optional[float] = None
    salesChannels: List[str] = []
    rfeFullTimeEquivEmployees: Optional[float] = None
    downstreamKillStep: bool = False
    rarelyConsumedRawVariety: bool = False
    shellfishUnderNssp: bool = False
    farmToSchoolProgram: bool = False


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
        "exempt_engine": "ready",  # always available; no dependencies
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
def ask(req: AskRequest) -> AskResponse:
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


@app.post("/exempt")
def exempt(req: ExemptRequest) -> dict[str, Any]:
    answers = SurveyAnswers.from_camel(req.model_dump())
    return evaluate_exemption(answers).to_dict()


def _verify_tally_signature(raw_body: bytes, signature: Optional[str]) -> bool:
    """Verify Tally's HMAC-SHA256 signature header against the signing secret.

    Returns True when the signature is valid.
    Raises HTTPException(500) when TALLY_SIGNING_SECRET is unset (misconfiguration).
    Returns True with a warning when TALLY_SIGNING_SECRET is explicitly empty
    (opt-out for n8n-fronted deployments on a trusted network).
    Returns False when the signature is missing or invalid.
    """
    if TALLY_SIGNING_SECRET is None:
        raise HTTPException(
            status_code=500,
            detail="TALLY_SIGNING_SECRET not configured — webhook verification cannot run",
        )
    if TALLY_SIGNING_SECRET == "":
        logger.warning(
            "TALLY_SIGNING_SECRET is empty — HMAC verification skipped. "
            "This is safe only when n8n fronts the call on a trusted network."
        )
        return True
    if not signature:
        return False
    digest = hmac.new(TALLY_SIGNING_SECRET.encode(), raw_body, hashlib.sha256).digest()
    expected = base64.b64encode(digest).decode()
    return hmac.compare_digest(expected, signature)


@app.post("/webhooks/tally")
async def tally_webhook(request: Request) -> dict[str, Any]:
    """Receive a Tally submission, run the deterministic engine, and return the
    deliverables for an orchestrator (n8n) to fan out: a customer message, a flat
    Google-Sheets lead row, and a Slack string. This endpoint performs no delivery
    and holds no Google/email credentials — n8n owns that via its OAuth nodes.
    """
    raw = await request.body()
    signature = request.headers.get("tally-signature") or request.headers.get("Tally-Signature")
    if not _verify_tally_signature(raw, signature):
        raise HTTPException(status_code=401, detail="Invalid Tally signature")

    import json

    payload = json.loads(raw or b"{}")
    data = payload.get("data", payload)  # accept the full webhook or just its data
    answers_camel, profile = map_submission(data)
    result = evaluate_exemption(SurveyAnswers.from_camel(answers_camel))

    return {
        "ok": True,
        "verdict": result.verdict,
        "mappedAnswers": answers_camel,
        "result": result.to_dict(),
        "customerEmail": build_customer_message(result, profile),
        "leadRow": build_lead_row(result, profile, answers_camel),
        "slackText": build_slack_text(result, profile),
    }
