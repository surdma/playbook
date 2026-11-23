"""Metric snapshots time-series repository."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.db.models import MetricSnapshotORM


class MetricSnapshotRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add_snapshot(
        self,
        *,
        tweet_id: str,
        views: int | None = None,
        likes: int | None = None,
        replies: int | None = None,
        retweets: int | None = None,
        source: str = "unknown",
        captured_at: datetime | None = None,
    ) -> MetricSnapshotORM:
        ts = captured_at or datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        existing = self.session.get(MetricSnapshotORM, (tweet_id, ts))
        if existing is not None:
            if views is not None:
                existing.views = views
            if likes is not None:
                existing.likes = likes
            if replies is not None:
                existing.replies = replies
            if retweets is not None:
                existing.retweets = retweets
            existing.source = source
            self.session.flush()
            return existing

        snap = MetricSnapshotORM(
            tweet_id=tweet_id,
            captured_at=ts,
            views=views,
            likes=likes,
            replies=replies,
            retweets=retweets,
            source=source,
        )
        self.session.add(snap)
        self.session.flush()
        return snap

    def latest_for_tweets(self, tweet_ids: list[str]) -> dict[str, MetricSnapshotORM]:
        clean_ids = [tid for tid in set(tweet_ids) if tid]
        if not clean_ids:
            return {}
        stmt = (
            select(MetricSnapshotORM)
            .where(MetricSnapshotORM.tweet_id.in_(clean_ids))
            .order_by(MetricSnapshotORM.tweet_id, desc(MetricSnapshotORM.captured_at))
        )
        latest: dict[str, MetricSnapshotORM] = {}
        for snap in self.session.scalars(stmt).all():
            if snap.tweet_id not in latest:
                latest[snap.tweet_id] = snap
        return latest

    def merged_latest_for_tweets(self, tweet_ids: list[str]) -> dict[str, dict[str, int | str | datetime | None]]:
        """Merge latest non-null values across snapshots for each tweet_id (newest wins)."""
        clean_ids = [tid for tid in set(tweet_ids) if tid]
        if not clean_ids:
            return {}
        stmt = (
            select(MetricSnapshotORM)
            .where(MetricSnapshotORM.tweet_id.in_(clean_ids))
            .order_by(MetricSnapshotORM.tweet_id, desc(MetricSnapshotORM.captured_at))
        )
        merged: dict[str, dict[str, int | str | datetime | None]] = {}
        for snap in self.session.scalars(stmt).all():
            cur = merged.setdefault(
                snap.tweet_id,
                {
                    "views": None,
                    "likes": None,
                    "replies": None,
                    "retweets": None,
                    "captured_at": snap.captured_at,
                    "source": snap.source,
                },
            )
            if cur["views"] is None and snap.views is not None:
                cur["views"] = snap.views
            if cur["likes"] is None and snap.likes is not None:
                cur["likes"] = snap.likes
            if cur["replies"] is None and snap.replies is not None:
                cur["replies"] = snap.replies
            if cur["retweets"] is None and snap.retweets is not None:
                cur["retweets"] = snap.retweets
        return merged
