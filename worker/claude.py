"""Claude-specific handler (example). Add more specific handlers in this folder."""

from base import BaseWorker, _strip_html


class ClaudeWorker(BaseWorker):
    def handle(self, payload: dict) -> None:
        ts = payload.get("pub_date", "")
        affected = payload.get("affected_components") or []
        status = payload.get("status", "")
        title = payload.get("title", "")
        link = payload.get("link", "")
        desc = _strip_html(payload.get("description") or "", max_len=300)
        affected_str = ", ".join(affected) if affected else "—"
        lines = [
            "[%s] %s" % (ts, title),
            "Status: %s" % (status or "—"),
            "Affected: %s" % affected_str,
            "Link: %s" % link,
        ]
        if desc:
            lines.append(desc)
        self._log_readable(lines)
