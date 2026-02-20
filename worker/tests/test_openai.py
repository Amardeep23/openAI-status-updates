"""Tests for worker.openai (specific handler)."""
import pytest
from openai import OpenAIWorker


def test_openai_worker_handle_logs_structure(caplog):
    import logging
    caplog.set_level(logging.INFO)
    worker = OpenAIWorker(redis_client=None)
    payload = {
        "queue_key": "rss:openai_status",
        "guid": "g1",
        "title": "Sora 2 Degraded",
        "link": "https://status.openai.com/incidents/xyz",
        "pub_date": "2025-02-18T16:40:22Z",
        "affected_components": ["Video generation"],
        "status": "Resolved",
    }
    worker.handle(payload)
    messages = [r.message for r in caplog.records]
    assert any("Sora 2 Degraded" in m for m in messages)
    assert any("Status: Resolved" in m for m in messages)
    assert any("Affected: Video generation" in m for m in messages)
    assert any("status.openai.com/incidents/xyz" in m for m in messages)
