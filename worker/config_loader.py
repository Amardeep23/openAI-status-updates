"""Load worker config from worker/config/workers.yaml."""

from pathlib import Path
from typing import Optional

import yaml


def load_config(path: Optional[Path] = None) -> dict:
    if path is None:
        path = Path(__file__).resolve().parent / "config" / "workers.yaml"
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    return {
        "redis_url": data.get("redis_url", "redis://localhost:6379"),
        "workers": data.get("workers", []),
    }
