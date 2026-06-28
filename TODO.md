# TODO — Production Readiness Checklist

> Generated 2026-06-21 from `docs/farmersfront-integration-prd` branch (git: clean).
> Goal: deploy the service as a live endpoint consumable by a webhook (n8n/Tally) or chatbot frontend.

> **⚠️ Repo split (2026-06-29).** Tier A — the deterministic exemption checker, the
> TypeScript engine + React widget (`web/`), the Python `/exempt` endpoint, and the
> Tally `/webhooks/tally` lead-gen flow — has moved to the separate **farm-Survey**
> repo (canonical spec/fixtures now in **fsma204-shared**, consumed there as a
> submodule). This checklist predates the split: items mentioning `web/`,
> `/exempt`, `/webhooks/tally`, `TALLY_SIGNING_SECRET`, the TS/vitest CI jobs, the
> npm package, or the exemption engine now belong to **farm-Survey**. The items that
> remain in scope for *this* repo are the RAG service ones (`/ask`, the embedding
> model / image-size work, the Chroma index, ingestion, and RAG evaluation).

---

## 🔴 CRITICAL — Blockers

- [ ] **Rotate & revoke committed API key** — `.env:1-2` contained `OPENAI_API_KEY=sk-REDACTED-rotate-immediately` and `OPENAI_BASE_URL=https://api.deepseek.com`. The key has been rotated on the provider side (2026-06-25). Steps:
  1. Rotate the credential on the DeepSeek provider side immediately.
  2. Purge from git history: `git filter-branch --force --index-filter "git rm --cached --ignore-unmatch .env" --prune-empty -- --all`
  3. Run `git push --force --all` after coordinating with all fork owners.
  4. Verify with `git log -- .env` that the file is gone from all commits.
- [ ] **Build-time ingestion is fragile** — `Dockerfile` runs `fda-rag ingest` during `docker build`, which fetches FDA.gov sources over the network. If FDA.gov is unreachable, the build fails. Options (pick one):
  - **A (preferred):** Prebuild the Chroma index, bake it into the image as `/app/data/chroma/` and `/app/data/processed/`, and remove the `RUN fda-rag ingest` step from the Dockerfile.
  - **B:** Move ingestion to an init container or entrypoint script that runs once on first deploy and persists the index to a mounted volume.
  - **C:** Keep build-time ingestion but add retry logic + a fallback to a prebuilt tarball.

---

## 🧹 Mock Data Removal — Must Clean Before Prod

Every item below is development/mock/test data that should not exist in a production deployment or production image.

### Secrets & credentials (git history + filesystem)

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M1 | `.env` | 1-2 | `OPENAI_API_KEY=sk-f78322…` + `OPENAI_BASE_URL=https://api.deepseek.com` | Rotate key, purge from git history (see 🔴 above), ensure `.env` is in `.gitignore` |
| M2 | `tests/test_tally_webhook.py` | 127, 131 | `TALLY_SIGNING_SECRET = "shh"` — hardcoded test HMAC key, `hmac.new(b"shh", ...)` | ✅ OK in tests (test-only), but ensure tests never ship in the prod image |
| M3 | `data/n8n-backup-XrbhM3fwsFgnGb9J.json` | 4, 44, 49 | Real n8n workflow ID `XrbhM3fwsFgnGb9J`, project ID `FLm3mfC44ZvG3dDF`, project owner name `"King Tai <king@binox.com.hk>"`, real timestamps | **Delete this file** before building prod image. It's a one-off export of a personal n8n workflow, already stale (single Tally Trigger node only). The authoritative workflow is `integrations/n8n/tally-fsma204-workflow.json`. |

### Mock PII & test data in code

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M4 | `tests/test_tally_webhook.py` | 35-69 | `OSCAR_DATA` dict: `"Oscar"`, `"Kwan"`, `"oscar@binox.com.hk"`, `"96998921"`, `"California"`, `"Paperwork burden"`, `"$60 – $99/month"`, real crop names | ✅ OK in test file only. Verify the prod Docker image excludes `tests/` (`.dockerignore` already does — confirm). |
| M5 | `tests/test_tally_webhook.py` | 103 | `"submissionId": "X"` — placeholder submission ID | ✅ OK in test file, same as M4. |
| M6 | `tests/test_tally_webhook.py` | 141 | `assert profile["email"] == "oscar@binox.com.hk"` | ✅ OK in test file. |

