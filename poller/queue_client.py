"""Queue client for poller: push only. Uses Redis List LPUSH."""

import json
from typing import Optional, Union

from payloads import StatusEvent
from redis_client import get_redis


class QueueClient:
    """Push JSON payloads to queue key (Redis list)."""

    def __init__(self, redis_url: Optional[str] = None):
        self._redis = get_redis(redis_url)

    def push(self, queue_key: str, payload: Union[dict, StatusEvent]) -> None:
        if isinstance(payload, StatusEvent):
            raw = payload.to_queue_value()
        else:
            raw = json.dumps(payload)
        self._redis.lpush(queue_key, raw)
