import hashlib
import json
from datetime import datetime, timezone

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from .db import get_db


router = APIRouter(tags=["Приём событий"])


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    source: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,62}$")
    exception_type: str = Field(min_length=1)
    message: str = Field(max_length=4000)
    file: str = Field(min_length=1)
    line: int = Field(ge=1, le=2**63 - 1)
    traceback: str = Field(min_length=1, max_length=64000)


class EventCreated(BaseModel):
    id: int
    fingerprint: str


@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(event: EventCreate) -> EventCreated:
    # Меняющийся текст ошибки сохраняется в событии, а ключ группы зависит от места сбоя.
    key = json.dumps(
        [event.source, event.exception_type, event.file, event.line],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    fingerprint = hashlib.sha256(key.encode("utf-8")).hexdigest()
    received_at = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")

    with get_db() as db:
        cursor = db.execute(
            """
            INSERT INTO events (
                source, exception_type, message, file, line, traceback, fingerprint, received_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.source,
                event.exception_type,
                event.message,
                event.file,
                event.line,
                event.traceback,
                fingerprint,
                received_at,
            ),
        )
        event_id = cursor.lastrowid
        db.commit()

    return EventCreated(id=event_id, fingerprint=fingerprint)

