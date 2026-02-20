"""Tests for worker.queue (pop)."""
import pytest
from queue_client import QueueClient


@pytest.fixture
def queue_client():
    try:
        c = QueueClient("redis://localhost:6379")
        c._redis.ping()
        return c
    except Exception:
        pytest.skip("Redis not available")


def test_pop_timeout(queue_client):
    key = "test:worker:empty"
    queue_client._redis.delete(key)
    assert queue_client.pop(key, timeout_sec=0.5) is None


def test_pop_after_push(queue_client):
    key = "test:worker:contract"
    queue_client._redis.delete(key)
    try:
        import json
        queue_client._redis.lpush(key, json.dumps({"guid": "g1", "title": "T1"}))
        out = queue_client.pop(key, timeout_sec=1.0)
        assert out is not None and out["guid"] == "g1" and out["title"] == "T1"
    finally:
        queue_client._redis.delete(key)
