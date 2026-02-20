"""Tests for poller.payloads."""
import pytest
from payloads import StatusEvent


def test_status_event_roundtrip():
    e = StatusEvent(
        source="openai_status",
        queue_key="rss:openai_status",
        guid="https://status.openai.com/incidents/xyz",
        title="Test incident",
        link="https://status.openai.com/incidents/xyz",
        description="Desc",
        pub_date="2025-02-20T12:00:00Z",
        affected_components=["Chat Completions", "Images"],
        status="Resolved",
    )
    raw = e.to_queue_value()
    e2 = StatusEvent.from_queue_value(raw)
    assert e2.guid == e.guid
    assert e2.title == e.title
    assert e2.affected_components == e.affected_components
    assert e2.status == e.status
