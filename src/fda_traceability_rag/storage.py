from __future__ import annotations

import datetime
import hashlib
import json
import logging
from pathlib import Path
from typing import Iterable, Optional

import chromadb
import numpy as np
from sentence_transformers import SentenceTransformer

from fda_traceability_rag.models import Chunk

logger = logging.getLogger("farm-rag")

DEFAULT_EMBEDDING_MODEL = "BAAI/bge-base-en-v1.5"
INDEX_VERSION = 1


class ChunkStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def write(self, chunks: Iterable[Chunk]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            for chunk in chunks:
                handle.write(json.dumps({"text": chunk.text, "metadata": chunk.to_metadata()}) + "\n")

    def read(self) -> list[Chunk]:
        if not self.path.exists():
            return []
        chunks = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                chunks.append(Chunk.from_record(record["text"], record["metadata"]))
        return chunks


class VectorStore:
    def __init__(
        self,
        persist_dir: Path,
        collection_name: str = "fda_traceability",
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
    ) -> None:
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model
        self._model: Optional[SentenceTransformer] = None
        try:
            self.client = chromadb.PersistentClient(path=str(persist_dir))
        except Exception as exc:
            raise RuntimeError(
                f"Failed to open ChromaDB at {persist_dir}: {exc}"
            ) from exc

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.embedding_model_name)
        return self._model

    def rebuild(self, chunks: list[Chunk], batch_size: int = 64) -> None:
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        try:
            self.client.delete_collection(self.collection_name)
        except ValueError:
            # Collection doesn't exist yet — that's fine.
            logger.debug("Collection %s did not exist; creating new.", self.collection_name)
        except Exception as exc:
            logger.warning(
                "Unexpected error deleting collection %s",
                self.collection_name,
                extra={"error": str(exc)},
            )
            raise
        collection = self.client.create_collection(self.collection_name, metadata={"hnsw:space": "cosine"})
        logger.info(
            "Rebuilding Chroma collection %s with %d chunks",
            self.collection_name,
            len(chunks),
        )

        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            embeddings = self.embed([chunk.text for chunk in batch])
            collection.add(
                ids=[chunk.chunk_id for chunk in batch],
                documents=[chunk.text for chunk in batch],
                metadatas=[chunk.to_metadata() for chunk in batch],
                embeddings=embeddings.tolist(),
            )

    def query(self, query: str, n_results: int = 8, where: Optional[dict] = None) -> list[tuple[Chunk, float]]:
        try:
            collection = self.client.get_collection(self.collection_name)
        except Exception as exc:
            raise RuntimeError(
                f"ChromaDB index not found or corrupt at {self.persist_dir}. "
                f"Run `fda-rag ingest` first. Original error: {exc}"
            ) from exc
        embedding = self.embed([query])[0].tolist()
        result = collection.query(
            query_embeddings=[embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        matches = []
        for document, metadata, distance in zip(documents, metadatas, distances):
            chunk = Chunk.from_record(document, metadata)
            score = 1.0 - float(distance)
            matches.append((chunk, score))
        return matches

    def embed(self, texts: list[str]) -> np.ndarray:
        embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(embeddings, dtype=np.float32)


# ----------------------------------------------------------------- index versioning


def write_index_version(data_dir: Path, chunk_count: int) -> None:
    """Write a VERSION marker file after a successful index build."""
    chunks_path = data_dir / "processed" / "chunks.jsonl"
    chunks_hash = ""
    if chunks_path.exists():
        chunks_hash = hashlib.sha256(chunks_path.read_bytes()).hexdigest()[:16]

    version_info = {
        "version": INDEX_VERSION,
        "built_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "chunks_hash": chunks_hash,
        "chunk_count": chunk_count,
    }
    version_dir = data_dir / "chroma"
    version_dir.mkdir(parents=True, exist_ok=True)
    (version_dir / "VERSION").write_text(json.dumps(version_info, indent=2))
    logger.info("Wrote index VERSION file", extra={"version_info": version_info})


def read_index_version(data_dir: Path) -> dict | None:
    """Read the VERSION marker file. Returns None if the index hasn't been built."""
    version_path = data_dir / "chroma" / "VERSION"
    if not version_path.exists():
        return None
    try:
        return json.loads(version_path.read_text())
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Corrupt VERSION file at %s: %s", version_path, exc)
        return None
