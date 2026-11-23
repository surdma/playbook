"""X API v2 read-only candidate collector sharing collectors.base utilities."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from src.collectors.base import compute_age_minutes
from src.domain.exceptions import InvalidActionError


def collect_api_candidates(
    *,
    query: str = "(backend OR nestjs OR typescript OR ai agents) -is:retweet -is:reply lang:en",
    max_results: int = 20,
    bearer_token: str | None = None,
) -> dict[str, Any]:
    """Fetch recent candidates from X API v2 recent search (read-only)."""
    token = bearer_token or os.environ.get("X_BEARER_TOKEN") or os.environ.get("AURAVIBE_X_BEARER_TOKEN")
    if not token:
        raise InvalidActionError("X_BEARER_TOKEN (or AURAVIBE_X_BEARER_TOKEN) is required for API collection")

    params = urllib.parse.urlencode(
        {
            "query": query,
            "max_results": max(10, min(100, max_results)),
            "tweet.fields": "created_at,public_metrics,author_id",
            "expansions": "author_id",
            "user.fields": "username,name,public_metrics",
        }
    )
    req = urllib.request.Request(
        f"https://api.x.com/2/tweets/search/recent?{params}",
        headers={"Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    users = {u["id"]: u for u in (payload.get("includes") or {}).get("users") or []}
    now = datetime.now(timezone.utc)
    candidates: list[dict[str, Any]] = []
    for t in payload.get("data") or []:
        tid = str(t["id"])
        u = users.get(t.get("author_id"), {})
        handle = str(u.get("username") or "")
        pm = t.get("public_metrics") or {}
        um = u.get("public_metrics") or {}
        candidates.append(
            {
                "tweet_id": tid,
                "url": f"https://x.com/{handle}/status/{tid}" if handle else None,
                "handle": handle,
                "display_name": u.get("name") or handle,
                "followers": um.get("followers_count"),
                "created_at": t.get("created_at"),
                "age_min": compute_age_minutes(t.get("created_at"), tid, now=now),
                "text": t.get("text"),
                "impressions": pm.get("impression_count"),
                "likes": pm.get("like_count"),
                "replies": pm.get("reply_count"),
                "retweets": pm.get("retweet_count"),
                "source": "api",
            }
        )
    return {
        "scouted_at_utc": now.isoformat(),
        "source": "api",
        "candidates": candidates,
    }
