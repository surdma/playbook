#!/usr/bin/env python3
"""Filter and score AuraVibe candidates.

Apply freshness, size, avoid-list, used-id, and a simple numeric score.
This does not draft replies. A human or a later LLM pass still has to
read the post and its top replies before writing anything.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from snowflake import age_minutes as snowflake_age

LAGOS = timezone(timedelta(hours=1))

AVOID_PATTERNS = [
    r"\b(tinubu|obi|soludo|atiku|anambra election|pdp|apc)\b",
    r"\b(church|pastor|imam|sharia|bible verse)\b",
    r"\b(rip\b|condolence|passed away|boat mishap|killed|murder|rape|child.?abuse)\b",
    r"\b(follow\s*for\s*follow|follow\s*back|let'?s connect\s*[!.]|drop your (handle|project))\b",
    r"\b(airdrop|giveaway|whitelist|mint now|100x|gm web3 fam)\b",
]

# After 21 Nov 2026, default niche mode skips football/celebrity/gossip.
# Pass --allow-crossover to score those (only if the owner asked).
CROSSOVER_PATTERNS = [
    r"\b(premier league|epl|kick.?off|hat-?trick|goalkeeper)\b",
    r"\b(davido|burna|wizkid|rema|celeb)\b",
]


def parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def age_of(row: dict[str, Any], now: datetime) -> int | None:
    created = parse_iso(row.get("created_at"))
    if created is not None:
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return int((now - created).total_seconds() // 60)
    if row.get("tweet_id"):
        return snowflake_age(row["tweet_id"], now)
    return None


def hits(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text, flags=re.I) for p in patterns)


def score_row(
    row: dict[str, Any],
    now: datetime,
    used: set[str],
    weekend: bool,
    allow_crossover: bool,
    min_followers: int,
) -> tuple[bool, str, int, dict[str, Any]]:
    tid = str(row.get("tweet_id") or "")
    text = " ".join(filter(None, [row.get("text") or "", row.get("handle") or ""]))
    if tid and tid in used:
        return False, "already-used id", 0, row
    if hits(text, AVOID_PATTERNS):
        return False, "avoid-list (politics/religion/tragedy/pod/shill)", 0, row
    if not allow_crossover and hits(text, CROSSOVER_PATTERNS):
        return False, "crossover (football/celebrity) off in niche mode", 0, row
    age = age_of(row, now)
    row = dict(row)
    row["age_min"] = age
    if age is None:
        return False, "no timestamp", 0, row
    cap = 60 if weekend else 45
    if age > cap:
        return False, f"too old ({age} min, cap {cap})", 0, row
    followers = row.get("followers") or 0
    replies = row.get("replies") or 0
    likes = row.get("likes") or 0
    impressions = row.get("impressions") or 0
    # Tiny engagement-pod / brand-new accounts, unless already mid-size
    if followers and followers < min_followers and replies < 8:
        return False, f"below follower floor ({followers})", 0, row
    # Dead thread: old-ish and almost no conversation
    if age > 25 and replies == 0 and likes < 5:
        return False, "quiet thread", 0, row

    # Score: freshness, conversation, reach, size (diminishing)
    fresh = max(0, 40 - age)  # 0-40
    if weekend and 45 < age <= 60:
        fresh = 4  # still allowed, weakly
    convo = min(30, replies * 2 + (4 if replies >= 5 else 0))
    reach = min(20, (impressions or 0) / 20_000 + (likes or 0) / 20)
    size = 0
    if followers >= 50_000:
        size = 15 if age <= 30 else 8
    elif followers >= 3_000:
        size = 12
    elif followers >= 1_000:
        size = 8
    elif followers:
        size = 5
    # velocity: replies per minute, crude
    vel = min(15, int((replies / max(age, 1)) * 20))
    total = int(fresh + convo + reach + size + vel)
    reason = "ok"
    if age > 45:
        reason = "FLAG over 45 min"
        row["flag_over_45"] = True
    else:
        row["flag_over_45"] = False
    return True, reason, total, row


def load_used(path: Path | None) -> set[str]:
    if not path or not path.exists():
        return set()
    return {line.strip() for line in path.read_text().splitlines() if line.strip().isdigit()}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidates", type=Path)
    p.add_argument("--used-ids", type=Path)
    p.add_argument("--weekend", action="store_true")
    p.add_argument("--allow-crossover", action="store_true")
    p.add_argument("--min-followers", type=int, default=800)
    p.add_argument("--out", type=Path, default=Path("scored.json"))
    args = p.parse_args()
    blob = json.loads(args.candidates.read_text())
    now = datetime.now(timezone.utc)
    used = load_used(args.used_ids)
    kept, dropped = [], []
    for row in blob.get("candidates") or []:
        ok, reason, sc, row2 = score_row(
            row, now, used, args.weekend, args.allow_crossover, args.min_followers
        )
        row2["score"] = sc
        row2["filter_reason"] = reason
        (kept if ok else dropped).append(row2)
    kept.sort(key=lambda r: r["score"], reverse=True)
    args.out.write_text(
        json.dumps(
            {
                "scored_at": datetime.now(LAGOS).isoformat(),
                "kept": kept,
                "dropped": dropped,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
    print(f"kept {len(kept)}, dropped {len(dropped)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