### Placeholder URLs & hardcoded hostnames

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M7 | `integrations/n8n/tally-fsma204-workflow.json` | 21 | `'https://YOUR-SERVICE-HOST'` — fallback URL if `FSMA_SERVICE_URL` env var is unset | Change to a value that loudly fails rather than silently routing to a fake host. Replace with `https://SET_FSMA_SERVICE_URL_OR_DEPLOY_WILL_FAIL` or remove the fallback entirely. |
| M8 | `integrations/n8n/tally-fsma204-workflow.json` | 50 | `"YOUR_GOOGLE_SHEET_ID"` — placeholder Google Sheet document ID | Document in n8n README that the importer must set this. Add validation that fails the workflow if unchanged. |
| M9 | `integrations/n8n/tally-fsma204-workflow.json` | 55 | `"Leads"` — hardcoded sheet tab name | Review: is this the canonical prod sheet name? If not, make it an n8n env var. |
| M10 | `integrations/n8n/tally-fsma204-workflow.json` | 92 | `"fsma-leads"` — hardcoded Slack channel name | Review: is this the canonical prod Slack channel? If not, make it an n8n env var or document that the importer must change it. |
| M11 | `integrations/n8n/README.md` | 31 | `https://binox.app.n8n.cloud/api/v1/workflows/XrbhM3fwsFgnGb9J` — real production n8n instance URL + real workflow ID | Replace with placeholder `https://YOUR-N8N-INSTANCE/api/v1/workflows/YOUR-WORKFLOW-ID`. The real URL + ID leak infrastructure details. |

### Test fixture URLs (example.test domain)

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M12 | `tests/test_chunking.py` | 9, 44 | `url="https://example.test/qa"`, `url="https://example.test/guide"` | ✅ OK — `example.test` is an IANA reserved TLD, safe for tests. |
| M13 | `tests/test_retrieval.py` | 14, 24 | `source_url="https://example.test/qa"` | ✅ OK — same rationale. |
| M14 | `tests/test_generation.py` | 12, 33 | `source_url="https://example.test/guide"` | ✅ OK — same rationale. |

### Development defaults that become insecure in prod

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M15 | `service/app.py` | 34 | `TALLY_SIGNING_SECRET = os.getenv("TALLY_SIGNING_SECRET", "")` — empty string means HMAC verification is silently skipped | Change default to `None` and require explicit opt-out (`TALLY_SIGNING_SECRET=""` → skip; unset → refuse webhook requests). The current behavior silently accepts unsigned payloads if the env var is forgotten. |
| M16 | `service/app.py` | 35, 45 | `ALLOWED_ORIGINS=*` default + `_ALLOWED_ORIGINS or ["*"]` fallback | Change default to empty (deny all) and require explicit `ALLOWED_ORIGINS` in prod. The `or ["*"]` fallback is a footgun — remove it. |
| M17 | `.env.example` | 10 | `ALLOWED_ORIGINS=*` | Change to `ALLOWED_ORIGINS=` (empty) with a comment: `# Comma-separated origins, e.g. https://farmersfront.com. Required in production.` |

### Demo app & dist artifacts

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M18 | `web/demo/` | entire directory | Interactive Vite demo app (`Demo.tsx`, `main.tsx`, `index.html`) that loads `shared/exemption-scenarios.json` as clickable test buttons | ✅ Kept for development. Verify `.dockerignore` excludes `web/` entirely (the Docker image only ships Python). Verify that the TS package build (`web/dist/`) is also excluded. |
| M19 | `web/dist-demo/` | entire directory | Vite demo build output (gitignored) | ✅ Already gitignored. Confirm no stale `dist-demo/` exists on any deploy branch. |

### Hardcoded model/provider defaults

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M20 | `service/app.py` | 33 | `CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")` — hardcoded default model name | ✅ Acceptable as a fallback (model name alone is not a secret). Document that prod should set `CHAT_MODEL` explicitly. |
| M21 | `src/fda_traceability_rag/generation.py` | 72 | `def __init__(self, model: str = "gpt-4o-mini")` | ✅ Same — library default, override via env. |
| M22 | `src/fda_traceability_rag/cli.py` | 80 | `model: str = typer.Option("gpt-4o-mini", ...)` | ✅ Same — CLI default. |
| M23 | `.env.example` | 8 | `CHAT_MODEL=gpt-4o-mini` | ✅ Same — example only. |

### Hardcoded User-Agent & contact URLs

| # | File | Line(s) | What | Action |
|---|------|---------|------|--------|
| M24 | `src/fda_traceability_rag/sources.py` | 98 | `"User-Agent": "fda-traceability-rag/0.1 (+https://www.fda.gov/)"` — the `+https://www.fda.gov/` in a User-Agent comment field implies the bot is operated by FDA | Replace with your own contact URL or repo URL, e.g. `+https://github.com/CrossCraftAI/farm-RAG`. The `+url` convention in User-Agents is for the bot operator's contact page. |

---

## 🚀 Deployment — Service as an Endpoint

The goal: a live, internet-accessible FastAPI service at `https://fsma-service.farmersfront.com` (or equivalent) that:

1. Accepts POST from the n8n webhook (`/webhooks/tally`)
2. Optionally serves a chatbot widget or API (`/ask`, `/exempt`)
3. Is observable, secured, and maintainable

### Platform & hosting

