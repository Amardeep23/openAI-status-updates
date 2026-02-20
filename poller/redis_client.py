"""Redis connection for poller app."""

from typing import Optional

import redis

REDIS_URL_DEFAULT = "redis://localhost:6379"


def get_redis(url: Optional[str] = None):
    """Return a Redis client. Uses REDIS_URL env or provided url."""
    import os
    u = url or os.environ.get("REDIS_URL") or REDIS_URL_DEFAULT
    return redis.from_url(u)
