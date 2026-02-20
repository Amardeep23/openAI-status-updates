"""Event model for status updates. Serializes to JSON for Redis queue."""

from typing import Optional

from pydantic import BaseModel


class StatusEvent(BaseModel):
    """Event pushed to queue (consumed by worker app)."""

    source: str
    queue_key: str
    guid: str
    title: str
    link: str = ""
    description: str = ""
    pub_date: str = ""
    affected_components: Optional[list] = None
    status: Optional[str] = None

    def to_queue_value(self) -> str:
        return self.model_dump_json()

    @classmethod
    def from_queue_value(cls, raw: str) -> "StatusEvent":
        return cls.model_validate_json(raw)
