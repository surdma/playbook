"""SQLAlchemy 2.0 ORM models for AuraVibe SQLite state store."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BatchORM(Base):
    __tablename__ = "batches"
    __table_args__ = (UniqueConstraint("date", "slot", name="uq_batches_date_slot"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run: Mapped[str] = mapped_column(String(64), nullable=False)
    date: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    slot: Mapped[str] = mapped_column(String(64), nullable=False)
    window: Mapped[str | None] = mapped_column(String(128), nullable=True)
    account: Mapped[str] = mapped_column(String(64), nullable=False, default="surdma")
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, default="4143323021")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unsent")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    report_md: Mapped[str | None] = mapped_column(Text, nullable=True)
    imported_from: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    items: Mapped[list[ItemORM]] = relationship(
        back_populates="batch", cascade="all, delete-orphan", order_by="ItemORM.n"
    )
    likes: Mapped[list[LikeTargetORM]] = relationship(
        back_populates="batch", cascade="all, delete-orphan", order_by="LikeTargetORM.id"
    )


class ItemORM(Base):
    __tablename__ = "items"
    __table_args__ = (
        UniqueConstraint("batch_id", "kind", "n", name="uq_items_batch_kind_n"),
        Index("ix_items_tweet_id", "tweet_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    n: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)  # reply|quote|original|repost|spare_reply|spare_quote
    section: Mapped[str | None] = mapped_column(String(128), nullable=True)
    send_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tweet_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    thread_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    author_handle: Mapped[str] = mapped_column(String(128), nullable=False, default="surdma")
    author_followers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    posted_at_lagos: Mapped[str | None] = mapped_column(String(64), nullable=True)
    posted_at_utc: Mapped[str | None] = mapped_column(String(64), nullable=True)
    age_when_found_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    context: Mapped[str | None] = mapped_column(Text, nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    item_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unsent")
    tap_link: Mapped[str] = mapped_column(Text, nullable=False)
    verified_on_x: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verified_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    batch: Mapped[BatchORM] = relationship(back_populates="items")
    variants: Mapped[list[ItemVariantORM]] = relationship(
        back_populates="item", cascade="all, delete-orphan", order_by="ItemVariantORM.idx"
    )


class ItemVariantORM(Base):
    __tablename__ = "item_variants"
    __table_args__ = (UniqueConstraint("item_id", "idx", name="uq_item_variants_item_idx"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    idx: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(64), nullable=False)
    angle: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    tap_link: Mapped[str] = mapped_column(Text, nullable=False)

    item: Mapped[ItemORM] = relationship(back_populates="variants")


class AuthorORM(Base):
    __tablename__ = "authors"

    handle: Mapped[str] = mapped_column(String(128), primary_key=True)
    display_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    followers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cohort: Mapped[str | None] = mapped_column(String(128), nullable=True)
    feed_source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prior_engaged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class MetricSnapshotORM(Base):
    __tablename__ = "metric_snapshots"

    tweet_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    views: Mapped[int | None] = mapped_column(Integer, nullable=True)
    likes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    replies: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retweets: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="unknown")


class LikeTargetORM(Base):
    __tablename__ = "like_targets"
    __table_args__ = (UniqueConstraint("batch_id", "tweet_id", name="uq_like_targets_batch_tweet"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tweet_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    handle: Mapped[str] = mapped_column(String(128), nullable=False)
    why: Mapped[str | None] = mapped_column(Text, nullable=True)
    tap_link: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unsent")

    batch: Mapped[BatchORM] = relationship(back_populates="likes")


class UsedIdORM(Base):
    __tablename__ = "used_ids"

    tweet_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    first_used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    batch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("batches.id", ondelete="SET NULL"), nullable=True
    )


class EventORM(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("batches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    item_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("items.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AppSettingORM(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
