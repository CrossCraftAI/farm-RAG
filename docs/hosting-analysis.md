# Hosting Analysis — farm-RAG Service

> Generated 2026-06-21. The question: where to host a FastAPI + Chroma + sentence-transformers RAG stack at minimal cost with minimal ops overhead.

---

## Memory Profile (Estimated)

| Component | RAM |
|---|---|
| Python + FastAPI baseline | ~100 MB |
| `BAAI/bge-base-en-v1.5` (embedding) | ~500 MB |
| Chroma vector index (4 MB on disk) | ~30 MB |
| PyTorch overhead | ~50–100 MB |
| **Total minimum** | **~700 MB** |
| **Recommended for headroom** | **1 GB** |

> 512 MB plans are likely to OOM during embedding inference. The LLM call itself is an external API — no GPU or extra RAM needed for that.

---

## Platform Comparison

### 1. Render — ★ Recommended for v1

| | |
|---|---|
| **Plan** | Web Service, $25/mo (1 GB RAM, 0.5 CPU) |
| **TLS** | Managed (LetsEncrypt), auto-renew |
| **Deploy** | Git push → auto-build Dockerfile → auto-deploy |
| **Health checks** | Built-in HTTP health check (maps to `/health` endpoint) |
| **Persistent disk** | $0.25/GB/mo (mount for Chroma index if not baked into image) |
| **Logs** | Built-in log stream + search |
| **Scaling** | Manual; 1 replica ok for v1 |
| **Cold start** | ~1-2 min (image + model load) |

**Pros:** Zero devops. Push to git, it deploys. TLS, health checks, log streaming all out of the box. FastAPI-native — Render auto-detects the `uvicorn` CMD and sets `PORT`.
**Cons:** $25/mo is moderate. No built-in rate limiting (add in-app or Cloudflare in front). No built-in cron for index refresh (trigger via API).

**Bottom line:** The path of least resistance. Start here, migrate if scaling demands it.

---

### 2. Fly.io — Best value for global reach

| | |
|---|---|
| **Plan** | `shared-cpu-1x` with 1 GB RAM, $~8.40/mo |
| **TLS** | Managed (LetsEncrypt), auto |
| **Deploy** | `flyctl deploy` (builds Dockerfile) or GitHub Actions |
| **Persistent volume** | $0.15/GB/mo (SSD-backed) |
| **Edge** | Deploy to multiple regions, traffic routed to nearest |
| **Cold start** | ~30-60s (VM) + model load |

**Pros:** Cheapest for 1 GB RAM. Edge deployment — deploy to US East + West for low-latency from any US farm. Flycast for private networking between n8n and the service.
**Cons:** Slightly more configuration than Render (`fly.toml`). Needs a persistent volume for Chroma (or bake into image). Limited free tier (3 × 256 MB VMs — too small).

**Bottom line:** Best cost-performance. If 50+ ms latency matters (e.g., interactive chatbot), deploy to multiple regions.

---

### 3. Railway

| | |
|---|---|
| **Plan** | Usage billing: ~$20–30/mo for 1 GB RAM + 1 vCPU |
| **TLS** | Managed |
| **Deploy** | Git push or Docker image |
| **Scale-to-zero** | Yes (sleeps when idle; wake on request takes ~30s) |
| **Persistent volume** | Yes |

**Pros:** Scale-to-zero saves money during off-hours. Good for low-traffic startup. Generous free tier ($5 credit).
**Cons:** Cold wake from sleep is ~30s + model load = poor UX for the first user after idle. Not ideal for a service that needs to be always-ready.

**Bottom line:** Good if traffic is very bursty (e.g., only during business hours). The cold-start-on-wake penalty is real.

---

### 4. Hetzner VPS — Cheapest self-managed

| | |
|---|---|
| **Plan** | CX22: 2 GB RAM, 1 vCPU, 40 GB SSD, **€3.99/mo (~$4.50)** |
| **TLS** | Self-managed (Caddy or nginx + LetsEncrypt) |
| **Deploy** | Docker Compose or systemd unit |
| **Monitoring** | Self-managed (Better Uptime, Upptime, or Grafana) |

**Pros:** Stupid cheap for 2 GB RAM. Full control. No vendor lock-in.
**Cons:** You manage everything — OS updates, Docker, TLS certs, firewall, failover. Budget ~4-8 hours initial setup + ~1 hr/month maintenance.

