"""Abstract base: run_once() does fetch -> diff -> push. Add specific pollers in this folder."""

from abc import ABC, abstractmethod
from typing import Any


class BasePoller(ABC):
    """Implement run_once() to fetch, diff, and push new/updated items to the queue."""

    @abstractmethod
    def run_once(self, config: dict) -> None:
        """Fetch feed, diff against seen state, push only new/updated items to queue."""
        pass
