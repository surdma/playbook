#!/usr/bin/env python3
"""Zero-LLM, deterministic Playwright queue puller for AuraVibe (@surdma).

Built directly from the 61 recorded live `agent-browser` CDP actions (2026-11-23).
Uses X's current semantic DOM (no `data-testid="tweet"` dependency) + Snowflake timestamp decoding.

Modes:
  1. Attach to existing running Chrome CDP (recommended locally — no login needed):
       python scripts/playwright_pull_queue.py --cdp http://127.0.0.1:9222 --out data/inbox/candidates_pw.json
  2. Standalone persistent Chromium with saved storage_state (VPS / headless cron):
       python scripts/playwright_pull_queue.py --login
       python scripts/playwright_pull_queue.py --storage-state x_storage_state.json --out data/inbox/candidates_pw.json

Read-only: NEVER clicks Post, Reply, Like, Repost, Follow, or DM.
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
from urllib.parse import quote

LAGOS = timezone(timedelta(hours=1))

# Semantic DOM extraction (verified 2026-11-23 on x.com after X removed data-testid="tweet" and <time>)
EXTRACT_TIMELINE_JS = r"""
() => {
  const parseAriaNum = (el) => {
    if (!el) return null;
    const aria = el.getAttribute('aria-label') || '';
    const m = aria.match(/([\d,]+)\s+(?:repl|repost|like|view)/i);
    if (m) return parseInt(m[1].replace(/,/g, ''), 10);
    return el.innerText.trim() || null;
  };
  const articles = Array.from(document.querySelectorAll('article'));
  return articles.map(a => {
    const statusAnchors = Array.from(a.querySelectorAll('a[href*="/status/"]'));
    let handle = '', tweet_id = '', url = '';
    for (const link of statusAnchors) {
      const m = (link.href || '').match(/^https:\/\/x\.com\/([^/]+)\/status\/(\d+)$/);
      if (m) {
        handle = m[1];
        tweet_id = m[2];
        url = link.href;
        break;
      }
    }
    if (!tweet_id) return null;
    const lines = (a.innerText || '').split('\n').map(s => s.trim()).filter(Boolean);
    const isRepost = lines.length > 0 && /reposted$/i.test(lines[0]);
    const isPromoted = lines.slice(0, 4).some(l => l === 'Ad' || l === 'Promoted');
    const langDivs = Array.from(a.querySelectorAll('div[lang]'));
    const text = langDivs.map(d => d.innerText.trim()).filter(Boolean).join('\n');
    const displayName = isRepost ? (lines[1] || '') : (lines[0] || '');

    const likeBtn = a.querySelector('button[aria-label*="Like"]');
    const repostBtn = a.querySelector('button[aria-label*="Repost"]');
    const replyBtn = a.querySelector('button[aria-label*="Repl"], a[aria-label*="Repl"]');
    const viewsLink = a.querySelector('a[href$="/analytics"]');

    let repliesVal = parseAriaNum(replyBtn);
    if (repliesVal === null && repostBtn) {
      const group = repostBtn.closest('[role="group"]') || repostBtn.parentElement?.parentElement;
      if (group) {
        const btns = Array.from(group.querySelectorAll('button, a'));
        if (btns.length >= 1) {
          const firstAria = btns[0].getAttribute('aria-label') || '';
          const m = firstAria.match(/([\d,]+)/);
          repliesVal = m ? parseInt(m[1].replace(/,/g, ''), 10) : (btns[0].innerText.trim() || '0');
        }
      }
    }

    const postedMs = Number((BigInt(tweet_id) >> 22n) + 1288834974657n);
    const createdAt = new Date(postedMs).toISOString();

    return {
      handle,
      display_name: displayName,
      tweet_id,
      url,
      created_at: createdAt,
      text,
      is_repost: isRepost,
      is_promoted: isPromoted,
      metrics: {
        reply: repliesVal ?? 0,
        retweet: parseAriaNum(repostBtn) ?? 0,
        like: parseAriaNum(likeBtn) ?? 0,
        views: viewsLink ? viewsLink.innerText.trim() : ''
      }
    };
  }).filter(x => x && x.tweet_id && x.text && !x.is_repost && !x.is_promoted);
}
"""

EXTRACT_THREAD_JS = r"""
() => {
  const articles = Array.from(document.querySelectorAll('article')).slice(0, 8);
  return articles.map((a, idx) => {
    const lines = (a.innerText || '').split('\n').map(s => s.trim()).filter(Boolean);
    const langDivs = Array.from(a.querySelectorAll('div[lang]'));
    const text = langDivs.map(d => d.innerText.trim()).filter(Boolean).join('\n');
    const likeBtn = a.querySelector('button[aria-label*="Like"]');
    const repostBtn = a.querySelector('button[aria-label*="Repost"]');
    const viewsLink = a.querySelector('a[href$="/analytics"]');
    const handleMatch = (a.innerText || '').match(/@([A-Za-z0-9_]{1,15})/);
    return {
      index: idx,
      handle: handleMatch ? handleMatch[1] : (lines[0] || ''),
      text: text || lines.slice(2, 6).join(' '),
      like_aria: likeBtn ? likeBtn.getAttribute('aria-label') : '',
      repost_aria: repostBtn ? repostBtn.getAttribute('aria-label') : '',
      views: viewsLink ? viewsLink.innerText.trim() : ''
    };
  });
}
"""

HOME_TABS = [
    ("home_following", "Following", 2),
    ("home_tech_founders", "Tech Founders", 2),
    ("home_for_you", "For you", 1),
]

SEARCH_QUERIES = [
    ("naija_tech", "(Nigeria OR Lagos OR Naija) (tech OR developer OR backend OR fintech OR AI OR startup) -filter:replies -filter:retweets"),
    ("ai_dev_seeds", "(from:karpathy OR from:sama OR from:OpenAI OR from:AnthropicAI OR from:levelsio OR from:dhh OR from:ThePrimeagen OR from:theo OR from:rauchg OR from:swyx OR from:cursor_ai OR from:simonw OR from:googledevs OR from:github) -filter:replies -filter:retweets"),
    ("backend_ai", '(backend OR "system design" OR postgres OR webhook OR "coding agent" OR "vibe coding" OR "claude code") min_faves:10 lang:en -filter:replies -filter:retweets'),
    ("crypto_web3", "(from:Cointelegraph OR from:WatcherGuru OR from:CoinDesk OR from:vitalikbuterin OR from:brian_armstrong OR from:WuBlockchain) -filter:replies -filter:retweets"),
]

AVOID_PATTERNS = [
    r"\b(tinubu|obi|soludo|atiku|anambra election|pdp|apc)\b",
    r"\b(church|pastor|imam|sharia|bible verse)\b",
    r"\b(rip\b|condolence|passed away|boat mishap|killed|murder|rape|child.?abuse)\b",
    r"\b(follow\s*for\s*follow|follow\s*back|let'?s connect\s*[!.]|drop your (handle|project))\b",
    r"\b(airdrop|giveaway|whitelist|mint now|100x|gm web3 fam)\b",
    r"\b(premier league|epl|kick.?off|hat-?trick|goalkeeper|davido|burna|wizkid|rema|celeb)\b",
]


def jitter(a: float = 1.4, b: float = 2.6) -> None:
    time.sleep(random.uniform(a, b))


def parse_compact(val: Any) -> int:
    if isinstance(val, (int, float)):
        return int(val)
    s = str(val or "").replace(",", "").strip()
    m = re.match(r"^(\d+(?:\.\d+)?)([KMB])?$", s, re.I)
    if not m:
        return 0
    return int(float(m.group(1)) * {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}[(m.group(2) or "").upper()])


def collect_view(page, source_label: str, scrolls: int = 2) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for step in range(scrolls + 1):
        items = page.evaluate(EXTRACT_TIMELINE_JS) or []
        for item in items:
            tid = item["tweet_id"]
            if tid not in seen:
                item["source"] = source_label
                seen[tid] = item
        if step < scrolls:
            page.mouse.wheel(0, 1600)
            jitter(1.5, 2.2)
    return list(seen.values())


def score_deterministic(candidates: list[dict[str, Any]], used_ids: set[str], max_age_min: int = 60) -> list[dict[str, Any]]:
    """Deterministic zero-LLM scoring for automated Playwright runs."""
    now = datetime.now(timezone.utc)
    kept: list[dict[str, Any]] = []
    for c in candidates:
        tid = str(c.get("tweet_id") or "")
        if not tid or tid in used_ids:
            continue
        text = str(c.get("text") or "")
        if any(re.search(p, text, re.I) for p in AVOID_PATTERNS):
            continue
        try:
            dt = datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))
            age = int((now - dt).total_seconds() // 60)
        except Exception:
            continue
        if age < 0 or age > max_age_min:
            continue
        m = c.get("metrics") or {}
        replies = parse_compact(m.get("reply"))
        likes = parse_compact(m.get("like"))
        views = parse_compact(m.get("views"))
        if age > 25 and replies == 0 and likes < 5:
            continue
        fresh_pts = max(0, 40 - age)
        convo_pts = min(25, replies * 2) if replies <= 40 else max(4, 25 - (replies - 40) // 4)
        reach_pts = min(25, views // 2_000 + likes // 10)
        c["age_min"] = age
        c["auto_score"] = int(fresh_pts + convo_pts + reach_pts)
        c["flag_over_45"] = age > 45
        kept.append(c)
    kept.sort(key=lambda x: x["auto_score"], reverse=True)
    return kept


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Install Playwright first: pip install playwright && playwright install chromium")

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cdp", help="Attach to running Chrome CDP endpoint, e.g. http://127.0.0.1:9222")
    p.add_argument("--storage-state", default=os.environ.get("X_STORAGE_STATE", "x_storage_state.json"))
    p.add_argument("--login", action="store_true", help="Open headed browser once to log in and save storage_state")
    p.add_argument("--headed", action="store_true")
    p.add_argument("--used-ids", type=Path, default=Path("legacy/used_ids.txt"))
    p.add_argument("--top-threads", type=int, default=7, help="Fetch full replies for top N scored candidates")
    p.add_argument("--out", type=Path, default=Path("data/inbox/candidates_playwright.json"))
    args = p.parse_args()

    used_ids: set[str] = set()
    if args.used_ids.exists():
        used_ids = {l.strip() for l in args.used_ids.read_text(encoding="utf-8").splitlines() if l.strip().isdigit()}

    all_items: dict[str, dict[str, Any]] = {}

    def merge(rows: list[dict[str, Any]]) -> None:
        for r in rows:
            all_items.setdefault(r["tweet_id"], r)

    with sync_playwright() as pw:
        if args.login:
            browser = pw.chromium.launch(headless=False)
            ctx = browser.new_context()
            page = ctx.new_page()
            page.goto("https://x.com/login", wait_until="domcontentloaded")
            input("Log in to X in the opened window, then press Enter...")
            page.goto("https://x.com/home", wait_until="domcontentloaded")
            page.wait_for_selector("article", timeout=20_000)
            ctx.storage_state(path=args.storage_state)
            print(f"Saved session to {args.storage_state}")
            browser.close()
            return 0

        if args.cdp:
            browser = pw.chromium.connect_over_cdp(args.cdp)
            ctx = browser.contexts[0]
            page = ctx.new_page()
        else:
            state_path = Path(args.storage_state)
            if not state_path.exists():
                sys.exit(f"Missing {state_path}. Run with --login or pass --cdp http://127.0.0.1:9222")
            browser = pw.chromium.launch(headless=not args.headed)
            ctx = browser.new_context(storage_state=str(state_path), locale="en-US")
            page = ctx.new_page()

        # 1. Home timeline -> Following -> Tech Founders -> For you
        page.goto("https://x.com/home", wait_until="domcontentloaded")
        page.wait_for_selector("article", timeout=15_000)

        for label, tab_name, scrolls in HOME_TABS:
            tab = page.get_by_role("tab", name=re.compile(tab_name, re.I)).first
            if tab.count():
                tab.click()
                jitter(2.0, 2.8)
                page.wait_for_selector("article", timeout=15_000)
                merge(collect_view(page, label, scrolls=scrolls))

        # 2. Live searches (f=live)
        for label, query in SEARCH_QUERIES:
            url = f"https://x.com/search?q={quote(query, safe='')}&src=typed_query&f=live"
            page.goto(url, wait_until="domcontentloaded")
            jitter(2.2, 3.2)
            try:
                page.wait_for_selector("article", timeout=15_000)
                merge(collect_view(page, label, scrolls=1))
            except Exception:
                continue

        # 3. Deterministic scoring (no LLM!) + read top N thread replies
        scored = score_deterministic(list(all_items.values()), used_ids)
        thread_replies: dict[str, Any] = {}
        for row in scored[: args.top_threads]:
            t_url = row["url"]
            page.goto(t_url, wait_until="domcontentloaded")
            jitter(2.2, 3.0)
            try:
                page.wait_for_selector("article", timeout=15_000)
                thread_replies[t_url] = page.evaluate(EXTRACT_THREAD_JS)
            except Exception as exc:
                thread_replies[t_url] = {"error": str(exc)}

        # Clean up
        if args.cdp:
            page.close()
        else:
            ctx.storage_state(path=args.storage_state)
            browser.close()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(
            {
                "scouted_at_utc": datetime.now(timezone.utc).isoformat(),
                "scouted_at_lagos": datetime.now(LAGOS).isoformat(),
                "raw_count": len(all_items),
                "scored_count": len(scored),
                "candidates": scored,
                "thread_replies": thread_replies,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Pulled {len(all_items)} raw -> {len(scored)} scored candidates (top {len(thread_replies)} threads read) -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
