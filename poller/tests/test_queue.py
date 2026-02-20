"""Tests for poller.queue (push)."""
import pytest
from queue_client import QueueClient
from payloads import StatusEvent


@pytest.fixture
def queue_client():
    try:
        c = QueueClient("redis://localhost:6379")
        c._redis.ping()
        return c
    except Exception:
        pytest.skip("Redis not available")


def test_push(queue_client):
    key = "test:poller:push"
    queue_client._redis.delete(key)
    try:
        event = StatusEvent(source="test", queue_key=key, guid="g1", title="T1")
        queue_client.push(key, event)
        raw = queue_client._redis.brpop(key, timeout=1)
        assert raw is not None
        _, data = raw
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        e2 = StatusEvent.from_queue_value(data)
        assert e2.guid == "g1"
        assert e2.title == "T1"
    finally:
        queue_client._redis.delete(key)
