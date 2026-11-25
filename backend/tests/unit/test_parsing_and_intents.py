"""Unit tests for snowflake timestamps, metric parsing, and intent link encoding."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.collectors.base import (
    clean_tweet_text,
    compute_age_minutes,
    extract_display_name,
    format_compact_num,
    parse_metric_num,
    snowflake_to_utc,
)
from src.domain.exceptions import InvalidActionError
from src.services.drafting import build_intent_link, normalize_draft_variants


def test_snowflake_to_utc_and_age() -> None:
    dt = snowflake_to_utc("2124806688947781738")
    assert dt is not None
    assert dt.tzinfo == timezone.utc
    assert dt.year == 2026
    now = datetime(2026, 11, 23, 10, 21, 6, tzinfo=timezone.utc)
    age = compute_age_minutes(posted_at_utc="2026-11-23T10:06:06Z", now=now)
    assert age == 15


def test_parse_metric_num_variants() -> None:
    assert parse_metric_num(42) == 42
    assert parse_metric_num("1,234") == 1234
    assert parse_metric_num("12.4K") == 12400
    assert parse_metric_num("1.5M") == 1500000
    assert parse_metric_num("16\n17") == 17
    assert parse_metric_num("") is None
    assert parse_metric_num("not-a-number") is None
    assert format_compact_num(12400) == "12.4K"
    assert format_compact_num(1000) == "1K"
    assert format_compact_num(None) == "—"


def test_extract_display_name_and_clean_text() -> None:
    assert extract_display_name("Pieter Levels @levelsio · 15m", "levelsio") == "Pieter Levels"
    assert extract_display_name(None, "levelsio") == "levelsio"
    cleaned = clean_tweet_text("Check out\n@surdma\n's repo at https://\nexample.com")
    assert cleaned == "Check out @surdma's repo at https://example.com"


def test_build_intent_links() -> None:
    r = build_intent_link("reply", text="hello world!", tweet_id="12345")
    assert r == "https://x.com/intent/post?in_reply_to=12345&text=hello%20world%21"

    q = build_intent_link("quote", text="solid take", thread_url="https://x.com/a/status/1")
    assert q == "https://x.com/intent/post?text=solid%20take%20https%3A%2F%2Fx.com%2Fa%2Fstatus%2F1"

    o = build_intent_link("original", text="shipping today")
    assert o == "https://x.com/intent/post?text=shipping%20today"

    like = build_intent_link("like", tweet_id="999")
    assert like == "https://x.com/intent/like?tweet_id=999"

    with pytest.raises(InvalidActionError):
        build_intent_link("reply", text="missing id")


def test_normalize_draft_variants_caps_at_three() -> None:
    variants = normalize_draft_variants(
        raw_variants=["v1", "v2", "v3", "v4"],
        item_type="reply",
        base_text="fallback",
        tweet_id="123",
        thread_url=None,
    )
    assert len(variants) == 3
    assert variants[0].angle == "Raw Field Notes"
    assert variants[1].label == "Option 2"
