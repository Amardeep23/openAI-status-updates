"""Generic console handler (fallback)."""

from base import BaseWorker


class ConsoleWorker(BaseWorker):
    def handle(self, payload: dict) -> None:
        self._log_line({"event": "rss_update", **{k: v for k, v in payload.items() if v is not None}})
