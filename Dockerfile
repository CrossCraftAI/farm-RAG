# RAG microservice image (PRD Tier B). Heavy by design: torch / chromadb /
# sentence-transformers. The lightweight exemption checker (Tier A) does NOT need
# this image — it ships client-side in the host page.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/app/data

WORKDIR /app

# System deps occasionally needed by the ML stack.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY service ./service
COPY shared ./shared

RUN pip install --upgrade pip && pip install -e ".[service]"

# Build the prebuilt index at image build time (fetches FDA sources over the
# network). For an air-gapped build, instead mount a prepopulated DATA_DIR volume
# and remove this line.
RUN fda-rag ingest

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "8000"]
