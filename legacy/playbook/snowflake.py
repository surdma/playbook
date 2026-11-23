#!/usr/bin/env python3
"""Convert an X snowflake tweet ID to posted time.

Formula: milliseconds = (id >> 22) + 1288834974657
The constant is Twitter's epoch (2010-11-04T01:42:54.657Z).

Default timezone for AuraVibe reports is Africa/Lagos (WAT, UTC+1).
A timestamp that already carries a Z or an offset is UTC (or that offset)
and must be converted before it is reported as Lagos time.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone


TWITTER_EPOCH_MS = 1288834974657
LAGOS = timezone(timedelta(hours=1))


def id_to_datetime(tweet_id: int | str, tz=LAGOS) -> datetime:
    ts_ms = (int(tweet_id) >> 22) + TWITTER_EPOCH_MS
    return datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).astimezone(tz)


def age_minutes(tweet_id: int | str, now: datetime | None = None) -> int:
    posted = id_to_datetime(tweet_id, tz=timezone.utc)
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return int((now - posted).total_seconds() // 60)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tweet_id")
    args = p.parse_args()
    lagos = id_to_datetime(args.tweet_id, LAGOS)
    utc = id_to_datetime(args.tweet_id, timezone.utc)
    print(f"Lagos (WAT): {lagos.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"UTC:         {utc.strftime('%Y-%m-%d %H:%M:%S')}Z")
    print(f"age_min:     {age_minutes(args.tweet_id)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
