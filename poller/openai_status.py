"""OpenAI status RSS poller (specific). Conditional GET, feedparser, diff via Redis, push only on diff."""

import logging
import re
from typing import Any, Optional, Tuple

import feedparser
import httpx

from base import BasePoller
from payloads import StatusEvent
from queue_client import QueueClient
from redis_client import get_redis

logger = logging.getLogger(__name__)

SEEN_KEY_PREFIX = "seen:"
SEEN_TTL_SEC = 86400 * 14  # 14 days


def _parse_affected_components(description: str) -> list:
    """Extract 'Affected components' list from HTML description."""
    components = []
    for m in re.finditer(r"<li>\s*([^<]+?)\s*\([^)]*\)\s*</li>", description, re.I | re.DOTALL):
        components.append(m.group(1).strip())
    if not components:
        if "Affected components" in description or "affected components" in description.lower():
            for m in re.finditer(r"<li>([^<]+)</li>", description, re.I):
                components.append(m.group(1).strip())
    return components


def _parse_status(description: str) -> str:
    """Extract Status: ... from description."""
    m = re.search(r"<b>Status:\s*</b>([^<]+)", description, re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r"Status:\s*(\w+)", description, re.I)
    return m.group(1).strip() if m else ""


def _fetch_feed(url: str, etag: Optional[str] = None, modified: Optional[str] = None) -> Tuple[Any, Optional[str], Optional[str]]:
    headers = {}
    if etag:
        headers["If-None-Match"] = etag
    if modified:
        headers["If-Modified-Since"] = modified
    with httpx.Client(follow_redirects=True) as client:
        r = client.get(url, headers=headers or None, timeout=30.0)
    if r.status_code == 304:
        return None, etag, modified
    r.raise_for_status()
    feed = feedparser.parse(r.content, response_headers=dict(r.headers))
    new_etag = r.headers.get("etag") or etag
    new_modified = r.headers.get("last-modified") or modified
    return feed, new_etag, new_modified


class OpenAIPoller(BasePoller):
    """Specific poller for https://status.openai.com/feed.rss."""

    def __init__(self, redis_url: Optional[str] = None):
        self._redis = get_redis(redis_url)
        self._queue = QueueClient(redis_url)
        self._etag = None
        self._modified = None

    def _seen_key(self, queue_key: str) -> str:
        return f"{SEEN_KEY_PREFIX}{queue_key}"

    def _is_seen(self, queue_key: str, guid: str) -> bool:
        return bool(self._redis.sismember(self._seen_key(queue_key), guid))

    def _mark_seen(self, queue_key: str, guid: str) -> None:
        key = self._seen_key(queue_key)
        self._redis.sadd(key, guid)
        self._redis.expire(key, SEEN_TTL_SEC)

    def run_once(self, config: dict) -> None:
        feed_url = config["feed_url"]
        queue_key = config["queue_key"]
        source = config.get("source", "openai_status")

        try:
            feed, self._etag, self._modified = _fetch_feed(
                feed_url, self._etag, self._modified
            )
        except Exception as e:
            logger.warning("Fetch failed for %s: %s", feed_url, e)
            return

        if feed is None:
            return

        for entry in getattr(feed, "entries", []):
            guid = entry.get("id") or entry.get("link") or entry.get("title", "")
            if not guid:
                continue
            if self._is_seen(queue_key, guid):
                continue

            title = entry.get("title", "")
            link = entry.get("link", "")
            desc = entry.get("description", "")
            if hasattr(entry.get("published_parsed"), "__iter__"):
                from time import strftime
                pub_date = strftime("%Y-%m-%dT%H:%M:%SZ", entry["published_parsed"]) if entry.get("published_parsed") else ""
            else:
                pub_date = entry.get("published", "") or ""

            affected = _parse_affected_components(desc)
            status = _parse_status(desc)

            event = StatusEvent(
                source=source,
                queue_key=queue_key,
                guid=guid,
                title=title,
                link=link,
                description=desc,
                pub_date=pub_date,
                affected_components=affected or None,
                status=status or None,
            )
            self._queue.push(queue_key, event)
            self._mark_seen(queue_key, guid)
            logger.info("Pushed event %s to %s", event.guid[:20], queue_key)