**Bottom line:** Best budget option if you're comfortable with Linux admin. At €4/mo for 2 GB, you could run 3 replicas for €12/mo.

---

### 5. Google Cloud Run — Serverless, with caveats

| | |
|---|---|
| **Plan** | Pay-per-request: $0.40/million + CPU/memory allocation |
| | 1 GB RAM, 1 vCPU: ~$0.000024/req + ~$0.05/idle-hour |
| **TLS** | Managed |
| **Limits** | 60-min request timeout; 3600s idle timeout; max 32 GB RAM |

**Problem:** Cloud Run is stateless by design. Chroma needs a filesystem. You'd need to:
- Bake the Chroma index into the container image (adding ~4 MB, fine), OR
- Mount Cloud Storage FUSE or Filestore for persistent index reads.

Cold starts are also painful — the embedding model must load from scratch on each cold start (unless you bake it into the image). A container image with PyTorch + BGE + Chroma index would be ~3-5 GB.

**Bottom line:** Great for pure API workloads, awkward for stateful ML services. Not recommended for v1 — too much engineering.

---

### 6. AWS App Runner / ECS Fargate — If already in AWS

| | |
|---|---|
| **ECS Fargate** | ~$29/mo (1 GB, 0.5 vCPU) + ~$17/mo (ALB) = ~$46/mo |
| **App Runner** | ~$18/mo (1 GB, 1 vCPU) — simpler, fewer knobs |
| **ECR** | Free tier: 500 MB-month storage |

**Bottom line:** Overkill for a single service unless you're already in AWS and have credits.

---

## Recommendation

| Priority | Platform | Monthly Cost | Why |
|---|---|---|---|
| **1st choice** | **Render** | **$25** | Zero ops, Docker-native, TLS/hc/logs built in. Push → deploy. |
| 2nd choice | **Fly.io** | **~$8** | Cheaper, edge-deployable, slightly more config work. |
| 3rd choice | **Hetzner VPS** | **~$5** | Cheapest by far, 2 GB RAM. You manage the server. |

### For this project specifically:

Start with **Render** at $25/mo. The service has no users yet — minimize ops overhead and focus on the product. If cost becomes a concern, move to Fly.io ($8/mo) or Hetzner ($5/mo) with ~2 hours of migration work.

### Pre-built index strategy (regardless of platform):

1. **Run `fda-rag ingest` locally or in CI** — produces `data/chroma/` (4 MB) + `data/processed/` (424 KB).
2. **`COPY data/ /app/data/` in Dockerfile** — bake the index into the image.
3. **Remove `RUN fda-rag ingest`** from Dockerfile — no network dependency at build time.
4. **Update in CI** — on cron (weekly), re-ingest, rebuild image, push, deploy.

This way the image is self-contained (~3-5 GB with PyTorch + BGE), always deployable, and never fails because FDA.gov is down.

### Domain + TLS

All platforms provide managed TLS. Set up:
- `fsma-service.farmersfront.com` → points to the Render/Fly.io service
- CNAME record in the farmersfront.com DNS

### What n8n needs

n8n (hosted on n8n.cloud or self-hosted) needs to reach the service at its public URL. Set `FSMA_SERVICE_URL` in the n8n workflow's env vars. The service runs plain HTTP on port 8000 inside the container; the platform terminates TLS at the edge.

---

## Quick Start: Render Checklist

1. [ ] Create Render account → New Web Service → connect GitHub repo
2. [ ] Build settings: Dockerfile (auto-detected)
3. [ ] Set env vars on Render dashboard:
   - `OPENAI_API_KEY=sk-...`
   - `OPENAI_BASE_URL=https://api.deepseek.com`
   - `CHAT_MODEL=gpt-4o-mini`
   - `ALLOWED_ORIGINS=https://farmersfront.com`
   - `TALLY_SIGNING_SECRET=` (empty for n8n-fronted)
   - `DATA_DIR=/app/data`
4. [ ] Health check: GET `/health` (Render auto-detects from Dockerfile HEALTHCHECK)
5. [ ] Set custom domain: `fsma-service.farmersfront.com`
6. [ ] Deploy → smoke test: `curl https://fsma-service.farmersfront.com/health`
7. [ ] Update n8n `FSMA_SERVICE_URL` to the live URL
