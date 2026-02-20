"""Queue client for worker: pop only. Uses Redis List BRPOP."""

import json
from typing import Any, Dict, Optional

from redis_client import get_redis


class QueueClient:
    def __init__(self, redis_url: Optional[str] = None):
        self._redis = get_redis(redis_url)

    def pop(self, queue_key: str, timeout_sec: float = 30.0) -> Optional[Dict[str, Any]]:
        result = self._redis.brpop(queue_key, timeout=timeout_sec)
        if result is None:
            return None
        _, raw = result
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        return json.loads(raw)
