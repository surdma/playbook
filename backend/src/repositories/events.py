"""Audit trail events repository."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.db.models import EventORM


class EventRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def record(
        self,
        *,
        action: str,
        batch_id: int | None = None,
        item_id: int | None = None,
        from_status: str | None = None,
        to_status: str | None = None,
        detail: str | None = None,
    ) -> EventORM:
        ev = EventORM(
            action=action,
            batch_id=batch_id,
            item_id=item_id,
            from_status=from_status,
            to_status=to_status,
            detail=detail,
        )
        self.session.add(ev)
        self.session.flush()
        return ev

    def recent(self, limit: int = 50) -> list[EventORM]:
        stmt = select(EventORM).order_by(desc(EventORM.created_at), desc(EventORM.id)).limit(limit)
        return list(self.session.scalars(stmt).all())
