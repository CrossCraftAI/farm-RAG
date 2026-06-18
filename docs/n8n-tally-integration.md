# Tally → n8n → engine → Google Sheets / email / Slack

How the FarmersFront lead-gen Tally form drives the deterministic exemption engine
and produces a profile-based response. **n8n is the orchestrator** (it holds the
Google/Gmail OAuth credentials); **our service holds no Google or email secrets** —
it only maps the submission, runs the engine, and returns ready-to-deliver content.

## Why this shape

- **n8n (self-hosted, OAuth)** owns delivery: Google Sheets append, Gmail send, Slack
  post — all via n8n's credential store, so PII and OAuth tokens stay in your infra.
- **The service** owns the domain logic (crop → FTL lookup, revenue-band handling,
  the §1.1305 verdict, and the response copy), which is unit-tested and the single
  source of truth. n8n stays a thin, no-code shuttle.

```
Tally form  ──submit──▶  n8n  ──HTTP POST /webhooks/tally──▶  farm-RAG service
(FarmersFront)            │                                     (maps + evaluates)
                          │  ◀── { verdict, customerEmail, leadRow, slackText } ──┘
                          ├──▶ Google Sheets: append leadRow      (n8n OAuth)
                          ├──▶ Gmail: send customerEmail to lead  (n8n OAuth)
                          └──▶ Slack: post slackText to #leads
```

## Service endpoint

`POST /webhooks/tally` accepts the Tally webhook body (the full `{ "data": … }`
envelope or just the `data` object) and returns:

```json
{
  "ok": true,
  "verdict": "not_exempt",
  "mappedAnswers": { "entityType": "produce_farm", "handlesFtlFood": "yes", "...": "..." },
  "result": { "verdict": "...", "matchedRules": [ ... ], "nextSteps": [ ... ], "disclaimer": "..." },
  "customerEmail": { "subject": "…", "body": "…" },
  "leadRow": { "email": "…", "verdict": "not_exempt", "willingnessToPay": "$60 – $99/month", "...": "..." },
  "slackText": "*New FSMA 204 lead* — …"
}
```

`leadRow` is a flat, one-key-per-column object designed to drop straight into a
Google Sheets "Append Row" node.

## n8n workflow

A ready-to-import workflow lives at
[`../integrations/n8n/tally-fsma204-workflow.json`](../integrations/n8n/tally-fsma204-workflow.json)
(see [`../integrations/n8n/README.md`](../integrations/n8n/README.md) for how to import
it into an existing workflow or push it via the n8n API). The nodes:

1. **Trigger** — either the **Tally Trigger** node, or a **Webhook** node whose URL
   you paste into Tally → Integrations → Webhooks. (Tally's webhook also supports a
   signing secret; see below.)
2. **HTTP Request** — `POST {SERVICE_URL}/webhooks/tally`, body = the trigger JSON.
   Set `Response Format: JSON`. This returns the object above.
3. **Google Sheets → Append Row** (OAuth2 credential in n8n) — map columns from
   `{{$json.leadRow}}`.
4. **Gmail → Send** (OAuth2 credential in n8n) — To `{{$json.leadRow.email}}`,
   Subject `{{$json.customerEmail.subject}}`, Body `{{$json.customerEmail.body}}`.
5. **Slack → Post Message** (optional) — `{{$json.slackText}}` to your leads channel.

### Conditional touches (optional)

- Add an **IF** node on `{{$json.verdict}}`: e.g. only email a tailored CTA when
  `not_exempt` (highest intent), or a "you're likely exempt — here's why" note when
  `exempt`.
- Score the lead from `leadRow.willingnessToPay` before routing to sales.

## Signature verification

- If **Tally posts directly** to a public endpoint, set `TALLY_SIGNING_SECRET` on the
  service; it verifies Tally's `Tally-Signature` (HMAC-SHA256, base64) and rejects
  forgeries with `401`.
- If **n8n fronts the call** (Tally → n8n → service on a private network), leave
  `TALLY_SIGNING_SECRET` unset and rely on n8n's webhook auth + network boundary.

## Field mapping notes (this form)

The mapper lives in [`../service/tally_mapping.py`](../service/tally_mapping.py):

- **Main Crop Type** → FTL membership via [`../shared/ftl-categories.json`](../shared/ftl-categories.json)
  (leafy greens, herbs, tomatoes, … are on the FTL) → `handlesFtlFood`.
- **Annual Farm Revenue** (a band) → the small-farm $25k test. We use the band's
  **upper bound**, so we never falsely declare a farm exempt; only a band wholly at or
  below $25k can support the exemption. Precise sub-$25k cases should be confirmed
  with the in-page widget.
- **Distribution Channel** → `salesChannels`; "direct to consumers" only → the
  §1.1305(b) exemption.
- **Which steps you handle** (cooling, initial packing) are CTEs — surfaced in the
  customer message's next steps, not the verdict.
- Remaining fields (name, email, revenue, pain, willingness-to-pay) become the
  **profile** used for the message and the Sheets lead row.

## Also worth connecting

Tally lets you attach **multiple** integrations to one form. A native **Google
Sheets** connection gives you a raw, unprocessed response log in parallel with the
n8n-enriched one — handy as a system-of-record backup.
