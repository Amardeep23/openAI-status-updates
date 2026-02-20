"""Pop from queue by key, return payload dict or None."""

from typing import Optional

from queue_client import QueueClient


def consume_one(queue_client: QueueClient, queue_key: str, timeout_sec: float = 30.0) -> Optional[dict]:
    return queue_client.pop(queue_key, timeout_sec=timeout_sec)