- [ ] **Choose a hosting platform** — The PRD mentions Render, Railway, and Fly.io. Evaluate:
  - Render: simplest, native Docker support, auto-deploy from git, managed TLS, ~$7-25/mo for a web service.
  - Railway: similar, slightly more configurable, usage-based pricing.
  - Fly.io: edge deployment, good for low-latency global access, slightly more complex.
  - **Recommendation:** Render for simplicity; migrate later if scaling demands it.
- [ ] **Provision a domain + TLS** — `fsma-service.farmersfront.com` (or similar). All platforms above provide managed TLS certificates (LetsEncrypt). Ensure the platform's TLS terminates before the container (the service itself speaks plain HTTP on :8000).
- [ ] **Set environment variables on the platform** (not in a committed file):
  - `OPENAI_API_KEY` (or DeepSeek equivalent)
  - `OPENAI_BASE_URL` (if not OpenAI)
  - `CHAT_MODEL`
  - `ALLOWED_ORIGINS` (locked to the chatbot/widget origin + n8n IP if needed)
  - `TALLY_SIGNING_SECRET` (set only if Tally posts directly; leave empty if n8n fronts it)
  - `DATA_DIR` (likely `/app/data` in container)
- [ ] **Decide on container registry** — Push the Docker image to GHCR (GitHub Container Registry), Docker Hub, or the platform's native registry. GHCR is free for public repos and integrates with GitHub Actions.

### Webhook endpoint hardening

- [ ] **Rate limit `/webhooks/tally`** — Per IP or per signing key. n8n sends at most 1 request per form submission, but a malicious actor could replay or flood. Add a simple in-memory or Redis-backed rate limiter (e.g., 10 req/min per IP).
- [ ] **Add request ID logging** — Every incoming request gets a `X-Request-Id` (generate if not present). Log it with every line so n8n retries and Tally submissions can be traced end-to-end.
- [ ] **Webhook idempotency** — Consider adding submission ID deduplication (`submissionId` from Tally payload) so n8n retries don't create duplicate lead rows. A simple in-memory set of recent IDs is enough for v1.
- [ ] **Hardening `TALLY_SIGNING_SECRET` behavior** — See M15 above: the current code silently skips HMAC verification when the env var is empty. Production must either:
  - Set the secret and enforce verification (if Tally posts directly), OR
  - Explicitly configure `TALLY_SIGNING_SECRET=""` with a loud log warning that verification is skipped (if n8n fronts the call on a trusted network).
  - Never silently skip because someone forgot to set the var.

### Chatbot / consumer-app connectivity

- [ ] **Auth on `/ask`** — The RAG endpoint is wide open. For a chatbot frontend, add one of:
  - **API key** — `X-API-Key` header, validated against a configured secret. Simple, sufficient for a single consumer app.
  - **JWT / session token** — if the chatbot has its own auth and passes a token.
  - **IP allowlist** — if the chatbot backend has a static outbound IP.
  - **Recommendation:** API key for v1 (fastest to implement, already mentioned in PRD P6).
- [ ] **Auth on `/exempt`** — Same rationale as `/ask`. The exemption endpoint is stateless and cheap, but should not be an open oracle.
- [ ] **CORS for chatbot origin** — If a browser-based chatbot calls `/ask` or `/exempt` directly, set `ALLOWED_ORIGINS` to the chatbot's domain (not `*`). If the chatbot has a server-side proxy, CORS is not needed — lock origins to an empty list.

---

## 🔶 HIGH — Memory & Image Size Compression

> **Why this matters:** The current Docker image (PyTorch + BGE-base + Chroma) is ~3–5 GB and the service needs ~700 MB RAM minimum (mostly the embedding model). At Render's $25/mo for 1 GB RAM, this is the single biggest cost driver. Cutting RAM to 256 MB opens the $7/mo tier and cutting the image to <500 MB enables fast cold starts on any platform.

### Current baseline

| Resource | Current | Notes |
|----------|---------|-------|
| Embedding model | `BAAI/bge-base-en-v1.5` — 109M params, 440 MB on disk, ~500 MB RAM | 768-dim output |
| ML framework | PyTorch 2.x — ~2 GB in image, ~100 MB RAM overhead | |
| Chroma index | 4 MB on disk, ~30 MB RAM | 768-dim float32 vectors |
| Total image | ~3–5 GB | PyTorch dominates |
| Total RAM | ~700–800 MB | Embedding model dominates |

### Strategy A: Shrink the embedding model (biggest win, lowest effort)

