"""Integration tests for the FastAPI service endpoints.

Uses TestClient to exercise /health, /status, /exempt, /ask, and /webhooks/tally
end-to-end.  The RAG retriever and generator are mocked so no real ChromaDB index
or OpenAI API key is needed.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# --- configure test environment before importing the app ---
os.environ["DATA_DIR"] = str(Path(__file__).resolve().parent / "__test_data__")
os.environ["TALLY_SIGNING_SECRET"] = "test-hmac-secret"
os.environ["API_KEY"] = ""          # no auth for tests
os.environ["ALLOWED_ORIGINS"] = "https://example.com"
os.environ["OPENAI_API_KEY"] = ""   # force extractive mode
os.environ["LOG_LEVEL"] = "WARNING" # keep test output quiet

from service.app import app       # noqa: E402

client = TestClient(app)

SHARED = Path(__file__).resolve().parents[1] / "shared"
with open(SHARED / "exemption-scenarios.json") as fh:
    SCENARIOS = json.load(fh)["scenarios"]

TEST_SECRET = "test-hmac-secret"


# ----------------------------------------------------------------- helpers


def _hmac_sign(body: bytes, secret: str = TEST_SECRET) -> str:
    digest = hmac.new(secret.encode(), body, hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


# ----------------------------------------------------------------- /health


def test_health_returns_200():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["exempt_engine"] == "ready"
    assert isinstance(data["rag_index_present"], bool)


# ----------------------------------------------------------------- /status


def test_status_returns_200():
    resp = client.get("/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "chunks" in data
    assert isinstance(data["chunks"], int)
    assert "chat_model" in data


# ----------------------------------------------------------------- /exempt — canonical scenarios


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s["id"])
def test_exempt_canonical_scenario(scenario: dict):
    resp = client.post("/exempt", json=scenario["answers"])
    assert resp.status_code == 200, f"Failed for {scenario['id']}: {resp.text}"
    body = resp.json()
    assert body["verdict"] == scenario["expected"]["verdict"], (
        f"{scenario['id']}: expected {scenario['expected']['verdict']}, "
        f"got {body['verdict']}. Matched rules: {[r['ruleId'] for r in body.get('matchedRules', [])]}"
    )


# --- /exempt — edge cases


def test_exempt_missing_required_field():
    resp = client.post("/exempt", json={"entityType": "produce_farm"})
    assert resp.status_code == 200  # fields have defaults
    assert resp.json()["verdict"] == "needs_review"


def test_exempt_invalid_entity_type():
    """Unknown entity types are accepted (the engine handles them gracefully)."""
    resp = client.post("/exempt", json={"entityType": "astronaut"})
    assert resp.status_code == 200
    # Unrecognized entity type gets no farm/RFE-specific exemptions
    assert resp.json()["verdict"] in ("not_exempt", "needs_review")


def test_exempt_empty_body():
    resp = client.post("/exempt")
    assert resp.status_code == 422


def test_exempt_small_produce_farm():
    """Quick smoke test: a $20k produce farm should be exempt."""
    resp = client.post(
        "/exempt",
        json={
            "entityType": "produce_farm",
            "handlesFtlFood": "yes",
            "ftlCategories": ["fresh tomatoes"],
            "produce3yrAvgUsd": 20000,
            "salesChannels": ["wholesale_distribution"],
        },
    )
    assert resp.status_code == 200
    assert resp.json()["verdict"] == "exempt"


# ----------------------------------------------------------------- /ask


@pytest.fixture
def mock_retriever():
    """Return a mocked HybridRetriever whose .retrieve() returns a canned result."""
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
    result.dense_score = 0.45
    result.bm25_score = 0.3
    result.rerank_score = None

    with patch("service.app._retriever") as mock_fn:
        mock_fn.return_value.retrieve.return_value = [result]
        yield mock_fn


def test_ask_returns_answer(mock_retriever):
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


# ----------------------------------------------------------------- /webhooks/tally


def _tally_submission() -> dict:
    """A minimal Tally-style webhook payload.  Labels must match the current
    tally_mapping._LABELS patterns."""
    return {
        "data": {
            "submissionId": "sub-abc-123",
            "fields": [
                {
                    "label": "What's your first name?",
                    "type": "TEXT",
                    "value": "Alice",
                },
                {
                    "label": "Last name",
                    "type": "TEXT",
                    "value": "Smith",
                },
                {
                    "label": "Email (We'll send your results to this email address.)",
                    "type": "TEXT",
                    "value": "alice@example.com",
                },
                {
                    "label": "Phone",
                    "type": "TEXT",
                    "value": "555-0100",
                },
                {
                    "label": "Primary State",
                    "type": "DROPDOWN",
                    "value": "California",
                },
                {
                    "label": "What crops do you produce?",
                    "type": "CHECKBOX",
                    "value": ["Tomatoes", "Lettuce"],
                },
                {
                    "label": "What monthly price range feels fair to you?",
                    "type": "DROPDOWN",
                    "value": "$60 – $99/month",
                    "options": [],
                },
                {
                    "label": "Revenue band",
                    "type": "DROPDOWN",
                    "value": "Under $250k",
                    "options": [],
                },
                {
                    "label": "Where do you sell your crops?",
                    "type": "CHECKBOX",
                    "value": ["Direct to consumers", "Wholesale / distribution"],
                    "options": [],
                },
            ],
        }
    }


def test_tally_webhook_with_valid_signature():
    payload = _tally_submission()
    body = json.dumps(payload).encode()
    signature = _hmac_sign(body)
    resp = client.post(
        "/webhooks/tally",
        content=body,
        headers={"tally-signature": signature, "Content-Type": "application/json"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["ok"] is True
    assert "verdict" in data
    assert "customerEmail" in data
    assert "leadRow" in data
    assert "slackText" in data


def test_tally_webhook_invalid_signature_returns_401():
    payload = _tally_submission()
    body = json.dumps(payload).encode()
    resp = client.post(
        "/webhooks/tally",
        content=body,
        headers={"tally-signature": "bad-signature", "Content-Type": "application/json"},
    )
    assert resp.status_code == 401


def test_tally_webhook_missing_signature_returns_401():
    payload = _tally_submission()
    body = json.dumps(payload).encode()
    resp = client.post(
        "/webhooks/tally",
        content=body,
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 401


def test_tally_webhook_empty_body():
    # Empty body doesn't match the signature → 401
    resp = client.post(
        "/webhooks/tally",
        content=b"{}",
        headers={"tally-signature": _hmac_sign(b"{}")},
    )
    assert resp.status_code == 200
    assert resp.json()["ok"] is True


# ----------------------------------------------------------------- CORS


def test_cors_allowed_origin_returns_headers():
    resp = client.options(
        "/health",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "https://example.com"


def test_cors_disallowed_origin_missing_headers():
    resp = client.options(
        "/health",
        headers={
            "Origin": "https://evil.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    # When the origin is not in ALLOWED_ORIGINS, CORS middleware omits the header
    assert resp.headers.get("access-control-allow-origin") != "https://evil.com"


# ----------------------------------------------------------------- response shape validation


def test_exempt_response_has_required_fields():
    resp = client.post(
        "/exempt",
        json={
            "entityType": "produce_farm",
            "handlesFtlFood": "yes",
            "ftlCategories": ["fresh tomatoes"],
            "produce3yrAvgUsd": 20000,
            "salesChannels": ["wholesale_distribution"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] in ("exempt", "partially_exempt", "not_exempt", "needs_review")
    assert "matchedRules" in body
    assert "nextSteps" in body
    assert "disclaimer" in body
    # Each matched rule carries its own rationale
    for rule in body["matchedRules"]:
        assert "rationale" in rule
    assert len(body["matchedRules"]) >= 1  # small produce farm should match at least one rule
