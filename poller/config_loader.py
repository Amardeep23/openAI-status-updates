"""Load poller config from poller/config/pollers.yaml."""

from pathlib import Path
from typing import Optional

import yaml


def load_config(path: Optional[Path] = None) -> dict:
    """Returns dict with redis_url and pollers (name -> config)."""
    if path is None:
        path = Path(__file__).resolve().parent / "config" / "pollers.yaml"
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    return {
        "redis_url": data.get("redis_url", "redis://localhost:6379"),
        "pollers": data.get("pollers", {}),
    }