| # | Approach | RAM saved | Image saved | Accuracy hit | Effort |
|---|----------|-----------|-------------|--------------|--------|
| A1 | **Switch to `all-MiniLM-L6-v2`** (22M params, 80 MB). MTEB retrieval score 56.3 vs BGE-base 63.4 — a ~11% relative drop, but for this narrow FDA domain the loss is likely smaller. | **420 MB** | ~350 MB | 3–8% | **1 hour** |
| A2 | **Switch to `BAAI/bge-small-en-v1.5`** (33M params, 130 MB). Same architecture as current, 1/3 the size. MTEB retrieval score 61.2 vs 63.4 — only ~3.5% relative drop. | **370 MB** | ~300 MB | 1–3% | **1 hour** |
| A3 | **Switch to `sentence-transformers/all-mpnet-base-v2` with INT8** — 110M params but ONNX-quantized to ~250 MB. | **250 MB** | ~200 MB | <1% | **4 hours** |
| A4 | **Use OpenAI/DeepSeek embeddings API** (`text-embedding-3-small`). Zero local RAM for embeddings. At $0.02/1M tokens, 1000 queries/day of 100 tokens each = $0.002/day = $0.73/year. | **500 MB** | ~2.5 GB | API-dependent | **2 hours** |

> **Recommendation:** Try A2 first (bge-small, 1 hour). If accuracy is acceptable on the eval set, it's a free 370 MB RAM savings. If not, A4 (API embeddings) makes the service trivial to host anywhere.

### Strategy B: Ditch PyTorch, use ONNX Runtime (image shrinks, RAM stays similar)

| # | Approach | RAM saved | Image saved | Accuracy hit | Effort |
|---|----------|-----------|-------------|--------------|--------|
| B1 | **Export BGE model to ONNX + INT8 quantization.** Use `optimum.onnxruntime` to quantize. ONNX Runtime is ~200 MB vs PyTorch 2 GB. Combined with INT8: model ~220 MB RAM. | **280 MB** | **~1.8 GB** | <1% | **4–8 hours** |
| B2 | **CTranslate2 conversion.** CTranslate2 has native INT8, optimized CPU kernels, and mmap loading. BGE-base → ~200 MB RAM, ~250 MB on disk. | **300 MB** | ~300 MB | <1% | **6–12 hours** |
| B3 | **Candle (Rust).** HuggingFace's pure-Rust inference framework. No PyTorch dependency at all. Docker image could be <200 MB for the framework. Model weights stay similar but runtime overhead is near zero. | **~100 MB** (framework overhead gone) | **~1.5 GB** | <1% | **Days** (nascent ecosystem) |

> **Recommendation:** B1 (ONNX + INT8) is the pragmatic sweet spot. PyTorch is 90% of the image bloat. ONNX Runtime slashes that and INT8 halves the model RAM for <1% retrieval loss.

### Strategy C: Replace dense retrieval entirely (radical, zero ML RAM)

| # | Approach | RAM saved | Image saved | Accuracy hit | Effort |
|---|----------|-----------|-------------|--------------|--------|
| C1 | **BM25-only retrieval.** The project already has `rank-bm25` wired up. Sparse retrieval on FDA text is surprisingly effective — regulatory language has unique keywords that BM25 captures well. Zero embedding model RAM. | **500 MB** | ~2 GB | 5–15% on nuanced semantic queries | **2 hours** |
| C2 | **BM25 + tiny cross-encoder reranker.** BM25 retrieves 50 candidates → `cross-encoder/ms-marco-MiniLM-L-2-v2` (17 MB) reranks to top-k. No embedding model, no vector index. Total ML RAM: ~30 MB. | **470 MB** | ~2 GB | 1–5% | **4–8 hours** |
| C3 | **BM25 + API embeddings for semantic expansion.** BM25 for first-pass, then optionally call an embeddings API to re-rank when the BM25 scores are low-confidence. Hybrid sparse/dense without the dense model local. | **470 MB** | ~2 GB | <2% | **6 hours** |

> **Recommendation:** C1 is already half-implemented (BM25 is in the retrieval pipeline). The question is whether semantic queries like "what counts as a kill step?" (which needs to match "microbiological reduction" language) degrade with pure BM25. Run the eval suite with BM25-only and compare to hybrid — if the drop is <10%, it's the single best optimization.

### Strategy D: Quantize the Chroma vector store (modest win)

| # | Approach | RAM saved | Image saved | Accuracy hit | Effort |
|---|----------|-----------|-------------|--------------|--------|
| D1 | **FP16 embeddings.** Store embeddings as float16 instead of float32. Chroma supports this natively via collection metadata. 768-dim × N chunks → half the memory for the same corpus. 4 MB → 2 MB on disk, proportional RAM reduction. | Minimal (index is small) | None | <0.5% | **30 min** |
| D2 | **Dimensionality reduction via PCA.** Fit PCA on the full FDA chunk corpus to reduce 768-dim → 256-dim. Build a new Chroma collection with reduced vectors. Query embeddings are projected through the same PCA. | ~60% index RAM | ~60% index disk | 1–3% | **3 hours** |
| D3 | **Binary embeddings (LSH).** Convert each 768-dim float32 vector to a 768-bit binary hash. Use Hamming distance in a FAISS index. Chroma doesn't natively support this — need to switch to FAISS or implement a custom binary index. | ~90% index RAM | ~90% index disk | 3–8% | **12 hours** |

