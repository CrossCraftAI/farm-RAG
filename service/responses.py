"""Build the deliverables n8n fans out: a customer-facing message, a flat
Google-Sheets lead row, and a Slack notification string. Pure functions — no I/O,
no credentials (n8n owns delivery + OAuth)."""

from __future__ import annotations

from typing import Any

from fda_traceability_rag.exemption import ExemptionResult

_VERDICT_HEADLINE = {
    "exempt": "Good news — your operation looks exempt from FSMA 204",
    "partially_exempt": "Your operation looks partially exempt from FSMA 204",
    "not_exempt": "Your operation is likely subject to FSMA 204",
    "needs_review": "Your FSMA 204 status needs a closer look",
}


def build_customer_message(result: ExemptionResult, profile: dict[str, Any]) -> dict[str, str]:
    name = (profile.get("firstName") or "there").strip()
    headline = _VERDICT_HEADLINE.get(result.verdict, "Your FSMA 204 result")

    lines = [f"Hi {name},", "", headline + "."]
    if result.matched_rules:
        lines.append("")
        lines.append("Why:")
        for r in result.matched_rules:
            lines.append(f"  • {r.label} ({r.subsection}) — {r.rationale}")
    if result.next_steps:
        lines.append("")
        lines.append("What this means / next steps:")
        lines.extend(f"  • {s}" for s in result.next_steps)
    lines += [
        "",
        result.disclaimer,
        "",
        "— FarmersFront",
    ]
    return {"subject": f"{headline}", "body": "\n".join(lines)}


def build_lead_row(
    result: ExemptionResult, profile: dict[str, Any], answers: dict[str, Any]
) -> dict[str, Any]:
    """Flat, Sheets-friendly row (one key per column)."""
    return {
        "submissionId": profile.get("submissionId"),
        "firstName": profile.get("firstName"),
        "lastName": profile.get("lastName"),
        "email": profile.get("email"),
        "phone": profile.get("phone"),
        "state": profile.get("state"),
        "farmSize": profile.get("farmSize"),
        "annualRevenue": profile.get("annualRevenue"),
        "crops": ", ".join(profile.get("crops") or []),
        "ftlCategories": ", ".join(profile.get("ftlCategories") or []),
        "channels": ", ".join(profile.get("channels") or []),
        "stepsHandled": ", ".join(profile.get("stepsHandled") or []),
        "headache": profile.get("headache"),
        "willingnessToPay": profile.get("willingnessToPay"),
        "verdict": result.verdict,
        "matchedRules": ", ".join(r.subsection for r in result.matched_rules),
    }


def build_slack_text(result: ExemptionResult, profile: dict[str, Any]) -> str:
    name = f"{profile.get('firstName') or ''} {profile.get('lastName') or ''}".strip() or "Unknown"
    return (
        f"*New FSMA 204 lead* — {name} ({profile.get('email') or 'no email'})\n"
        f"Verdict: *{result.verdict}* | crops: {', '.join(profile.get('crops') or []) or 'n/a'}\n"
        f"Revenue: {profile.get('annualRevenue') or 'n/a'} | "
        f"would pay: {profile.get('willingnessToPay') or 'n/a'} | "
        f"pain: {profile.get('headache') or 'n/a'}"
    )
