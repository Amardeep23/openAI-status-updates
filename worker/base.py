"""Abstract BaseWorker: handle(payload). Add specific handlers in this folder."""

import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Optional

logger = logging.getLogger(__name__)

SEEN_LOG_PREFIX = "seen_log:"
SEEN_LOG_TTL_SEC = 86400


def _strip_html(text: str, max_len: int = 200) -> str:
    """Remove HTML tags and collapse whitespace for readable log message."""
    if not text:
        return ""
    s = re.sub(r"<[^>]+>", " ", text)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:max_len] + ("..." if len(s) > max_len else "")


class BaseWorker(ABC):
    def __init__(self, redis_client: Optional[Any] = None):
        self._redis = redis_client

    def _already_logged(self, message_id: str) -> bool:
        if not self._redis:
            return False
        return bool(self._redis.exists(f"{SEEN_LOG_PREFIX}{message_id}"))

    def _mark_logged(self, message_id: str) -> None:
        if self._redis:
            self._redis.setex(f"{SEEN_LOG_PREFIX}{message_id}", SEEN_LOG_TTL_SEC, "1")

    def _log_line(self, data: dict) -> None:
        """Single JSON line (for grep/parsing)."""
        logger.info("%s", json.dumps(data))

    def _log_readable(self, lines: list) -> None:
        """Log multiple lines with a separator for human reading."""
        sep = "-" * 60
        logger.info(sep)
        for line in lines:
            logger.info("  %s", line)
        logger.info(sep)

    @abstractmethod
    def handle(self, payload: dict) -> None:
        pass

    def handle_with_dedupe(self, payload: dict, message_id: Optional[str] = None) -> None:
        mid = message_id or payload.get("guid") or payload.get("event_id")
        if mid and self._already_logged(mid):
            return
        self.handle(payload)
        if mid:
            self._mark_logged(mid)
