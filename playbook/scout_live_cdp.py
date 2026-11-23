#!/usr/bin/env python3
"""Scout live X posts using agent-browser attached to @surdma's running Chrome CDP session.

NEVER launches an isolated Chrome browser — always uses --auto-connect --pin-tab.
Strictly headless/DOM extraction (no screenshots) to save tokens.
"""
from __future__ import annotations

import base64
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "auravibe_config.json"
AGENT_BROWSER_BIN = shutil.which("agent-browser") or "agent-browser"

EXTRACT_JS = r"""
(() => {
  const articles = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
  return articles.map(a => {
    const timeEl = a.querySelector('time');
    const linkEl = timeEl ? timeEl.closest('a') : null;
    const url = linkEl ? linkEl.href : '';
    const m = url.match(/x\.com\/([^/]+)\/status\/(\d+)/);
    const textEl = a.querySelector('[data-testid="tweetText"]');
    const userEl = a.querySelector('[data-testid="User-Name"]');
    const socialCtx = a.querySelector('[data-testid="socialContext"]');
    const isRepost = socialCtx ? /reposted/i.test(socialCtx.innerText) : false;
    const metrics = {};
    for (const k of ['reply', 'retweet', 'like']) {
      const el = a.querySelector('[data-testid="' + k + '"]');
      metrics[k] = el ? el.innerText.trim() : '0';
    }
    const viewsLink = a.querySelector('a[href$="/analytics"]');
    metrics.views = viewsLink ? viewsLink.innerText.trim() : '';
    return {
      handle: m ? m[1] : '',
      tweet_id: m ? m[2] : '',
      url,
      datetime: timeEl ? timeEl.getAttribute('datetime') : '',
      user_header: userEl ? userEl.innerText.replace(/\n+/g, ' ') : '',
      text: textEl ? textEl.innerText : '',
      is_repost: isRepost,
      metrics
    };
  }).filter(x => x.tweet_id && x.text && !x.is_repost);
})()
"""


def get_session() -> str:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return cfg["browser"]["session"]


def ab(session: str, *args: str, timeout: int = 25) -> str:
    cmd = [AGENT_BROWSER_BIN, "--session", session, "--auto-connect", "--pin-tab", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=str(ROOT))
    if proc.returncode != 0:
        raise RuntimeError(f"agent-browser failed ({proc.returncode}): {proc.stderr or proc.stdout}")
    return proc.stdout.strip()


def eval_json(session: str, js: str):
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    raw = ab(session, "eval", "-b", b64)
    lines = [ln for ln in raw.splitlines() if not ln.startswith("[agent-browser]")]
    joined = "\n".join(lines).strip()
    if not joined:
        return None
    parsed = json.loads(joined)
    if isinstance(parsed, str) and parsed[:1] in ("{", "["):
        try:
            return json.loads(parsed)
        except Exception:
            return parsed
    return parsed


def collect_current_view(session: str, source_label: str, scrolls: int = 2) -> list[dict]:
    seen: dict[str, dict] = {}
    for step in range(scrolls + 1):
        items = eval_json(session, EXTRACT_JS)
        for item in items:
            tid = item["tweet_id"]
            if tid not in seen:
                item["source"] = source_label
                seen[tid] = item
        if step < scrolls:
            ab(session, "scroll", "down", "1400")
            time.sleep(1.5)
    return list(seen.values())


def main() -> int:
    session = get_session()
    all_items: dict[str, dict] = {}

    def merge(items: list[dict]):
        for it in items:
            if it["tweet_id"] not in all_items:
                all_items[it["tweet_id"]] = it

    # 1. Home -> Following tab (per standing rule: home/following first)
    ab(session, "open", "https://x.com/home")
    time.sleep(2.5)
    # Click "Following" tab via JS so we don't depend on volatile refs
    click_following = """
    (() => {
      const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
      const f = tabs.find(t => /Following/i.test(t.innerText));
      if (f) { f.click(); return true; }
      return false;
    })()
    """
    eval_json(session, click_following)
    time.sleep(2.0)
    merge(collect_current_view(session, "home_following", scrolls=2))

    # 2. Home -> Tech Founders list tab if present, else For you
    click_tab = """
    (() => {
      const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
      const f = tabs.find(t => /Tech Founders/i.test(t.innerText));
      if (f) { f.click(); return 'tech_founders'; }
      const fy = tabs.find(t => /For you/i.test(t.innerText));
      if (fy) { fy.click(); return 'for_you'; }
      return 'none';
    })()
    """
    chosen = eval_json(session, click_tab)
    time.sleep(2.0)
    if chosen != "none":
        merge(collect_current_view(session, f"home_{chosen}", scrolls=2))

    # 3. High-signal fresh searches (Latest) across key morning/midday Lagos rooms
    queries = [
        ("naija_tech", "(Nigeria OR Lagos OR Naija) (tech OR developer OR backend OR fintech OR AI OR startup) -filter:replies -filter:retweets"),
        ("ai_dev_seeds", "(from:karpathy OR from:sama OR from:OpenAI OR from:AnthropicAI OR from:levelsio OR from:dhh OR from:ThePrimeagen OR from:theo OR from:rauchg OR from:swyx OR from:cursor_ai OR from:simonw) -filter:replies -filter:retweets"),
        ("backend_ai", "(backend OR \"system design\" OR postgres OR webhook OR \"coding agent\" OR \"vibe coding\" OR \"claude code\") min_faves:15 lang:en -filter:replies -filter:retweets"),
        ("crypto_web3", "(from:Cointelegraph OR from:WatcherGuru OR from:CoinDesk OR from:vitalikbuterin OR from:brian_armstrong OR from:WuBlockchain) -filter:replies -filter:retweets"),
    ]
    for label, q in queries:
        url = f"https://x.com/search?q={quote(q, safe='')}&src=typed_query&f=live"
        eval_json(session, f"window.location.href = {json.dumps(url)}; true")
        time.sleep(3.5)
        merge(collect_current_view(session, label, scrolls=1))

    # Return cleanly to Home so user's X tab stays tidy
    ab(session, "open", "https://x.com/home")

    now = datetime.now(timezone.utc)
    enriched = []
    for item in all_items.values():
        age_min = None
        if item.get("datetime"):
            try:
                dt = datetime.fromisoformat(item["datetime"].replace("Z", "+00:00"))
                age_min = int((now - dt).total_seconds() // 60)
            except Exception:
                pass
        item["age_min"] = age_min
        enriched.append(item)

    enriched.sort(key=lambda x: (x["age_min"] is None, x["age_min"] if x["age_min"] is not None else 999999))

    out_path = ROOT / "auravibe" / "candidates_live.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "scouted_at_utc": now.isoformat(),
                "count": len(enriched),
                "candidates": enriched,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(enriched)} live candidates to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
