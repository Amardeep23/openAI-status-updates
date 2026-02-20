"""Entrypoint: load config, run enabled pollers in a loop. Add specific pollers in this folder."""

import logging
import time

from config_loader import load_config
from openai_status import OpenAIPoller

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REGISTRY = {
    "openai_status": OpenAIPoller,
}


def run():
    cfg = load_config()
    redis_url = cfg["redis_url"]
    pollers_config = cfg["pollers"]

    instances = {}
    for name, pc in pollers_config.items():
        if not pc.get("enabled", True):
            continue
        cls = REGISTRY.get(name)
        if cls is None:
            logger.warning("Unknown poller %s, skip", name)
            continue
        instances[name] = (cls(redis_url=redis_url), pc)

    if not instances:
        logger.warning("No enabled pollers in config")
        return

    while True:
        for name, (poller, pc) in instances.items():
            try:
                poller.run_once(pc)
            except Exception as e:
                logger.exception("Poller %s failed: %s", name, e)
            interval = pc.get("poll_interval_seconds", 300)
            time.sleep(interval)


if __name__ == "__main__":
    run()
