"""Tests for FDA source fetching (Tier B / RAG)."""

from __future__ import annotations

import inspect


def test_user_agent_points_to_repo():
    """M24: The User-Agent in sources.py must reference the actual project, not
    fda.gov (which implied FDA operated the bot).
    """
    from fda_traceability_rag.sources import _get as sources_get

    source = inspect.getsource(sources_get)
    assert "+https://www.fda.gov/" not in source, (
        "User-Agent still contains fda.gov URL — it should reference the actual project"
    )
    assert "+https://github.com/CrossCraftAI/farm-RAG" in source
