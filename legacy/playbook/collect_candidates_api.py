#!/usr/bin/env python3
"""Collect AuraVibe candidate posts via the official X API v2.

Auth: set X_BEARER_TOKEN in the environment (app-only Bearer). For the
home timeline endpoint you also need a user-context token in
X_USER_ACCESS_TOKEN (OAuth 2.0 PKCE or OAuth 1.0a). Never put tokens in
this file, in chat, or in the playbook.

This script is read-only. It does not post, like, follow, or DM.

Endpoints used:
  GET /2/tweets/search/recent
  GET /2/users/by?usernames=
  GET /2/users/:id/tweets
  GET /2/users/:id/timelines/reverse_chronological  (user token, optional)
  GET /2/users/:id/mentions                         (user token, optional)
  GET /2/tweets/search/recent?query=conversation_id:...
  GET /2/trends/by/woeid/:woeid                     (if your project has it)
  GET /2/tweets/:id and GET /2/tweets?ids=

On 429, wait until x-rate-limit-reset and retry once. On 400, fix the
query (do not retry unchanged). min_faves: and min_retweets: are WEB
operators and will 400 on the API; use min_likes: and min_reposts:.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError


API = "https://api.x.com/2"
LAGOS = timezone(timedelta(hours=1))
TWEET_FIELDS = "created_at,public_metrics,author_id,lang,conversation_id,referenced_tweets,text"
USER_FIELDS = "username,name,description,public_metrics,verified,location,created_at"
EXPANSIONS = "author_id,referenced_tweets.id,referenced_tweets.id.author_id"


def bearer() -> str:
    token = os.environ.get("X_BEARER_TOKEN", "").strip()
    if not token:
        sys.exit("Set X_BEARER_TOKEN in the environment. Do not paste it into files or chat.")
    return token


def user_token() -> str | None:
    tok = os.environ.get("X_USER_ACCESS_TOKEN", "").strip()
    return tok or None


def api_get(path: str, params: dict[str, Any], token: str, retries: int = 1) -> dict[str, Any]:
    url = f"{API}{path}"
    if params:
        url = url + "?" + urlencode(params, doseq=True, safe=":$")
    req = Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "AuraVibeCollector/1.0"})
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except HTTPError as exc:
        body = exc.read().decode(errors="replace")
        if exc.code == 429 and retries:
            reset = exc.headers.get("x-rate-limit-reset")
            wait = 60
            if reset:
                wait = max(1, int(reset) - int(time.time()) + 1)
            print(f"429 on {path}, waiting {wait}s", file=sys.stderr)
            time.sleep(wait)
            return api_get(path, params, token, retries=retries - 1)
        raise SystemExit(f"HTTP {exc.code} on {path}: {body[:500]}")


def users_by_usernames(names: list[str], token: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i in range(0, len(names), 100):
        chunk = names[i : i + 100]
        data = api_get(
            "/users/by",
            {
                "usernames": ",".join(chunk),
                "user.fields": USER_FIELDS,
            },
            token,
        )
        for u in data.get("data") or []:
            out[u["username"].lower()] = u
        for err in data.get("errors") or []:
            print(f"user lookup issue: {err}", file=sys.stderr)
    return out


def search_recent(query: str, token: str, start_time: str | None, max_results: int = 25, sort_order: str = "recency") -> dict[str, Any]:
    params = {
        "query": query,
        "max_results": str(min(max(10, max_results), 100)),
        "tweet.fields": TWEET_FIELDS,
        "user.fields": USER_FIELDS,
        "expansions": EXPANSIONS,
        "sort_order": sort_order,
    }
    if start_time:
        params["start_time"] = start_time
    return api_get("/tweets/search/recent", params, token)


def user_tweets(user_id: str, token: str, max_results: int = 10, exclude: str = "retweets,replies") -> dict[str, Any]:
    params = {
        "max_results": str(min(max(5, max_results), 100)),
        "tweet.fields": TWEET_FIELDS,
        "user.fields": USER_FIELDS,
        "expansions": EXPANSIONS,
        "exclude": exclude,
    }
    return api_get(f"/users/{user_id}/tweets", params, token)


def conversation(conversation_id: str, token: str, max_results: int = 25) -> dict[str, Any]:
    return search_recent(
        f"conversation_id:{conversation_id} -from:surdma",
        token,
        start_time=None,
        max_results=max_results,
        sort_order="relevancy",
    )


def flatten(payload: dict[str, Any], source: str, query: str | None = None) -> list[dict[str, Any]]:
    users = {u["id"]: u for u in (payload.get("includes") or {}).get("users") or []}
    ref_posts = {t["id"]: t for t in (payload.get("includes") or {}).get("tweets") or []}
    rows = []
    for t in payload.get("data") or []:
        author = users.get(t.get("author_id"), {})
        metrics = t.get("public_metrics") or {}
        um = (author.get("public_metrics") or {})
        rows.append(
            {
                "tweet_id": t["id"],
                "text": t.get("text"),
                "created_at": t.get("created_at"),
                "conversation_id": t.get("conversation_id"),
                "lang": t.get("lang"),
                "author_id": t.get("author_id"),
                "handle": author.get("username"),
                "name": author.get("name"),
                "followers": um.get("followers_count"),
                "verified": author.get("verified"),
                "location": author.get("location"),
                "likes": metrics.get("like_count"),
                "replies": metrics.get("reply_count"),
                "reposts": metrics.get("retweet_count"),
                "quotes": metrics.get("quote_count"),
                "bookmarks": metrics.get("bookmark_count"),
                "impressions": metrics.get("impression_count"),
                "url": f"https://x.com/{author.get('username', 'i')}/status/{t['id']}",
                "referenced": t.get("referenced_tweets"),
                "referenced_text": [
                    ref_posts[r["id"]].get("text")
                    for r in (t.get("referenced_tweets") or [])
                    if r.get("id") in ref_posts
                ],
                "source": source,
                "query": query,
            }
        )
    return rows


def iso_hours_ago(hours: float) -> str:
    t = datetime.now(timezone.utc) - timedelta(hours=hours)
    return t.replace(microsecond=0).isoformat().replace("+00:00", "Z")


DEFAULT_QUERIES = {
    "backend": '("backend" OR "system design" OR nestjs OR "idempotent" OR webhook OR postgres) lang:en -is:retweet -is:reply',
    "ai": '("vibe coding" OR "agentic" OR "coding agent" OR cursor OR claude OR "gpt") lang:en -is:retweet -is:reply',
    "crypto": '(bitcoin OR btc OR ethereum OR defi OR "btc etf") lang:en -is:retweet -is:reply',
    "web3": '(web3 OR "smart contract" OR solana OR "on-chain") lang:en -is:retweet -is:reply',
    "naija_tech": "(Nigeria OR Nigerian OR Lagos OR Naija) (tech OR developer OR fintech OR backend OR AI OR crypto) lang:en -is:retweet -is:reply",
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--section", choices=list(DEFAULT_QUERIES) + ["all"], default="all")
    p.add_argument("--hours", type=float, default=1.5, help="start_time window in hours")
    p.add_argument("--accounts", type=Path, help="JSON list or {section:[handles]} seed file")
    p.add_argument("--out", type=Path, default=Path("candidates.json"))
    p.add_argument("--max-results", type=int, default=25)
    args = p.parse_args()
    token = bearer()
    start = iso_hours_ago(args.hours)
    rows: list[dict[str, Any]] = []

    sections = list(DEFAULT_QUERIES) if args.section == "all" else [args.section]

    if args.accounts and args.accounts.exists():
        seeds = json.loads(args.accounts.read_text())
        handles: list[str] = []
        if isinstance(seeds, list):
            handles = [h.lstrip("@") for h in seeds]
        elif isinstance(seeds, dict):
            for key in sections + ["all", "core"]:
                for h in seeds.get(key, []) if isinstance(seeds.get(key), list) else []:
                    if isinstance(h, str):
                        handles.append(h.lstrip("@"))
                    elif isinstance(h, dict) and h.get("handle"):
                        handles.append(h["handle"].lstrip("@"))
        users = users_by_usernames(sorted(set(handles)), token)
        for uname, u in users.items():
            payload = user_tweets(u["id"], token, max_results=5)
            rows.extend(flatten(payload, source="timeline_or_seed", query=f"from:{uname}"))
            time.sleep(0.4)

    for section in sections:
        q = DEFAULT_QUERIES[section]
        payload = search_recent(q, token, start_time=start, max_results=args.max_results)
        rows.extend(flatten(payload, source=f"search:{section}", query=q))
        time.sleep(0.4)

    # dedupe by tweet_id, keep first (seed/timeline preferred if collected first)
    seen: set[str] = set()
    uniq = []
    for row in rows:
        tid = row["tweet_id"]
        if tid in seen:
            continue
        seen.add(tid)
        uniq.append(row)

    args.out.write_text(json.dumps({"collected_at": datetime.now(LAGOS).isoformat(), "count": len(uniq), "candidates": uniq}, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {len(uniq)} candidates to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
