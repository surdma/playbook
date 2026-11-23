"""Deduplication used_ids repository."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.db.models import UsedIdORM


class UsedIdRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> set[str]:
        stmt = select(UsedIdORM.tweet_id)
        return set(self.session.scalars(stmt).all())

    def count(self) -> int:
        stmt = select(func.count(UsedIdORM.tweet_id))
        return int(self.session.scalar(stmt) or 0)

    def add_many(self, tweet_ids: list[str], batch_id: int | None = None) -> int:
        clean = {str(tid).strip() for tid in tweet_ids if str(tid or "").strip().isdigit()}
        if not clean:
            return 0
        existing = set(
            self.session.scalars(select(UsedIdORM.tweet_id).where(UsedIdORM.tweet_id.in_(clean))).all()
        )
        added = 0
        for tid in sorted(clean - existing):
            self.session.add(UsedIdORM(tweet_id=tid, batch_id=batch_id))
            added += 1
        self.session.flush()
        return added
