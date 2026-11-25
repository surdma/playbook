"""Derive author intel, thread intel, draft variants, and growth scores on read."""

from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from src.collectors.base import clean_tweet_text, compute_age_minutes
from src.config import Settings, get_settings
from src.db.models import AuthorORM, ItemORM
from src.domain.constants import COHORT_MAP, SOURCE_LABELS
from src.domain.schemas import (
    AuthorIntelDTO,
    DraftVariantDTO,
    EnrichedItemDTO,
    ItemKind,
    ItemStatus,
    SourceTweetDTO,
)
from src.repositories.authors import AuthorRepository
from src.repositories.metrics import MetricSnapshotRepository
from src.services.drafting import build_intent_link
from src.services.scoring import (
    compute_growth_priority,
    compute_send_gaps,
    compute_thread_intel,
    parse_age_note_metrics,
)


@lru_cache(maxsize=4)
def load_seed_accounts(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def resolve_cohort(
    handle: str,
    feed_source: str | None,
    seeds: dict[str, Any],
) -> tuple[str, bool]:
    hl = handle.lower().lstrip("@")
    cohort: str | None = None
    for key, label in COHORT_MAP:
        if any(str(h).lower() == hl for h in seeds.get(key, [])):
            cohort = label
            break
    if not cohort:
        cohort = SOURCE_LABELS.get(feed_source or "", "Discovered Account")
    prior = any(str(h).lower() == hl for h in seeds.get("used_in_queues_nov10_21", []))
    return cohort, prior


def enrich_items(
    session: Session,
    items: list[ItemORM],
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> list[EnrichedItemDTO]:
    """Enrich DB items with derived scores from latest metric snapshots and author intel."""
    cfg = settings or get_settings()
    seeds = load_seed_accounts(cfg.seed_accounts_path)

    handles = [i.author_handle for i in items if i.author_handle]
    tweet_ids = [i.tweet_id for i in items if i.tweet_id]

    authors_by_handle: dict[str, AuthorORM] = AuthorRepository(session).get_many(handles)
    metrics_by_tid = MetricSnapshotRepository(session).merged_latest_for_tweets(tweet_ids)

    enriched_list: list[EnrichedItemDTO] = []
    handle_counts: dict[str, int] = {}

    for item in items:
        h_clean = (item.author_handle or "surdma").lstrip("@")
        h_key = h_clean.lower()
        if h_key:
            handle_counts[h_key] = handle_counts.get(h_key, 0) + 1

        author = authors_by_handle.get(h_key)
        variants = [
            DraftVariantDTO(
                label=v.label,
                angle=v.angle,
                text=v.text,
                tap_link=v.tap_link,
            )
            for v in sorted(item.variants, key=lambda row: row.idx)
        ]
        if not variants and item.text.strip():
            try:
                link = build_intent_link(
                    item.kind, text=item.text, tweet_id=item.tweet_id, thread_url=item.thread_url
                )
            except Exception:
                link = item.tap_link
            variants = [
                DraftVariantDTO(
                    label="Option 1",
                    angle="Raw Field Notes",
                    text=item.text,
                    tap_link=link,
                )
            ]

        if item.kind == "original" and not item.tweet_id:
            dto = EnrichedItemDTO(
                id=item.id,
                batch_id=item.batch_id,
                n=item.n,
                kind=item.kind,  # type: ignore[arg-type]
                section=item.section,
                send_at=item.send_at,
                tweet_id=None,
                thread_url=item.thread_url,
                author_handle="surdma",
                author_followers=item.author_followers,
                posted_at_lagos=item.posted_at_lagos,
                posted_at_utc=item.posted_at_utc,
                age_when_found_min=item.age_when_found_min,
                age_note=item.age_note,
                flag_over_45=False,
                context=item.context,
                text=item.text,
                item_status=item.item_status,  # type: ignore[arg-type]
                tap_link=item.tap_link,
                verified_on_x=item.verified_on_x,
                verified_url=item.verified_url,
                author_intel=AuthorIntelDTO(
                    display_name="surdma",
                    handle="surdma",
                    cohort="Your Account",
                    feed_source="original",
                    prior_engaged=True,
                    followers=item.author_followers,
                ),
                source_tweet=None,
                thread_intel=None,
                draft_variants=variants,
                growth=None,
            )
            enriched_list.append(dto)
            continue

        feed_source = author.feed_source if author else None
        cohort, prior_seed = resolve_cohort(h_clean, feed_source, seeds)
        if author and author.cohort:
            cohort = author.cohort
        prior = prior_seed or bool(author and author.prior_engaged)
        display_name = (author.display_name if author and author.display_name else h_clean)
        followers = item.author_followers if item.author_followers is not None else (
            author.followers if author else None
        )

        snap = metrics_by_tid.get(item.tweet_id or "") or {}
        note_views, note_replies = parse_age_note_metrics(item.age_note or item.context)

        raw_views = snap.get("views")
        raw_likes = snap.get("likes")
        raw_replies = snap.get("replies")
        raw_retweets = snap.get("retweets")

        views_num: int | None = raw_views if isinstance(raw_views, int) else note_views
        likes_num: int | None = raw_likes if isinstance(raw_likes, int) else None
        replies_num: int | None = raw_replies if isinstance(raw_replies, int) else note_replies
        retweets_num: int | None = raw_retweets if isinstance(raw_retweets, int) else None
        captured_at = snap.get("captured_at")
        synced_at_utc = captured_at.isoformat() if isinstance(captured_at, datetime) else None

        age_min = compute_age_minutes(
            posted_at_utc=item.posted_at_utc,
            tweet_id=item.tweet_id,
            fallback_age_min=item.age_when_found_min,
            now=now,
        )
        flag_over_45 = bool(age_min is not None and age_min > 45)

        thread_intel = compute_thread_intel(
            views_num=views_num,
            likes_num=likes_num,
            replies_num=replies_num,
            retweets_num=retweets_num,
            age_min=age_min,
            age_when_found_min=item.age_when_found_min,
            synced_at_utc=synced_at_utc,
            age_note=item.age_note,
            flag_over_45=flag_over_45,
        )

        kind_val: ItemKind = item.kind  # type: ignore[assignment]
        status_val: ItemStatus = item.item_status  # type: ignore[assignment]

        dto = EnrichedItemDTO(
            id=item.id,
            batch_id=item.batch_id,
            n=item.n,
            kind=kind_val,
            section=item.section,
            send_at=item.send_at,
            tweet_id=item.tweet_id,
            thread_url=item.thread_url,
            author_handle=h_clean,
            author_followers=followers,
            posted_at_lagos=item.posted_at_lagos,
            posted_at_utc=item.posted_at_utc,
            age_when_found_min=item.age_when_found_min,
            age_note=item.age_note,
            flag_over_45=flag_over_45,
            context=item.context,
            text=item.text,
            item_status=status_val,
            tap_link=item.tap_link,
            verified_on_x=item.verified_on_x,
            verified_url=item.verified_url,
            author_intel=AuthorIntelDTO(
                display_name=display_name,
                handle=h_clean,
                cohort=cohort,
                feed_source=feed_source,
                prior_engaged=prior,
                followers=followers,
            ),
            source_tweet=SourceTweetDTO(
                text=clean_tweet_text(item.source_text),
                posted_at_lagos=item.posted_at_lagos,
                posted_at_utc=item.posted_at_utc,
                url=item.thread_url,
            ),
            thread_intel=thread_intel,
            draft_variants=variants,
            growth=None,
        )
        enriched_list.append(dto)

    # Batch-aware growth priority (send gaps + repeat-author checks)
    gaps = compute_send_gaps([(dto.id, dto.send_at) for dto in enriched_list])
    for dto in enriched_list:
        h_key = dto.author_handle.lstrip("@").lower()
        dto.growth = compute_growth_priority(
            thread_intel=dto.thread_intel,
            handle=h_key,
            followers=dto.author_followers or dto.author_intel.followers,
            prior_engaged=dto.author_intel.prior_engaged,
            cohort=dto.author_intel.cohort,
            has_angle_text=bool(dto.context or dto.text),
            handle_count_in_batch=handle_counts.get(h_key, 0),
            gap_minutes=gaps.get(dto.id),
        )

    return enriched_list
