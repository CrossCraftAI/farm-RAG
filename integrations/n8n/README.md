# n8n workflow — Tally → farm-RAG → Sheets / Gmail / Slack

[`tally-fsma204-workflow.json`](./tally-fsma204-workflow.json) is an importable n8n
workflow that connects the FarmersFront Tally form to this service. Design rationale
and field mapping: [`../../docs/n8n-tally-integration.md`](../../docs/n8n-tally-integration.md).

```
Tally submission (Webhook)
   └─▶ HTTP: POST {FSMA_SERVICE_URL}/webhooks/tally   (maps crops→FTL, evaluates §1.1305)
         ├─▶ Set "Lead row → columns" ─▶ Google Sheets: append lead   (n8n OAuth)
         ├─▶ Gmail: send response                                     (n8n OAuth)
         └─▶ Slack: notify sales                                      (optional)
```

## Apply it to your workflow (XrbhM3fwsFgnGb9J)

**Option A — import in the UI (no secrets shared).**
1. Open the workflow → top-right menu (⋯) → **Import from File** → pick this JSON.
   (Or paste it: select-all on the canvas, then paste.)
2. Bind credentials on the **Google Sheets**, **Gmail**, and **Slack** nodes
   (your stored OAuth2 creds — n8n holds them; this repo never does).
3. Set the **Google Sheet ID** and tab name on the Sheets node, and the channel on
   Slack.
4. Set the service URL: add an n8n env var `FSMA_SERVICE_URL`, or edit the HTTP
   node's URL directly.
5. In **Tally → Integrations → Webhooks**, point the form at the Webhook node's
   Production URL.

**Option B — push via the n8n API (I can run this if you provide a key).**
```bash
curl -X PUT "https://binox.app.n8n.cloud/api/v1/workflows/XrbhM3fwsFgnGb9J" \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  -H "Content-Type: application/json" \
  --data @integrations/n8n/tally-fsma204-workflow.json
```
Generate the key in n8n: **Settings → n8n API → Create API key**. Put it in `.env`
(gitignored) as `N8N_API_KEY=…` and I can apply it for you. Note: `PUT` replaces the
workflow's nodes/connections, so back up the current version first if it has work you
want to keep.

## Prerequisite: a reachable service URL

The HTTP node needs to reach `/webhooks/tally`. The service isn't hosted yet
(tracked in [issue #5](https://github.com/CrossCraftAI/farm-RAG/issues/5)). Until
it is:
- **Dev:** run it locally and expose it (`uvicorn service.app:app --port 8000`, then
  a tunnel such as `cloudflared`/`ngrok`); set `FSMA_SERVICE_URL` to the tunnel URL.
- **Prod:** deploy the container (Render/Railway/Fly) and use that URL.

Because n8n fronts the call on a trusted path, leave `TALLY_SIGNING_SECRET` unset on
the service (n8n's webhook auth + network boundary is the trust boundary).
