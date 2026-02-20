"""Entrypoint: load config; for each (queue_key, concurrency, handler) start N consumers."""

import logging
import threading

from config_loader import load_config
from consumer import consume_one
from queue_client import QueueClient
from redis_client import get_redis
from __init__ import REGISTRY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _worker_loop(queue_key: str, handler_name: str, redis_url: str) -> None:
    queue_client = QueueClient(redis_url)
    redis_client = get_redis(redis_url)
    handler_cls = REGISTRY.get(handler_name)
    if handler_cls is None:
        from console import ConsoleWorker
        handler_cls = ConsoleWorker
    handler = handler_cls(redis_client=redis_client)

    while True:
        try:
            payload = consume_one(queue_client, queue_key, timeout_sec=30.0)
            if payload is None:
                continue
            handler.handle_with_dedupe(payload, message_id=payload.get("guid"))
        except Exception as e:
            logger.exception("Worker %s %s failed: %s", queue_key, handler_name, e)


def run():
    cfg = load_config()
    redis_url = cfg["redis_url"]
    workers = cfg.get("workers") or []

    if not workers:
        logger.warning("No workers in config")
        return

    threads = []
    for w in workers:
        queue_key = w.get("queue_key")
        concurrency = w.get("concurrency", 1)
        handler_name = w.get("handler", "openai")
        if not queue_key:
            continue
        for i in range(concurrency):
            t = threading.Thread(
                target=_worker_loop,
                args=(queue_key, handler_name, redis_url),
                name="worker-%s-%s" % (queue_key, i),
                daemon=False,
            )
            t.start()
            threads.append(t)
            logger.info("Started worker %s for %s (handler=%s)", i, queue_key, handler_name)

    for t in threads:
        t.join()


if __name__ == "__main__":
    run()