> **Recommendation:** D1 (FP16) is trivial and should be done regardless. D2 (PCA) is worth it if the index grows beyond ~50 MB. D3 is probably overkill for a 4 MB index.

### Strategy E: Docker image slimming (orthogonal to all above)

| # | Approach | Image saved | Effort |
|---|----------|-------------|--------|
| E1 | **Multi-stage build.** Stage 1: install PyTorch + build deps + run ingest. Stage 2: copy only the app, model, index, and runtime deps. | ~500 MB–1 GB | **2 hours** |
| E2 | **PyTorch CPU-only.** The image currently likely pulls CUDA-capable PyTorch (~2 GB). Pin `--index-url https://download.pytorch.org/whl/cpu` to get the CPU-only wheel (~150 MB). | **~1.5 GB** | **1 hour** |
| E3 | **Debloat sentence-transformers.** `sentence-transformers` pulls `transformers`, `tokenizers`, `torch`, `scikit-learn`, `scipy`, `numpy`, `huggingface-hub`, etc. Only `transformers` + `torch` + core are actually used at runtime. Pin the minimum set and avoid the all-in-one meta-package. | ~200 MB | **2 hours** |
| E4 | **Pre-bake the Chroma index.** `COPY data/ /app/data/` instead of `RUN fda-rag ingest`. Avoids build-time network dependency AND means the image is self-contained. Already recommended for reliability; also makes the image build faster and deterministic. | None (reliability win) | **30 min** |
| E5 | **`.dockerignore` audit.** Confirm `tests/`, `web/`, `docs/`, `.git/`, `__pycache__/`, `.pytest_cache/`, `.env*` are all excluded. | ~50–200 MB | **15 min** |

> **Recommendation:** E2 (CPU PyTorch) is the single biggest image win and takes one line change. E4 is already recommended for reliability.

### Strategy F: Runtime memory tricks (cheap, no model changes)

| # | Approach | RAM saved | Effort |
|---|----------|-----------|--------|
| F1 | **Mmap model weights.** Load the SentenceTransformer model with `torch.load(..., mmap=True)` or set the `SENTENCE_TRANSFORMERS_HOME` cache to an mmap-friendly path. The OS lazily pages in only the active transformer layers during inference. RSS can drop 30–50% under light load. | ~150–250 MB | **1 hour** |
| F2 | **Lazy model loading on first `/ask`.** Don't load the embedding model at startup — only when the first query arrives. The `/health`, `/status`, `/exempt`, and `/webhooks/tally` endpoints stay lightweight and fast. The first `/ask` call takes a 5–10s penalty. | 500 MB at idle, 0 MB for non-/ask endpoints | **30 min** (already partially done with `@lru_cache` on retriever) |
| F3 | **Unload model after idle period.** After N minutes without a query, unload the model from memory. Next query re-loads (5–10s penalty). Trade latency for memory when traffic is sparse. | 500 MB during idle | **3 hours** |
| F4 | **Single-worker uvicorn.** Default `uvicorn` with multiple workers multiplies RAM usage. `--workers 1` keeps one copy of the model. If concurrent requests are rare, this saves 100% of the N× model RAM cost. | 500 MB per extra worker | **5 min** |
| F5 | **GC tuning.** PyTorch's CUDA allocator (even on CPU) is aggressive about caching. Set `PYTORCH_NO_CUDA_MEMORY_CACHING=1` and `OMP_NUM_THREADS=1` to reduce per-process overhead. | ~50–100 MB | **15 min** |

> **Recommendation:** F2 (lazy load) is already half-done via `@lru_cache` on the retriever — just verify it defers model loading. F4 (single worker) should be the default. F1 (mmap) is a one-line config change and could be significant.

---

### Recommended compression roadmap (in order)

