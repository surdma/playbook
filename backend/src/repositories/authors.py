"""Authors intelligence repository."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import AuthorORM


class AuthorRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, handle: str) -> AuthorORM | None:
        return self.session.get(AuthorORM, handle.lstrip("@").lower())

    def get_many(self, handles: list[str]) -> dict[str, AuthorORM]:
        keys = [h.lstrip("@").lower() for h in handles if h]
        if not keys:
            return {}
        stmt = select(AuthorORM).where(AuthorORM.handle.in_(keys))
        return {a.handle: a for a in self.session.scalars(stmt).all()}

    def upsert(
        self,
        *,
        handle: str,
        display_name: str | None = None,
        followers: int | None = None,
        cohort: str | None = None,
        feed_source: str | None = None,
        prior_engaged: bool | None = None,
    ) -> AuthorORM:
        key = handle.lstrip("@").lower()
        now = datetime.now(timezone.utc)
        existing = self.session.get(AuthorORM, key)
        if existing is not None:
            if display_name:
                existing.display_name = display_name
            if followers is not None:
                existing.followers = followers
            if cohort:
                existing.cohort = cohort
            if feed_source:
                existing.feed_source = feed_source
            if prior_engaged is not None:
                existing.prior_engaged = existing.prior_engaged or prior_engaged
            existing.last_seen_at = now
            self.session.flush()
            return existing

        author = AuthorORM(
            handle=key,
            display_name=display_name or handle.lstrip("@"),
            followers=followers,
            cohort=cohort,
            feed_source=feed_source,
            prior_engaged=bool(prior_engaged),
            last_seen_at=now,
        )
        self.session.add(author)
        self.session.flush()
        return author
