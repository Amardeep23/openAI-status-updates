"""Tests for poller.openai_status (specific OpenAI poller)."""
import pytest
from openai_status import (
    _parse_affected_components,
    _parse_status,
    OpenAIPoller,
)


def test_parse_affected_components():
    html = """
    <b>Affected components</b>
    <ul>
    <li>Video generation (Operational)</li>
    <li>Images (Operational)</li>
    </ul>
    """
    components = _parse_affected_components(html)
    assert "Video generation" in components or "Images" in components


def test_parse_status():
    assert "Resolved" in _parse_status("<b>Status: Resolved</b><br/>")
    assert "Investigating" in _parse_status("Status: Investigating")


def test_openai_poller_seen_state(redis_url="redis://localhost:6379"):
    try:
        import redis
        r = redis.from_url(redis_url)
        r.ping()
    except Exception:
        pytest.skip("Redis not available")
    poller = OpenAIPoller(redis_url=redis_url)
    key = "rss:openai_status"
    seen_key = poller._seen_key(key)
    r.delete(seen_key)
    try:
        assert poller._is_seen(key, "guid-1") is False
        poller._mark_seen(key, "guid-1")
        assert poller._is_seen(key, "guid-1") is True
    finally:
        r.delete(seen_key)
