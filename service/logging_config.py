"""Structured JSON logging for the farm-RAG FastAPI service.

Uses only Python stdlib -- no external dependencies like python-json-logger.
"""

from __future__ import annotations

import json
import logging
import os
from contextvars import ContextVar
from typing import Any, Optional

# Context variable for the current request ID, thread-safe.
# Falls back to "-" when no request is being processed.
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")


class JSONFormatter(logging.Formatter):
    """Output log records as single-line JSON objects.

    Each log entry includes:
      - timestamp (ISO-8601)
      - level
      - logger (logger name)
      - request_id (from context var; "-" when unset)
      - message
      - exception (if present, as a formatted traceback)
    """

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get(),
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry, ensure_ascii=False)


def setup_logging() -> None:
    """Configure the root logger and uvicorn loggers with JSON output.

    Respects the ``LOG_LEVEL`` environment variable (default ``INFO``).
    Call this *before* importing any module that triggers ``uvicorn.run()``
    so that the access and error loggers inherit the JSON formatter.
    """
    level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    # Map common verbose names to their numeric equivalents
    numeric_level: int = getattr(logging, level, logging.INFO)

    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    # Replace existing handlers (e.g. the default stderr handler)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Reconfigure uvicorn's own loggers so access/error lines are also JSON.
    for name in ("uvicorn", "uvicorn.access", "uvicorn.error"):
        uvicorn_logger: Optional[logging.Logger] = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.addHandler(handler)
        uvicorn_logger.setLevel(numeric_level)
        uvicorn_logger.propagate = False
