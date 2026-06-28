"""Integration tests for the farm-RAG (Tier B) FastAPI service endpoints.

Uses TestClient to exercise /health, /status, and /ask end-to-end. The RAG
retriever and generator are mocked so no real ChromaDB index or OpenAI API key is
needed. The deterministic exemption checker lives in the separate farm-Survey service.
"""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

# --- configure test environment before importing the app ---
os.environ["DATA_DIR"] = str(Path(__file__).resolve().parent / "__test_data__")
os.environ["API_KEY"] = ""          # no auth for tests
os.environ["ALLOWED_ORIGINS"] = "https://example.com"
os.environ["OPENAI_API_KEY"] = ""   # force extractive mode
os.environ["LOG_LEVEL"] = "WARNING" # keep test output quiet

from service.app import app       # noqa: E402

client = TestClient(app)


# ----------------------------------------------------------------- /health


def test_health_returns_200():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert isinstance(data["rag_index_present"], bool)


# ----------------------------------------------------------------- /status


def test_status_returns_200():
    resp = client.get("/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "chunks" in data
    assert isinstance(data["chunks"], int)
    assert "chat_model" in data


# ----------------------------------------------------------------- /ask


@patch("service.app._retriever")
def test_ask_returns_answer(mock_retriever):
    mock_chunk = MagicMock()
    mock_chunk.chunk_id = "qa-001"
    mock_chunk.section = "§ 1.1305"
    mock_chunk.title = "FDA Q&A Guidance"
    mock_chunk.source_url = "https://example.test/qa"
    mock_chunk.text = "A CTE is a Critical Tracking Event."
    mock_chunk.entity_type = "general"

    result = MagicMock()
    result.chunk = mock_chunk
    result.score = 0.5

    mock_retriever.return_value.retrieve.return_value = [result]

    resp = client.post("/ask", json={"question": "What is a CTE?"})
    assert resp.status_code == 200
    body = resp.json()
    assert "answer" in body
    assert body["mode"] in ("llm", "extractive")
    assert len(body.get("citations", [])) >= 1


def test_ask_empty_question_rejected():
    resp = client.post("/ask", json={"question": ""})
    assert resp.status_code == 422


def test_ask_question_too_long_rejected():
    resp = client.post("/ask", json={"question": "x" * 1001})
    assert resp.status_code == 422


# ----------------------------------------------------------------- CORS


def test_cors_allowed_origin_returns_headers():
    resp = client.options(
        "/health",
        headers={"Origin": "https://example.com", "Access-Control-Request-Method": "GET"},
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "https://example.com"


def test_cors_disallowed_origin_missing_headers():
    resp = client.options(
        "/health",
        headers={"Origin": "https://evil.com", "Access-Control-Request-Method": "GET"},
    )
    assert resp.headers.get("access-control-allow-origin") != "https://evil.com"