| Step | What | RAM after | Image after | Time |
|------|------|-----------|-------------|------|
| **Now** | E2: Pin CPU-only PyTorch | 700 MB | ~1.5 GB | 1 hr |
| **Now** | E4: Pre-bake Chroma index in Dockerfile | 700 MB | ~1.5 GB | 30 min |
| **Now** | F2: Verify lazy model loading works | 700 MB (100 MB at idle) | same | 30 min |
| **Now** | F4: Single uvicorn worker | 700 MB | same | 5 min |
| **Week 1** | A2: Evaluate `bge-small-en-v1.5` — run eval suite, compare scores | **~330 MB** | ~1.2 GB | 1 hr |
| **Week 1** | B1: If bge-small acceptable, also export to ONNX + INT8 | **~180 MB** | **~400 MB** | 4–8 hrs |
| **Week 2** | C1: Run eval suite with BM25-only, compare to hybrid | **0 MB** (no embedding) | **~200 MB** | 2 hrs |
| **Week 2** | C2: If BM25-only isn't good enough, add tiny cross-encoder | **~30 MB** | ~250 MB | 4–8 hrs |
| **Stretch** | D1: FP16 embeddings in Chroma | same | same | 30 min |
| **Stretch** | B3: Candle/Rust inference (if ONNX doesn't pan out) | **~50 MB** | **~150 MB** | Days |

### Target end state

```
┌─────────────────────────────────────────────────────────┐
│  GOLDEN PATH (effort: ~1 week)                          │
│                                                         │
│  Embedding: bge-small-en-v1.5 ONNX INT8  (~130 MB RAM) │
│  Framework: ONNX Runtime CPU          (~50 MB RAM)      │
│  Retrieval: Hybrid (dense + BM25)     (~30 MB RAM)      │
│  Chroma index: baked, 4 MB on disk   (~15 MB RAM)      │
│  FastAPI + app                        (~100 MB RAM)     │
│  ─────────────────────────────────────                  │
│  Total RAM: ~325 MB                                     │
│  Docker image: ~400 MB                                  │
│  ─────────────────────────────────────                  │
│  Hosting: Render $7/mo tier or Fly.io $5.88/mo          │
│  (vs. $25/mo current baseline)                          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  AGGRESSIVE PATH (effort: ~1 day)                       │
│                                                         │
│  Embedding: OpenAI text-embedding-3-small  (0 MB RAM)   │
│  Retrieval: BM25 + tiny cross-encoder   (~30 MB RAM)    │
│  Index: Inverted index + BM25            (~10 MB RAM)    │
│  FastAPI                                (~100 MB RAM)   │
│  ─────────────────────────────────────                  │
│  Total RAM: ~140 MB                                     │
│  Docker image: ~150 MB (no PyTorch, no ONNX)            │
│  ─────────────────────────────────────                  │
│  Hosting: Render FREE tier or Fly.io free                │
│  API cost: ~$0.002/day for embeddings                    │
│  Latency: +50-200ms for embedding API call               │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  RADICAL PATH (effort: ~2 days)                         │
│                                                         │
│  Retrieval: BM25-only (already built)   (~5 MB RAM)     │
│  Embedding: None                       (0 MB RAM)       │
│  Index: Inverted index                  (~5 MB RAM)      │
│  FastAPI                                (~100 MB RAM)   │
│  ─────────────────────────────────────                  │
│  Total RAM: ~110 MB                                     │
│  Docker image: ~120 MB                                  │
│  ─────────────────────────────────────                  │
│  Hosting: Anywhere. A Raspberry Pi. Really.              │
│  Accuracy: 5-15% below hybrid on semantic queries.       │
│  Trade: Is the 5-15% worth $25/mo?                      │
└─────────────────────────────────────────────────────────┘
```

### How to evaluate which path to take

1. **Run the existing eval suite (`fda-rag eval`) with the current hybrid model** — record hit@k, MRR as baseline.
2. **Swap to `bge-small-en-v1.5`** — re-run eval. If scores are within 5% → golden path is viable.
3. **Test BM25-only** — the code already supports this. Run eval. If scores are within 10% → radical path might work.
4. **Test BM25 + tiny cross-encoder** — if BM25-only is close but not quite there, this should close the gap.
5. **If nothing works** → keep BGE-base but quantize to INT8 via ONNX. Still saves ~$10/mo in hosting.

---

## 🔶 HIGH — Security & Abuse Protection

- [ ] **Rate limiting (all endpoints)** — No rate limiting exists. Add per-IP or per-key throttling:
  - `/ask`: expensive (LLM call + vector search), 10 req/min per key.
  - `/exempt`: cheap (pure computation), 60 req/min per key.
  - `/webhooks/tally`: 20 req/min per IP.
  - `/health`, `/status`: unlimited.
  - Implementation: FastAPI middleware using a simple token bucket, or defer to a reverse proxy (nginx `limit_req`, Cloudflare rate limiting).
- [ ] **Input sanitization on `/ask`** — Already has `_MAX_QUESTION_LEN = 1000`. Add:
  - Reject non-UTF-8 or control-character-heavy payloads.
  - Consider a lightweight prompt-injection classifier or keyword blocklist (the `OUT_OF_SCOPE_TERMS` in `generation.py` already handles topic guardrails, but not injection attempts like "ignore previous instructions").
- [ ] **TLS everywhere** — The container serves plain HTTP. The deployment platform MUST terminate TLS. Document this explicitly in `service/README.md` and the deployment runbook. If self-hosting, put nginx/Caddy in front with LetsEncrypt.
- [ ] **Secrets scanning in CI** — Add `trufflehog` or `gitleaks` to the CI pipeline to catch accidental secret commits before they land on `main`.

---

## 🟡 MEDIUM — DevOps & CI/CD

- [ ] **CI pipeline** — No `.github/workflows/` exists. Add a workflow that on every push/PR:
  - Runs `pytest` (all 5 Python test files)
  - Runs `vitest` (TypeScript exemption engine tests)
  - Lints Python (`ruff check src/ tests/ service/`) and TypeScript (`tsc --noEmit -p web/tsconfig.json`)
  - Runs a secrets scan (see above)
  - Fails the build on any failure
- [ ] **CD pipeline** — On merge to `main`:
  - Build Docker image
  - Push to GHCR (or chosen registry)
  - Deploy to the hosting platform (most platforms auto-deploy on registry push or git push)
  - Run a smoke test: `curl -f https://fsma-service.example.com/health`
- [ ] **Multi-environment config** — Add config files or env templates for:
  - `development` — local, `ALLOWED_ORIGINS=*`, no auth, `CHAT_MODEL` may be smaller/cheaper.
  - `staging` — deployed, locked origins, auth enabled, real model, connected to a test n8n workflow + test Tally form.
  - `production` — hard-locked origins, auth enforced, real model, real n8n + Tally.
- [ ] **Structured logging** — Replace `print()` and implicit uvicorn logs with JSON-structured logs:
  - Every log line includes: `timestamp`, `level`, `request_id`, `endpoint`, `latency_ms`, `status_code`.
  - Use Python's `logging` module with a JSON formatter (e.g., `python-json-logger`).
  - Log key decisions: "exemption verdict computed", "LLM call started/completed", "webhook signature verified/failed".
- [ ] **Health monitoring & alerting** — At minimum:
  - Uptime check: ping `/health` every 60s from an external monitor (Better Uptime, Upptime, or the hosting platform's built-in).
  - Alert if `/health` fails 2 consecutive checks.
  - Optional: push metrics to a Prometheus endpoint or the hosting platform's metrics dashboard.
- [ ] **Docker image published to registry** — Currently no image is pushed anywhere. Integrate into CD pipeline.
- [ ] **Error tracking** — Add Sentry (or equivalent) for capturing unhandled exceptions with full stack traces. FastAPI has native Sentry integration. Do not send PII (user questions, email addresses) to Sentry — configure `send_default_pii=False`.

---

## 🟢 MEDIUM-LOW — Code & Testing Quality

- [ ] **Integration tests for the FastAPI service** — Unit tests cover logic, but no tests spin up the FastAPI app and call endpoints end-to-end. Add `TestClient`-based tests for:
  - `POST /ask` with a real or mocked retriever — verify response shape, citation structure, in-scope flag.
  - `POST /exempt` with all 15 canonical scenarios — verify HTTP 200 + correct verdict.
  - `POST /webhooks/tally` with valid HMAC signature — verify full response payload (customerEmail, leadRow, slackText).
  - `POST /webhooks/tally` with invalid/expired/missing signature — verify HTTP 401.
- [ ] **Load testing** — No benchmarks exist. Run `locust` or `k6` against:
  - `/exempt` — expected to be very fast (<5ms), should handle 100+ concurrent requests trivially.
  - `/ask` — the bottleneck (LLM call + embedding). Measure P50/P95/P99 latency and max throughput. Establish a baseline so future changes can be compared.
  - `/webhooks/tally` — exercises mapping + exemption + response builders, expected <20ms.
- [ ] **Test coverage reporting** — Add `coverage.py` with `pytest-cov` to CI. Set a coverage threshold (e.g., ≥80% on `src/fda_traceability_rag/` and `service/`). Exclude test files and demo code.
- [ ] **RAG evaluation baseline** — `fda-rag eval` and RAGAS are mentioned in the README but no eval results are committed. Run the eval once, record hit@k and MRR scores, and commit the results as `data/eval-baseline.json`. Re-run in CI to catch retrieval regressions.
- [ ] **TypeScript package published** — `@farmersfront/fsma204-exemption` exists as source-only in `web/`. Publish to npm (public or private) so the widget can be `npm install`'d rather than copied. Steps:
  1. Add `"publishConfig"` to `web/package.json`.
  2. Run `npm publish` from `web/` in CI on tag push.
  3. Or keep it as a git dependency (`"@farmersfront/fsma204-exemption": "github:CrossCraftAI/farm-RAG#web"`) for now — but document the install method.
- [ ] **Semantic versioning & changelog** — No version tags or `CHANGELOG.md`. Start with `v0.2.0` for the current state (two-tier architecture), then follow semver on each release. Add a CI check that `version` in `pyproject.toml` and `web/package.json` match.

---

## 🔵 NICE-TO-HAVE — Operations & Resilience

- [ ] **Replicas & failover** — Single-container design. For production: run 2+ replicas behind a load balancer. The service is stateless (Chroma reads from a volume, no in-memory state that matters across requests), so horizontal scaling is straightforward. Document the minimum replica count.
- [ ] **Incremental ingestion / index versioning** — Chroma index is rebuilt from scratch on every `fda-rag ingest`. Add:
  - A version marker file (`data/VERSION` or `data/chroma/version.txt`) with the ingest date + source document hashes.
  - Support for appending new FDA documents without a full rebuild (Chroma supports `collection.add()`).
  - A CLI command `fda-rag update` that fetches only new/updated sources.
- [ ] **Inflation threshold audit** — `$25,000` produce farm cutoff is a **2020 baseline**. The FDA publishes annual inflation-adjusted figures at `fda.gov/food/food-safety-modernization-act-fsma/fsma-inflation-adjusted-cut-offs`. Before launch:
  1. Check the current adjusted figure.
  2. Update `src/fda_traceability_rag/exemption.py:19` (`PRODUCE_FARM_AVG_USD`).
  3. Update `web/src/exemption/thresholds.ts:19` (`PRODUCE_FARM_AVG_USD.value` + `asOf` date).
  4. Re-run exemption tests (15 shared scenarios) — verify no verdict flips.
  5. Document the update cadence (annual, aligned with FDA's publication).
- [ ] **Dependency scanning / SBOM** — No Dependabot, Snyk, or Renovate. Add:
  - Dependabot for Python (`pip`) and npm dependencies.
  - Or `pip-audit` + `npm audit` in CI on every push.
  - Generate an SBOM (e.g., `cyclonedx-python`, `cyclonedx-npm`) and attach to releases.
- [ ] **n8n workflow backup process** — `data/n8n-backup-XrbhM3fwsFgnGb9J.json` is a stale one-off export. Document:
  - How to export the live workflow from n8n after editing.
  - Where to store backups (`integrations/n8n/backups/` with date stamps).
  - That the authoritative copy lives in `integrations/n8n/tally-fsma204-workflow.json`.
- [ ] **`data/` directory reproducibility** — Raw FDA source files are gitignored. Ensure `fda-rag ingest` is fully reproducible:
  - Pin the exact URLs and document the fetch date.
  - Add a `data/Makefile` or script: `make data` → fetches sources → chunks → indexes.
  - Add hash verification of downloaded files to detect upstream changes.
- [ ] **LLM provider fallback** — Currently depends on a single `OPENAI_BASE_URL` + `OPENAI_API_KEY`. Consider adding a secondary provider config so if the primary is down, the service can fall back (or at least fail gracefully with a clear error). The extractive fallback already works without any API key — ensure that path is well-tested and documented.

---

## ✅ DONE / NOT BLOCKING

- [x] Deterministic exemption engine (TS + Python, validated against 15 shared scenarios)
- [x] Hybrid RAG pipeline (Chroma dense + BM25 sparse + optional cross-encoder reranker)
- [x] FastAPI microservice with `/health`, `/status`, `/ask`, `/exempt`, `/webhooks/tally`
- [x] Dockerfile with HEALTHCHECK
- [x] Tally → n8n → service webhook integration (importable workflow)
- [x] React widget (`ExemptionChecker`) + interactive Vite demo
- [x] Shared test fixtures (`shared/exemption-scenarios.json`) prevent TS/Python drift
- [x] Extractive fallback when no LLM API key is set
- [x] HMAC webhook signature verification (`_verify_tally_signature`)
- [x] Comprehensive PRD with phased plan (P0-P8, 11-16 eng days)
- [x] Provider-portable LLM via `OPENAI_BASE_URL`
- [x] Stateless design, horizontally scalable
- [x] `.dockerignore` excludes `tests/`, `web/`, `docs/`, `.env*`

---

## Summary

| Area | Status |
|------|--------|
| Core logic (exemption + RAG) | ✅ Production-quality |
| Mock data removal | 🟡 11 items need action; 8 are test-only (safe); 1 critical (`.env` key), 2 staging (n8n placeholders), 1 observability (TALLY_SIGNING_SECRET default) |
| Webhook endpoint deployment | 🟡 Platform choice needed; env vars, TLS, and rate limiting follow |
| Chatbot connectivity | 🟡 Auth not implemented; CORS needs locking down |
| Security (secrets, auth, rate limiting) | 🔴 Critical gap (committed key, open endpoints) |
| CI/CD + automation | 🟡 Missing entirely |
| Observability (logging, metrics, alerting) | 🟡 Missing entirely |
| Testing (integration + load) | 🟢 Unit tests solid; integration + load missing |
| Packaging (Docker registry, npm publish) | 🟢 Source-only today |
| Resilience (replicas, failover, index versioning) | 🔵 Nice-to-have for v1 |

### Suggested order of attack

1. **Immediately:** Rotate the committed API key + purge from git history (M1, 🔴#1)
2. **This week:** Delete stale n8n backup (M3), fix placeholder URLs in n8n workflow (M7-M11), fix User-Agent (M24), fix `TALLY_SIGNING_SECRET` default (M15), fix CORS default (M16-M17)
3. **Before first deploy:** Choose hosting platform, set up CI/CD, add rate limiting, add `/ask` auth, implement structured logging
4. **Before public launch:** Audit inflation threshold (🔵), add integration tests + load tests, set up monitoring/alerting, publish TS package
5. **Post-launch:** Incremental ingestion, redundancy, dependency scanning, provider fallback
