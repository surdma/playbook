#!/usr/bin/env python3
"""Collect AuraVibe candidate posts by driving x.com in Playwright.

This is the browser fallback when you do not have (or do not want to use)
an X API key. It is read-only: it does not click Post, Like, Repost, Follow
or DM. It writes a candidates JSON file you can score and draft from.

Login once, persist the session, reuse it:

  python collect_candidates_playwright.py --login
      # a window opens; log in yourself; press Enter in the terminal
      # session is saved to $X_STORAGE_STATE (default ./x_storage_state.json)

  python collect_candidates_playwright.py --out candidates.json

Keep x_storage_state.json private (it is a session cookie bundle). Never
commit it, never paste it into chat, never put it in the playbook.

X's DOM changes. If selectors break, update SELECTORS below. Pace requests
so the session looks like a person reading, not a scraper: random delays,
limited pages, no parallel login hammering.

Requires: pip install playwright && playwright install chromium
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus


LAGOS = timezone(timedelta(hours=1))
STATUS_RE = re.compile(r"/status/(\d{15,25})")

SELECTORS = {
    "tweet": 'article[data-testid="tweet"]',
    "tweet_text": '[data-testid="tweetText"]',
    "user_name": '[data-testid="User-Name"]',
    "time": "time",
    "reply": '[data-testid="reply"]',
    "like": '[data-testid="like"]',
    "retweet": '[data-testid="retweet"]',
    "analytics": '[data-testid="app-text-transition-container"]',
    "primary_column": '[data-testid="primaryColumn"]',
}


def storage_path() -> Path:
    return Path(os.environ.get("X_STORAGE_STATE", "x_storage_state.json"))


def pause(a: float = 1.2, b: float = 3.5) -> None:
    time.sleep(random.uniform(a, b))


def parse_count(label: str | None) -> int | None:
    if not label:
        return None
    # aria-labels look like "123 Replies", "1.2K Likes", "14,011 replies"
    m = re.search(r"([\d,.]+)\s*([KMB])?", label.replace(",", ""), flags=re.I)
    # better: find the first number token
    m = re.search(r"([\d]+(?:\.\d+)?)\s*([KMB])?", label.replace(",", ""), flags=re.I)
    if not m:
        if re.search(r"\breply\b|\breplies\b|\blike", label, re.I):
            return 0
        return None
    n = float(m.group(1))
    suf = (m.group(2) or "").upper()
    mult = {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}[suf]
    return int(n * mult)


def extract_handle(user_name_text: str, hrefs: list[str]) -> str | None:
    for href in hrefs:
        m = re.match(r"^/([A-Za-z0-9_]{1,15})$", href)
        if m and m.group(1).lower() not in {"home", "explore", "search", "notifications", "messages", "i", "compose"}:
            return m.group(1)
    m = re.search(r"@([A-Za-z0-9_]{1,15})", user_name_text or "")
    return m.group(1) if m else None


def extract_tweets(page, source: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    articles = page.locator(SELECTORS["tweet"])
    n = articles.count()
    for i in range(n):
        art = articles.nth(i)
        try:
            html_hrefs = art.locator("a[href*='/status/']").all()
            tweet_id = None
            url = None
            for a in html_hrefs:
                href = a.get_attribute("href") or ""
                m = STATUS_RE.search(href)
                if m:
                    tweet_id = m.group(1)
                    handle_guess = href.split("/status/")[0].strip("/").split("/")[-1]
                    url = f"https://x.com/{handle_guess}/status/{tweet_id}"
                    break
            if not tweet_id:
                continue
            text = ""
            tloc = art.locator(SELECTORS["tweet_text"])
            if tloc.count():
                text = tloc.nth(0).inner_text()
            user_text = ""
            uloc = art.locator(SELECTORS["user_name"])
            if uloc.count():
                user_text = uloc.nth(0).inner_text()
            hrefs = [a.get_attribute("href") or "" for a in art.locator("a[href^='/']").all()]
            handle = extract_handle(user_text, hrefs)
            created = None
            tmloc = art.locator(SELECTORS["time"])
            if tmloc.count():
                created = tmloc.nth(0).get_attribute("datetime")
            def metric(test_id: str) -> int | None:
                loc = art.locator(f'[data-testid="{test_id}"]')
                if not loc.count():
                    return None
                return parse_count(loc.nth(0).get_attribute("aria-label"))

            rows.append(
                {
                    "tweet_id": tweet_id,
                    "text": text,
                    "created_at": created,
                    "handle": handle,
                    "name": (user_text or "").split("\n")[0] if user_text else None,
                    "followers": None,  # not shown on the timeline card; enrich via profile or API
                    "likes": metric("like"),
                    "replies": metric("reply"),
                    "reposts": metric("retweet"),
                    "quotes": None,
                    "impressions": None,
                    "url": url or f"https://x.com/i/status/{tweet_id}",
                    "source": source,
                }
            )
        except Exception as exc:
            print(f"skip card: {exc}", file=sys.stderr)
            continue
    return rows


def scroll_collect(page, source: str, rounds: int = 4) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for _ in range(rounds):
        for row in extract_tweets(page, source):
            seen.setdefault(row["tweet_id"], row)
        page.mouse.wheel(0, random.randint(800, 1600))
        pause(1.5, 3.8)
    return list(seen.values())


def open_thread_replies(page, url: str, max_cards: int = 12) -> list[dict[str, Any]]:
    page.goto(url, wait_until="domcontentloaded")
    pause(2.0, 4.0)
    # try the "Latest" / conversation sort if a dialog appears; ignore if not
    rows = scroll_collect(page, source=f"thread:{url}", rounds=2)
    return rows[:max_cards]


SEARCH_URLS = {
    "live": "https://x.com/search?q={q}&src=typed_query&f=live",
    "top": "https://x.com/search?q={q}&src=typed_query&f=top",
}

DEFAULT_BROWSER_QUERIES = {
    "backend": '("backend engineer" OR "system design" OR webhook OR idempotent OR postgres) min_faves:5 lang:en -filter:replies',
    "ai": '("vibe coding" OR agentic OR "coding agent" OR "claude code" OR cursor) min_faves:10 lang:en -filter:replies',
    "crypto": "(bitcoin OR \"btc etf\" OR ethereum OR defi) min_faves:20 lang:en -filter:replies",
    "naija_tech": "(Nigeria OR Lagos OR Naija) (tech OR developer OR fintech OR backend) lang:en -filter:replies",
}


def login_and_save(playwright, headed: bool) -> None:
    path = storage_path()
    browser = playwright.chromium.launch(headless=not headed)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://x.com/login", wait_until="domcontentloaded")
    print("Log in to X in the opened window, then come back here and press Enter.")
    input()
    # confirm we are in
    page.goto("https://x.com/home", wait_until="domcontentloaded")
    pause(2, 3)
    context.storage_state(path=str(path))
    print(f"Saved session to {path}. Keep this file private.")
    context.close()
    browser.close()


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Install Playwright first: pip install playwright && playwright install chromium")

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--login", action="store_true", help="Log in once and save storage state")
    p.add_argument("--headed", action="store_true", help="Show the browser window")
    p.add_argument("--home", action="store_true", help="Also collect from the home timeline")
    p.add_argument("--section", choices=list(DEFAULT_BROWSER_QUERIES) + ["all"], default="all")
    p.add_argument("--out", type=Path, default=Path("candidates.json"))
    p.add_argument("--scroll-rounds", type=int, default=4)
    args = p.parse_args()

    with sync_playwright() as pw:
        if args.login:
            login_and_save(pw, headed=True)
            return 0
        state = storage_path()
        if not state.exists():
            sys.exit(f"No session at {state}. Run with --login first.")
        browser = pw.chromium.launch(headless=not args.headed)
        context = browser.new_context(storage_state=str(state), locale="en-US")
        page = context.new_page()
        rows: list[dict[str, Any]] = []

        if args.home:
            page.goto("https://x.com/home", wait_until="domcontentloaded")
            pause(2.5, 4.5)
            rows.extend(scroll_collect(page, source="home", rounds=args.scroll_rounds))

        # Following tab (accounts he follows, often less algorithmic noise)
        if args.home:
            page.goto("https://x.com/home", wait_until="domcontentloaded")
            pause(1.5, 3.0)
            # try clicking the Following tab if present
            try:
                tab = page.get_by_role("tab", name=re.compile("Following", re.I))
                if tab.count():
                    tab.nth(0).click()
                    pause(2.0, 3.5)
                    rows.extend(scroll_collect(page, source="following", rounds=args.scroll_rounds))
            except Exception:
                pass

        sections = list(DEFAULT_BROWSER_QUERIES) if args.section == "all" else [args.section]
        for section in sections:
            q = DEFAULT_BROWSER_QUERIES[section]
            url = SEARCH_URLS["live"].format(q=quote_plus(q))
            page.goto(url, wait_until="domcontentloaded")
            pause(2.5, 5.0)
            # login wall?
            if "login" in (page.url or "") or page.locator('input[name="text"]').count():
                print("Login wall hit. Re-run with --login.", file=sys.stderr)
                break
            rows.extend(scroll_collect(page, source=f"search:{section}", rounds=args.scroll_rounds))
            pause(2.0, 4.0)

        context.storage_state(path=str(state))  # refresh cookies
        context.close()
        browser.close()

    seen: set[str] = set()
    uniq = []
    for row in rows:
        if row["tweet_id"] in seen:
            continue
        seen.add(row["tweet_id"])
        uniq.append(row)
    args.out.write_text(
        json.dumps(
            {
                "collected_at": datetime.now(LAGOS).isoformat(),
                "count": len(uniq),
                "candidates": uniq,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
    print(f"wrote {len(uniq)} candidates to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
