"""Tests for the hardening wiring on the farm-RAG (Tier B) service:

  - require_api_key guards /ask only (skipped when API_KEY is unset)
  - every response carries an X-Request-Id header
"""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Match the environment the other service tests rely on.
os.environ["DATA_DIR"] = str(Path(__file__).resolve().parent / "__test_data__")
os.environ.setdefault("ALLOWED_ORIGINS", "https://example.com")
os.environ["OPENAI_API_KEY"] = ""

from service.app import app  # noqa: E402

client = TestClient(app)


@pytest.fixture
def api_key(monkeypatch):
    """Enable API-key auth for the duration of a test."""
    monkeypatch.setenv("API_KEY", "secret-key")
    return "secret-key"


@pytest.fixture
def no_api_key(monkeypatch):
    """Ensure auth is disabled (dev mode)."""
    monkeypatch.setenv("API_KEY", "")


def _mock_rag():
    """Patch the heavy /ask dependencies so no index or model is needed."""
    chunk = MagicMock(chunk_id="qa-1", section="§1", title="t", source_url="u")
    result = MagicMock(chunk=chunk, score=0.5)
    answer = MagicMock(text="An answer.", used_llm=False)
    retr = patch("service.app._retriever")
    gen = patch("service.app._generator")
    return retr, gen, result, answer


# --------------------------------------------------------------- /ask auth

def test_ask_rejects_missing_api_key_when_configured(api_key):
    resp = client.post("/ask", json={"question": "What is a CTE?"})
    assert resp.status_code == 401


def test_ask_rejects_wrong_api_key(api_key):
    resp = client.post(
        "/ask", json={"question": "What is a CTE?"}, headers={"X-API-Key": "nope"}
    )
    assert resp.status_code == 401


def test_ask_accepts_valid_api_key(api_key):
    retr, gen, result, answer = _mock_rag()
    with retr as mr, gen as mg:
        mr.return_value.retrieve.return_value = [result]
        mg.return_value.answer.return_value = answer
        with patch("fda_traceability_rag.generation._is_in_scope", return_value=True):
            resp = client.post(
                "/ask",
                json={"question": "What is a CTE?"},
                headers={"X-API-Key": api_key},
            )
    assert resp.status_code == 200, resp.text


def test_ask_open_when_api_key_unset(no_api_key):
    retr, gen, result, answer = _mock_rag()
    with retr as mr, gen as mg:
        mr.return_value.retrieve.return_value = [result]
        mg.return_value.answer.return_value = answer
        with patch("fda_traceability_rag.generation._is_in_scope", return_value=True):
            resp = client.post("/ask", json={"question": "What is a CTE?"})
    assert resp.status_code == 200, resp.text


# --------------------------------------------------------------- request id

def test_response_carries_request_id(no_api_key):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-request-id")
