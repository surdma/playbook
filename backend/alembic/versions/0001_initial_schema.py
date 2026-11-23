"""Initial AuraVibe SQLite schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-23
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "batches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("run", sa.String(64), nullable=False),
        sa.Column("date", sa.String(16), nullable=False),
        sa.Column("slot", sa.String(64), nullable=False),
        sa.Column("window", sa.String(128), nullable=True),
        sa.Column("account", sa.String(64), nullable=False, server_default="surdma"),
        sa.Column("user_id", sa.String(64), nullable=False, server_default="4143323021"),
        sa.Column("status", sa.String(32), nullable=False, server_default="unsent"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("goal", sa.Text(), nullable=True),
        sa.Column("report_md", sa.Text(), nullable=True),
        sa.Column("imported_from", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("date", "slot", name="uq_batches_date_slot"),
    )
    op.create_index("ix_batches_date", "batches", ["date"])

    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("batches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("n", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("section", sa.String(128), nullable=True),
        sa.Column("send_at", sa.String(32), nullable=True),
        sa.Column("tweet_id", sa.String(32), nullable=True),
        sa.Column("thread_url", sa.String(512), nullable=True),
        sa.Column("author_handle", sa.String(128), nullable=False, server_default="surdma"),
        sa.Column("author_followers", sa.Integer(), nullable=True),
        sa.Column("posted_at_lagos", sa.String(64), nullable=True),
        sa.Column("posted_at_utc", sa.String(64), nullable=True),
        sa.Column("age_when_found_min", sa.Integer(), nullable=True),
        sa.Column("age_note", sa.Text(), nullable=True),
        sa.Column("source_text", sa.Text(), nullable=True),
        sa.Column("context", sa.Text(), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("item_status", sa.String(32), nullable=False, server_default="unsent"),
        sa.Column("tap_link", sa.Text(), nullable=False),
        sa.Column("verified_on_x", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("verified_url", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("batch_id", "kind", "n", name="uq_items_batch_kind_n"),
    )
    op.create_index("ix_items_batch_id", "items", ["batch_id"])
    op.create_index("ix_items_tweet_id", "items", ["tweet_id"])

    op.create_table(
        "item_variants",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(64), nullable=False),
        sa.Column("angle", sa.String(64), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("tap_link", sa.Text(), nullable=False),
        sa.UniqueConstraint("item_id", "idx", name="uq_item_variants_item_idx"),
    )
    op.create_index("ix_item_variants_item_id", "item_variants", ["item_id"])

    op.create_table(
        "authors",
        sa.Column("handle", sa.String(128), primary_key=True),
        sa.Column("display_name", sa.String(256), nullable=True),
        sa.Column("followers", sa.Integer(), nullable=True),
        sa.Column("cohort", sa.String(128), nullable=True),
        sa.Column("feed_source", sa.String(64), nullable=True),
        sa.Column("prior_engaged", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "metric_snapshots",
        sa.Column("tweet_id", sa.String(32), primary_key=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("views", sa.Integer(), nullable=True),
        sa.Column("likes", sa.Integer(), nullable=True),
        sa.Column("replies", sa.Integer(), nullable=True),
        sa.Column("retweets", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(64), nullable=False, server_default="unknown"),
    )

    op.create_table(
        "like_targets",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("batches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tweet_id", sa.String(32), nullable=False),
        sa.Column("handle", sa.String(128), nullable=False),
        sa.Column("why", sa.Text(), nullable=True),
        sa.Column("tap_link", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="unsent"),
        sa.UniqueConstraint("batch_id", "tweet_id", name="uq_like_targets_batch_tweet"),
    )
    op.create_index("ix_like_targets_batch_id", "like_targets", ["batch_id"])
    op.create_index("ix_like_targets_tweet_id", "like_targets", ["tweet_id"])

    op.create_table(
        "used_ids",
        sa.Column("tweet_id", sa.String(32), primary_key=True),
        sa.Column("first_used_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("batches.id", ondelete="SET NULL"), nullable=True),
    )

    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("batches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("from_status", sa.String(32), nullable=True),
        sa.Column("to_status", sa.String(32), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_events_batch_id", "events", ["batch_id"])
    op.create_index("ix_events_item_id", "events", ["item_id"])

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(128), primary_key=True),
        sa.Column("value_json", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("app_settings")
    op.drop_table("events")
    op.drop_table("used_ids")
    op.drop_table("like_targets")
    op.drop_table("metric_snapshots")
    op.drop_table("authors")
    op.drop_table("item_variants")
    op.drop_table("items")
    op.drop_table("batches")
