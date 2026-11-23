"""Unit and golden-parity tests for quality scoring, growth priority, and candidate filtering."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from src.config import REPO_ROOT
from src.services.scoring import (
    compute_growth_priority,
    compute_send_gaps,
    compute_thread_intel,
    score_candidate_row,
)


def test_growth_priority_prime_signal() -> None:
    ti = compute_thread_intel(
        views_num=14_000,
        likes_num=180,
        replies_num=5,
        retweets_num=22,
        age_min=4,
    )
    g = compute_growth_priority(
        thread_intel=ti,
        handle="cointelegraph",
        followers=120_000,
        prior_engaged=True,
        cohort="Crypto / Web3 Media",
        has_angle_text=True,
        handle_count_in_batch=1,
        gap_minutes=14,
    )
    assert g is not None
    assert g.score >= 80
    assert g.grade == "Prime Signal"
    assert g.risk == 0
    assert g.bot_safety == "Human spacing OK"


def test_growth_priority_penalizes_bot_patterns_and_staleness() -> None:
    ti = compute_thread_intel(
        views_num=None,
        likes_num=2,
        replies_num=90,
        retweets_num=0,
        age_min=110,
    )
    g = compute_growth_priority(
        thread_intel=ti,
        handle="repeat_handle",
        followers=50_000,
        prior_engaged=False,
        cohort="Discovered Account",
        has_angle_text=True,
        handle_count_in_batch=2,
        gap_minutes=4,
    )
    assert g is not None
    assert g.grade == "Low / Risky"
    assert g.bot_safety == "Repeat author: vary targets"
    assert any("stale" in f for f in g.risk_flags)
    assert any("crowded" in f for f in g.risk_flags)
    assert "author repeated in batch" in g.risk_flags
    assert "4m send gap" in g.risk_flags
    assert "low engagement" in g.risk_flags
    assert "views unknown" in g.risk_flags


def test_send_gaps_calculation() -> None:
    gaps = compute_send_gaps([(1, "11:40"), (2, "11:48"), (3, "12:00"), (4, None)])
    assert gaps[1] is None
    assert gaps[2] == 8
    assert gaps[3] == 12
    assert 4 not in gaps


def test_candidate_filter_rules() -> None:
    now = datetime(2026, 11, 23, 12, 0, 0, tzinfo=timezone.utc)
    ok, reason, score, _ = score_candidate_row(
        {
            "tweet_id": "111",
            "handle": "dev_builder",
            "text": "Shipping an agent router in Python today",
            "created_at": "2026-11-23T11:50:00Z",
            "followers": 15000,
            "impressions": 6000,
            "likes": 45,
            "replies": 6,
        },
        now=now,
        used_ids={"999"},
    )
    assert ok is True
    assert reason == "ok"
    assert score > 60

    ok_used, reason_used, _, _ = score_candidate_row(
        {"tweet_id": "999", "handle": "a", "text": "hello"}, now=now, used_ids={"999"}
    )
    assert ok_used is False
    assert "already-used" in reason_used

    ok_avoid, reason_avoid, _, _ = score_candidate_row(
        {"tweet_id": "222", "handle": "a", "text": "drop your project for airdrop 100x"},
        now=now,
        used_ids=set(),
    )
    assert ok_avoid is False
    assert "avoid-list" in reason_avoid


def test_golden_parity_against_legacy_server_on_2026_11_23_batch() -> None:
    """Assert exact scoring parity between new scoring.py and legacy dashboard/server.py."""
    legacy_base = REPO_ROOT / "legacy" if (REPO_ROOT / "legacy" / "auravibe").exists() else REPO_ROOT
    queue_file = legacy_base / "auravibe" / "postqueue_2026-11-23_ondemand.json"
    if not queue_file.exists():
        return

    if str(legacy_base) not in sys.path:
        sys.path.insert(0, str(legacy_base))
    from dashboard import server as legacy_server

    raw = json.loads(queue_file.read_text(encoding="utf-8"))
    cands, threads, seeds, live_cache = legacy_server._load_enrichment_sources()
    legacy_items = [
        legacy_server._enrich_item(i, cands, threads, seeds, live_cache) for i in raw["queue"]
    ]
    legacy_server._apply_growth_priority(legacy_items)

    # Compute handle counts & gaps identically
    handles: dict[str, int] = {}
    for li in legacy_items:
        h = str((li.get("author_intel") or {}).get("handle") or li.get("handle") or "").lstrip("@").lower()
        if h:
            handles[h] = handles.get(h, 0) + 1
    gaps = compute_send_gaps([(idx, li.get("send_at")) for idx, li in enumerate(legacy_items)])

    for idx, li in enumerate(legacy_items):
        ti_old = li.get("thread_intel")
        if not ti_old:
            assert li.get("growth") is None
            continue
        ti_new = compute_thread_intel(
            views_num=ti_old["views_num"],
            likes_num=ti_old["likes_num"],
            replies_num=ti_old["replies_num"],
            retweets_num=ti_old["retweets_num"],
            age_min=ti_old["age_min"],
            age_when_found_min=ti_old["age_when_found_min"],
            synced_at_utc=ti_old["synced_at_utc"],
            age_note=li.get("age_note"),
            flag_over_45=bool(li.get("flag_over_45")),
        )
        assert ti_new.quality_score == ti_old["quality_score"]
        assert ti_new.grade == ti_old["grade"]
        assert ti_new.freshness_score == ti_old["freshness_score"]
        assert ti_new.openness_score == ti_old["openness_score"]
        assert ti_new.traction_score == ti_old["traction_score"]

        ai = li.get("author_intel") or {}
        h = str(ai.get("handle") or li.get("handle") or "").lstrip("@").lower()
        g_new = compute_growth_priority(
            thread_intel=ti_new,
            handle=h,
            followers=li.get("followers") or ai.get("followers"),
            prior_engaged=bool(ai.get("prior_engaged")),
            cohort=ai.get("cohort"),
            has_angle_text=bool(li.get("context") or li.get("text")),
            handle_count_in_batch=handles.get(h, 0),
            gap_minutes=gaps.get(idx),
        )
        g_old = li["growth"]
        assert g_new is not None
        assert g_new.score == g_old["score"]
        assert g_new.grade == g_old["grade"]
        assert g_new.risk == g_old["risk"]
        assert g_new.risk_flags == g_old["risk_flags"]
        assert g_new.bot_safety == g_old["bot_safety"]
        assert g_new.components.model_dump() == g_old["components"]
