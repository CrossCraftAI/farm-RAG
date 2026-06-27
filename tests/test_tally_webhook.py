"""Tests for the Tally lead-gen → exemption flow (FTL lookup, mapper, webhook).

The webhook fixture mirrors the real two-row example (Oscar Kwan): a 1,000+ acre
California leafy-greens farm doing $1M-$5M across wholesale/grocery/direct. Expected
deterministic verdict: not_exempt (on the FTL, far above the $25k threshold, not
direct-to-consumer only).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json

from fda_traceability_rag.ftl import crops_on_ftl, ftl_category_for
from service.tally_mapping import map_submission, revenue_band_max


def _checkbox(label, *texts):
    options = [{"id": f"opt_{i}", "text": t} for i, t in enumerate(texts)]
    return {
        "key": label.lower().replace(" ", "_"),
        "label": label,
        "type": "CHECKBOXES",
        "value": [o["id"] for o in options],
        "options": options,
    }


def _text(label, value):
    return {"key": label.lower().replace(" ", "_"), "label": label, "type": "INPUT_TEXT", "value": value}


OSCAR_DATA = {
    "submissionId": "QoAEVB8",
    "respondentId": "vGdz79Q",
    "fields": [
        _text("First Name", "Oscar"),
        _text("Last Name", "Kwan"),
        _text("Email (We'll send your results to this address)", "oscar@binox.com.hk"),
        _text("Phone number", "96998921"),
        _text("State of your main farm", "California"),
        _text("Farm Size", "Over 1,000 acres"),
        _text("Annual Produce Sales", "$1M – $5M"),
        _checkbox(
            "Main Crop Type (Select all that apply)",
            "Leafy greens",
            "Herbs",
        ),
        _checkbox(
            "Which steps do you handle on your farm? (Select all that apply)",
            "Cooling before packing",
            "Initial packing",
        ),
        _checkbox(
            "Distribution Channel (Select all that apply)",
            "Wholesalers or distributors",
            "Direct to consumers (farmers markets, CSA, farm stand, online)",
            "National or regional grocery stores (Walmart, Kroger, etc.)",
        ),
        _text("What's your #1 headache right now?", "Paperwork burden"),
        _text(
            "For a tool that manages produce records in your supply chain, what price feels fair to you?",
            "$50 – $99/mo",
        ),
        # New exemption questions (2026-06-25 form update)
        _text("Do you grow any varieties of the crops listed above that are rarely or never consumed raw? (e.g., certain squash varieties, potatoes destined for processing)", "No"),
        _text("Do you sell or donate any produce to school meal programs or child nutrition programs?", "No"),
        _text("Does the food you produce undergo a kill step (cooking, pasteurization, or similar pathogen-reduction process) after it leaves your operation?", "No"),
    ],
}


def test_ftl_lookup_leafy_greens_and_herbs():
    assert ftl_category_for("Leafy greens (fresh-cut)") == "leafy_greens"
    assert ftl_category_for("Herbs") == "herbs"
    assert ftl_category_for("Wheat") is None
    assert "leafy_greens" in crops_on_ftl(["Leafy greens", "Wheat"])


def test_revenue_band_max():
    assert revenue_band_max("$1M – $5M") == 5_000_000
    assert revenue_band_max("Under $25,000") == 25_000
    assert revenue_band_max("$5M+") is None  # open-ended


def test_oscar_maps_to_not_exempt():
    answers, profile = map_submission(OSCAR_DATA)
    assert answers["handlesFtlFood"] == "yes"
    assert "leafy_greens" in answers["ftlCategories"]
    assert "wholesale_distribution" in answers["salesChannels"]
    assert "direct_consumer" in answers["salesChannels"]
    assert answers["produce3yrAvgUsd"] == 5_000_000  # far above $25k

    from fda_traceability_rag.exemption import SurveyAnswers, evaluate_exemption

    result = evaluate_exemption(SurveyAnswers.from_camel(answers))
    assert result.verdict == "not_exempt"
    assert profile["email"] == "oscar@binox.com.hk"
    assert profile["willingnessToPay"] == "$50 – $99/mo"
    # New fields populated
    assert profile["rarelyConsumedRaw"] == "No"
    assert profile["farmToSchool"] == "No"
    assert profile["killStep"] == "No"
    # New engine fields wired through
    assert answers["rarelyConsumedRawVariety"] == False
    assert answers["farmToSchoolProgram"] == False
    assert answers["downstreamKillStep"] == False


def test_direct_only_small_farm_is_exempt():
    data = {
        "submissionId": "X",
        "fields": [
            _text("Annual Produce Sales", "Under $25,000"),
            _checkbox("Main Crop Type (Select all that apply)", "Tomatoes"),
            _checkbox(
                "Distribution Channel (Select all that apply)",
                "Direct to consumers (farmers markets, CSA, farm stand, online)",
            ),
        ],
    }
    answers, _ = map_submission(data)
    from fda_traceability_rag.exemption import SurveyAnswers, evaluate_exemption

    result = evaluate_exemption(SurveyAnswers.from_camel(answers))
    # direct-to-consumer only -> exempt under 1.1305(b)
    assert result.verdict == "exempt"
    assert any(r.rule_id == "direct_to_consumer" for r in result.matched_rules)


def test_rarely_consumed_raw_maps_to_true():
    """Yes -> True, No/Maybe -> False"""
    data = {
        "submissionId": "R1",
        "fields": [
            _text("Annual Produce Sales", "Under $25,000"),
            _checkbox("Main Crop Type (Select all that apply)", "Tomatoes"),
            _checkbox("Distribution Channel (Select all that apply)", "Direct to consumers (farmers markets, CSA, farm stand, online)"),
            _text("Do you grow any varieties of the crops listed above that are rarely or never consumed raw? (e.g., certain squash varieties, potatoes destined for processing)", "Yes"),
        ],
    }
    answers, _ = map_submission(data)
    assert answers["rarelyConsumedRawVariety"] == True

    data2 = dict(data, submissionId="R2")
    data2["fields"] = [f for f in data["fields"] if "rarely" not in str(f.get("label", ""))]
    data2["fields"].append(_text("Do you grow any varieties of the crops listed above that are rarely or never consumed raw? (e.g., certain squash varieties, potatoes destined for processing)", "Maybe"))
    answers2, _ = map_submission(data2)
    assert answers2["rarelyConsumedRawVariety"] == False


def test_farm_to_school_maps_to_true():
    data = {
        "submissionId": "FS1",
        "fields": [
            _text("Annual Produce Sales", "Under $25,000"),
            _checkbox("Main Crop Type (Select all that apply)", "Tomatoes"),
            _checkbox("Distribution Channel (Select all that apply)", "Direct to consumers (farmers markets, CSA, farm stand, online)"),
            _text("Do you sell or donate any produce to school meal programs or child nutrition programs?", "Yes"),
        ],
    }
    answers, _ = map_submission(data)
    assert answers["farmToSchoolProgram"] == True


def test_kill_step_maps_only_when_documented():
    data = {
        "submissionId": "KS1",
        "fields": [
            _text("Annual Produce Sales", "Under $25,000"),
            _checkbox("Main Crop Type (Select all that apply)", "Shell eggs"),
            _checkbox("Distribution Channel (Select all that apply)", "Direct to consumers (farmers markets, CSA, farm stand, online)"),
            _text("Does the food you produce undergo a kill step (cooking, pasteurization, or similar pathogen-reduction process) after it leaves your operation?", "Yes, and the kill step is documented"),
        ],
    }
    answers, _ = map_submission(data)
    assert answers["downstreamKillStep"] == True

    # Undocumented kill step -> False (conservative)
    data2 = dict(data, submissionId="KS2")
    data2["fields"] = [f for f in data["fields"] if "kill step" not in str(f.get("label", ""))]
    data2["fields"].append(_text("Does the food you produce undergo a kill step (cooking, pasteurization, or similar pathogen-reduction process) after it leaves your operation?", "Yes, but I'm not sure about documentation"))
    answers2, _ = map_submission(data2)
    assert answers2["downstreamKillStep"] == False


def test_channel_mapping_covers_all_7_options():
    data = {
        "submissionId": "CH1",
        "fields": [
            _text("Annual Produce Sales", "Under $25,000"),
            _checkbox("Main Crop Type (Select all that apply)", "Tomatoes"),
            _checkbox(
                "Distribution Channel (Select all that apply)",
                "Direct to consumers (farmers markets, CSA, farm stand, online)",
                "Wholesalers or distributors",
                "National or regional grocery stores (Walmart, Kroger, etc.)",
                "Local grocery stores",
                "Foodservice or institutions (restaurants, schools, hospitals)",
                "Food processors or manufacturers",
            ),
        ],
    }
    answers, _ = map_submission(data)
    channels = answers["salesChannels"]
    assert "direct_consumer" in channels
    assert "wholesale_distribution" in channels
    assert "direct_to_rfe_restaurant" in channels  # foodservice/institutions
    # "Other" not mapped -> just not present
    assert len(channels) == 3  # direct_consumer, wholesale_distribution, direct_to_rfe_restaurant


def test_other_crop_free_text_merged_into_crops():
    """When 'Other' is selected in the crop multi-select, the free-text value
    appears as a separate field with label 'Other'. The mapper merges it into
    the crops list so it gets FTL keyword checked."""
    data = {
        "submissionId": "OC1",
        "fields": [
            _text("Annual Produce Sales", "Under $25,000"),
            _checkbox("Main Crop Type (Select all that apply)", "Tomatoes", "Other"),
            _text("Other", "mango"),
            _checkbox(
                "Distribution Channel (Select all that apply)",
                "Direct to consumers (farmers markets, CSA, farm stand, online)",
            ),
        ],
    }
    answers, profile = map_submission(data)
    # "mango" matches tropical_tree_fruits FTL keyword
    assert "tropical_tree_fruits" in answers["ftlCategories"]
    assert "tomatoes" in answers["ftlCategories"]
    assert "mango" in profile["crops"]
    assert answers["handlesFtlFood"] == "yes"


def test_webhook_endpoint_with_signature():
    from fastapi.testclient import TestClient

    import service.app as app_module

    app_module.TALLY_SIGNING_SECRET = "shh"
    client = TestClient(app_module.app)

    body = json.dumps({"data": OSCAR_DATA}).encode()
    sig = base64.b64encode(hmac.new(b"shh", body, hashlib.sha256).digest()).decode()

    bad = client.post("/webhooks/tally", content=body, headers={"tally-signature": "wrong"})
    assert bad.status_code == 401

    ok = client.post("/webhooks/tally", content=body, headers={"tally-signature": sig})
    assert ok.status_code == 200
    payload = ok.json()
    assert payload["verdict"] == "not_exempt"
    assert "Oscar" in payload["customerEmail"]["body"]
    assert payload["leadRow"]["email"] == "oscar@binox.com.hk"
    assert payload["leadRow"]["verdict"] == "not_exempt"
    assert "New FSMA 204 lead" in payload["slackText"]

    app_module.TALLY_SIGNING_SECRET = ""  # reset for other tests
