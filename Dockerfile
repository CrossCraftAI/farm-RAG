# farm-RAG microservice image (PRD Tier B).
# CPU-only PyTorch shrinks the image ~1.5 GB. The Chroma index and processed chunks
# are pre-baked (COPY data/) so the build has no network dependency on FDA.gov.
# The lightweight exemption checker (Tier A) does NOT need this image.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/app/data

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY service ./service
COPY shared ./shared

# CPU-only PyTorch saves ~1.5 GB of image size vs the default CUDA-capable wheel.
RUN pip install --upgrade pip \
    && pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -e ".[service]"

# Pre-baked Chroma index and processed chunks (built locally with `fda-rag ingest`).
# No network access required at build time — the image is fully self-contained.
COPY data/ /app/data/

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "8000"]
