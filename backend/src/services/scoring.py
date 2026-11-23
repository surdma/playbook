"""Single source of truth for AuraVibe quality scoring, growth priority, and candidate filtering."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from src.collectors.base import compute_age_minutes, format_compact_num, parse_metric_num
from src.domain.constants import (
    AVOID_PATTERNS,
    CROSSOVER_PATTERNS,
    DEFAULT_MIN_FOLLOWERS,
    WEEKDAY_AGE_CAP_MIN,
    WEEKEND_AGE_CAP_MIN,
)
from src.domain.schemas import (
    GradeTone,
    GrowthComponentsDTO,
    GrowthPriorityDTO,
    ThreadIntelDTO,
)


def parse_send_minutes(value: Any) -> int | None:
    """Parse an HH:MM send slot into minutes since midnight."""
    m = re.match(r"^\s*(\d{1,2}):(\d{2})", str(value or ""))
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def parse_age_note_metrics(age_note: str | None) -> tuple[int | None, int | None]:
    if not age_note:
        return None, None
    views = None
    replies = None
    mv = re.search(r"(\d+(?:\.\d+)?[KMB]?)\s+views", age_note, flags=re.I)
    if mv:
        views = parse_metric_num(mv.group(1))
    mr = re.search(r"(\d+(?:\.\d+)?[KMB]?)\s+repl(?:y|ies)", age_note, flags=re.I)
    if mr:
        replies = parse_metric_num(mr.group(1))
    return views, replies


def compute_thread_intel(
    *,
    views_num: int | None,
    likes_num: int | None,
    replies_num: int | None,
    retweets_num: int | None,
    age_min: int | None,
    age_when_found_min: int | None = None,
    synced_at_utc: str | None = None,
    age_note: str | None = None,
    flag_over_45: bool = False,
) -> ThreadIntelDTO:
    """Compute quality sub-scores, velocity, saturation, and verdict for a thread."""
    is_over_45 = flag_over_45 or (age_min is not None and age_min > 45)

    if age_min is None:
        freshness_score = 65
    elif age_min <= 10:
        freshness_score = 96
    elif age_min <= 20:
        freshness_score = 86
    elif age_min <= 35:
        freshness_score = 72
    elif age_min <= 45:
        freshness_score = 54
    else:
        freshness_score = 28

    if replies_num is None:
        openness_score = 75
    elif replies_num <= 8:
        openness_score = 95
    elif replies_num <= 20:
        openness_score = 84
    elif replies_num <= 40:
        openness_score = 66
    else:
        openness_score = 38

    v = views_num or 0
    l_cnt = likes_num or 0
    if v >= 10_000 or l_cnt >= 60:
        traction_score = 92
    elif v >= 3_000 or l_cnt >= 20:
        traction_score = 78
    elif v >= 1_000 or l_cnt >= 8:
        traction_score = 64
    elif age_min is not None and age_min <= 5:
        traction_score = 70
    else:
        traction_score = 45

    quality_score = int(round(freshness_score * 0.40 + openness_score * 0.35 + traction_score * 0.25))
    if is_over_45:
        quality_score = min(quality_score, 58)

    grade: str
    grade_tone: GradeTone
    if quality_score >= 82:
        grade, grade_tone = "Prime Window", "prime"
    elif quality_score >= 68:
        grade, grade_tone = "Strong", "strong"
    elif quality_score >= 52:
        grade, grade_tone = "Moderate", "moderate"
    else:
        grade, grade_tone = "Stale / Risky", "stale"

    verdict_parts: list[str] = []
    if age_min is not None:
        if age_min <= 5:
            verdict_parts.append(f"Breaking ({age_min}m)")
        elif age_min <= 20:
            verdict_parts.append(f"Fresh ({age_min}m)")
        elif age_min <= 45:
            verdict_parts.append(f"Active ({age_min}m)")
        else:
            verdict_parts.append(f"Aging ({age_min}m)")
    if replies_num is not None:
        if replies_num <= 12:
            verdict_parts.append(f"wide-open thread ({replies_num} replies)")
        elif replies_num <= 35:
            verdict_parts.append(f"active discussion ({replies_num} replies)")
        else:
            verdict_parts.append(f"crowded thread ({replies_num} replies)")
    if views_num is not None and views_num >= 1_000:
        verdict_parts.append(f"{format_compact_num(views_num)} views")
    verdict = " · ".join(verdict_parts) if verdict_parts else (age_note or "In-niche target")

    views_per_min: int | None = None
    if views_num is not None and age_min is not None and age_min > 0:
        views_per_min = int(round(views_num / max(age_min, 1)))

    engagement_rate: float | None = None
    if views_num and views_num > 0 and (likes_num is not None or replies_num is not None):
        eng_total = (likes_num or 0) + (replies_num or 0) + (retweets_num or 0)
        engagement_rate = round((eng_total / views_num) * 100, 2)

    if replies_num is None:
        saturation_label = "Unknown"
    elif replies_num <= 12:
        saturation_label = "Wide Open"
    elif replies_num <= 35:
        saturation_label = "Active"
    else:
        saturation_label = "Crowded"

    if age_min is None:
        freshness_label = "Unknown"
    elif age_min <= 5:
        freshness_label = "Breaking"
    elif age_min <= 20:
        freshness_label = "Prime"
    elif age_min <= 45:
        freshness_label = "Active"
    else:
        freshness_label = "Stale"

    return ThreadIntelDTO(
        views=format_compact_num(views_num),
        views_num=views_num,
        likes=format_compact_num(likes_num),
        likes_num=likes_num,
        replies=format_compact_num(replies_num),
        replies_num=replies_num,
        retweets=format_compact_num(retweets_num),
        retweets_num=retweets_num,
        age_min=age_min,
        age_when_found_min=age_when_found_min,
        synced_at_utc=synced_at_utc,
        views_per_min=format_compact_num(views_per_min) if views_per_min is not None else "—",
        views_per_min_num=views_per_min,
        engagement_rate=f"{engagement_rate:.1f}%" if engagement_rate is not None else "—",
        saturation_label=saturation_label,
        freshness_label=freshness_label,
        quality_score=quality_score,
        grade=grade,
        grade_tone=grade_tone,
        freshness_score=freshness_score,
        openness_score=openness_score,
        traction_score=traction_score,
        verdict=verdict,
    )


def growth_tier(score: int) -> tuple[str, GradeTone]:
    if score >= 80:
        return "Prime Signal", "prime"
    if score >= 66:
        return "Strong", "strong"
    if score >= 50:
        return "Moderate", "moderate"
    return "Low / Risky", "stale"


def compute_growth_priority(
    *,
    thread_intel: ThreadIntelDTO | None,
    handle: str,
    followers: int | None,
    prior_engaged: bool,
    cohort: str | None,
    has_angle_text: bool,
    handle_count_in_batch: int,
    gap_minutes: int | None,
) -> GrowthPriorityDTO | None:
    """Score how much a reply here can grow @surdma, net of anti-bot & staleness risk."""
    if thread_intel is None:
        return None

    views = thread_intel.views_num
    likes = thread_intel.likes_num or 0
    replies = thread_intel.replies_num
    age = thread_intel.age_min
    f_cnt = followers or 0

    # 1. Reach ceiling (0-30)
    if f_cnt >= 100_000:
        reach = 30
    elif f_cnt >= 50_000:
        reach = 26
    elif f_cnt >= 10_000:
        reach = 21
    elif f_cnt >= 3_000:
        reach = 16
    elif f_cnt >= 1_000:
        reach = 11
    elif f_cnt:
        reach = 7
    else:
        reach = 6
    if views:
        if views >= 100_000:
            reach += 4
        elif views >= 25_000:
            reach += 3
        elif views >= 8_000:
            reach += 2
        elif views >= 2_000:
            reach += 1
    reach = min(30, reach)

    # 2. Reply opportunity (0-25)
    if replies is None:
        opportunity = 17
    elif replies <= 5:
        opportunity = 25
    elif replies <= 12:
        opportunity = 22
    elif replies <= 25:
        opportunity = 16
    elif replies <= 50:
        opportunity = 9
    else:
        opportunity = 4
    if views and replies and (replies / views) > 0.02:
        opportunity -= 4
    opportunity = max(0, opportunity)

    # 3. Freshness (0-20)
    if age is None:
        fresh = 13
    elif age <= 5:
        fresh = 20
    elif age <= 10:
        fresh = 18
    elif age <= 20:
        fresh = 15
    elif age <= 30:
        fresh = 11
    elif age <= 45:
        fresh = 7
    elif age <= 90:
        fresh = 3
    else:
        fresh = 0

    # 4. Momentum (0-15)
    vpm = thread_intel.views_per_min_num or 0
    if vpm >= 500:
        momentum = 15
    elif vpm >= 200:
        momentum = 13
    elif vpm >= 80:
        momentum = 10
    elif vpm >= 30:
        momentum = 7
    elif likes >= 20:
        momentum = 6
    elif likes >= 5:
        momentum = 4
    else:
        momentum = 2
    if views and age and age <= 20 and (likes / views) >= 0.01:
        momentum = min(15, momentum + 2)

    # 5. Human fit (0-10)
    fit = 4
    if prior_engaged:
        fit += 3
    if cohort and cohort != "Unknown":
        fit += 1
    if has_angle_text:
        fit += 1
    if handle_count_in_batch > 1:
        fit -= 3
    fit = max(0, min(10, fit))

    base = reach + opportunity + fresh + momentum + fit

    # Risk penalties (anti-bot & staleness)
    risk = 0
    flags: list[str] = []
    if age is not None and age > 90:
        risk += 22
        flags.append(f"{age}m stale")
    elif age is not None and age > 45:
        risk += 10
        flags.append(f"{age}m old")
    if replies is not None and replies > 80:
        risk += 14
        flags.append(f"crowded {replies} replies")
    elif replies is not None and replies > 50:
        risk += 8
        flags.append(f"crowded {replies} replies")
    if handle_count_in_batch > 1:
        risk += 10
        flags.append("author repeated in batch")
    if gap_minutes is not None and gap_minutes < 10:
        risk += 8 if gap_minutes < 6 else 4
        flags.append(f"{gap_minutes}m send gap")
    if age is not None and age > 25 and likes < 5:
        risk += 6
        flags.append("low engagement")
    if not views:
        risk += 3
        flags.append("views unknown")

    score = max(0, min(100, int(round(base - risk))))
    grade, tone = growth_tier(score)

    if handle_count_in_batch > 1:
        bot_safety = "Repeat author: vary targets"
    elif gap_minutes is not None and gap_minutes < 10:
        bot_safety = f"Tight cadence ({gap_minutes}m)"
    else:
        bot_safety = "Human spacing OK"

    return GrowthPriorityDTO(
        score=score,
        grade=grade,
        tone=tone,
        base=int(round(base)),
        risk=risk,
        risk_flags=flags,
        bot_safety=bot_safety,
        components=GrowthComponentsDTO(
            reach=reach,
            opportunity=opportunity,
            freshness=fresh,
            momentum=momentum,
            fit=fit,
        ),
        why=f"Reach {reach} + Open {opportunity} + Fresh {fresh} + Momentum {momentum} + Fit {fit} - Risk {risk}",
    )


def compute_send_gaps(send_at_values: list[tuple[int, str | None]]) -> dict[int, int | None]:
    """Given (item_key, send_at) pairs, compute gap in minutes from previous scheduled item."""
    timed = sorted(
        ((key, mins) for key, raw in send_at_values if (mins := parse_send_minutes(raw)) is not None),
        key=lambda pair: pair[1],
    )
    prev: int | None = None
    gaps: dict[int, int | None] = {}
    for key, mins in timed:
        gaps[key] = None if prev is None else mins - prev
        prev = mins
    return gaps


def _hits_patterns(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(p, text, flags=re.I) for p in patterns)


def score_candidate_row(
    row: dict[str, Any],
    *,
    now: datetime,
    used_ids: set[str],
    weekend: bool = False,
    allow_crossover: bool = False,
    min_followers: int = DEFAULT_MIN_FOLLOWERS,
) -> tuple[bool, str, int, dict[str, Any]]:
    """Filter and score a raw scouted candidate before drafting, using the unified growth engine."""
    tid = str(row.get("tweet_id") or "")
    text = " ".join(filter(None, [str(row.get("text") or ""), str(row.get("handle") or "")]))
    out = dict(row)

    if tid and tid in used_ids:
        return False, "already-used id", 0, out
    if _hits_patterns(text, AVOID_PATTERNS):
        return False, "avoid-list (politics/religion/tragedy/pod/shill)", 0, out
    if not allow_crossover and _hits_patterns(text, CROSSOVER_PATTERNS):
        return False, "crossover (football/celebrity) off in niche mode", 0, out

    age = compute_age_minutes(
        posted_at_utc=row.get("created_at") or row.get("datetime"),
        tweet_id=tid or None,
        now=now,
    )
    out["age_min"] = age
    if age is None:
        return False, "no timestamp", 0, out

    cap = WEEKEND_AGE_CAP_MIN if weekend else WEEKDAY_AGE_CAP_MIN
    if age > cap:
        return False, f"too old ({age} min, cap {cap})", 0, out

    followers = parse_metric_num(row.get("followers")) or 0
    replies = parse_metric_num(row.get("replies"))
    likes = parse_metric_num(row.get("likes"))
    views = parse_metric_num(row.get("impressions") or row.get("views"))
    retweets = parse_metric_num(row.get("retweets"))

    if followers and followers < min_followers and (replies or 0) < 8:
        return False, f"below follower floor ({followers})", 0, out
    if age > 25 and (replies or 0) == 0 and (likes or 0) < 5:
        return False, "quiet thread", 0, out

    intel = compute_thread_intel(
        views_num=views,
        likes_num=likes,
        replies_num=replies,
        retweets_num=retweets,
        age_min=age,
        flag_over_45=age > 45,
    )
    growth = compute_growth_priority(
        thread_intel=intel,
        handle=str(row.get("handle") or ""),
        followers=followers or None,
        prior_engaged=bool(row.get("prior_engaged")),
        cohort=row.get("cohort"),
        has_angle_text=bool(row.get("text")),
        handle_count_in_batch=1,
        gap_minutes=None,
    )
    score = growth.score if growth else intel.quality_score
    out["flag_over_45"] = age > 45
    out["growth"] = growth.model_dump() if growth else None
    out["quality_score"] = intel.quality_score
    reason = "FLAG over 45 min" if age > 45 else "ok"
    return True, reason, score, out
