"""Attached Chrome CDP timeline collector sharing collectors.base utilities."""

from __future__ import annotations

import base64
import json
from datetime import datetime, timezone
from typing import Any

from src.collectors.base import (
    clean_tweet_text,
    compute_age_minutes,
    extract_display_name,
    parse_metric_num,
    run_agent_browser,
)
from src.config import Settings, get_settings
from src.domain.exceptions import BrowserUnavailableError

EXTRACT_TIMELINE_JS = r"""
(() => {
  const articles = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
  return articles.slice(0, 30).map(a => {
    const link = Array.from(a.querySelectorAll('a[href*="/status/"]'))
      .map(el => el.href)
      .find(h => /x\.com\/[^/]+\/status\/\d+/i.test(h)) || '';
    const m = link.match(/x\.com\/([^/]+)\/status\/(\d+)/i);
    const timeEl = a.querySelector('time');
    const textEl = a.querySelector('[data-testid="tweetText"]');
    const userEl = a.querySelector('[data-testid="User-Name"]');
    const getMetric = (id) => {
      const el = a.querySelector(`[data-testid="${id}"]`);
      return el ? el.innerText.trim() : null;
    };
    return {
      url: link,
      handle: m ? m[1] : '',
      tweet_id: m ? m[2] : '',
      datetime: timeEl ? timeEl.getAttribute('datetime') : null,
      user_header: userEl ? userEl.innerText.trim() : '',
      text: textEl ? textEl.innerText.trim() : '',
      metrics: {
        reply: getMetric('reply'),
        retweet: getMetric('retweet'),
        like: getMetric('like'),
      }
    };
  }).filter(x => x.tweet_id);
})()
"""


def collect_cdp_candidates(
    *,
    session_name: str | None = None,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Extract live timeline candidates from @surdma's attached Chrome CDP session."""
    cfg = settings or get_settings()
    sess = session_name or cfg.browser_session
    b64 = base64.b64encode(EXTRACT_TIMELINE_JS.encode("utf-8")).decode("ascii")
    code, out, err = run_agent_browser(["eval", "-b", b64], session=sess, pin_tab=True, timeout=25)
    if code != 0:
        raise BrowserUnavailableError(err or out or f"CDP eval failed (exit {code})")

    lines = [ln for ln in out.splitlines() if not ln.startswith("[agent-browser]")]
    raw_items = json.loads("\n".join(lines).strip() or "[]")
    if isinstance(raw_items, str):
        raw_items = json.loads(raw_items)

    now = datetime.now(timezone.utc)
    candidates: list[dict[str, Any]] = []
    for row in raw_items:
        tid = str(row.get("tweet_id") or "")
        handle = str(row.get("handle") or "")
        metrics = row.get("metrics") or {}
        candidates.append(
            {
                "tweet_id": tid,
                "url": row.get("url"),
                "handle": handle,
                "display_name": extract_display_name(row.get("user_header"), handle),
                "created_at": row.get("datetime"),
                "age_min": compute_age_minutes(row.get("datetime"), tid, now=now),
                "text": clean_tweet_text(row.get("text")),
                "replies": parse_metric_num(metrics.get("reply")),
                "retweets": parse_metric_num(metrics.get("retweet")),
                "likes": parse_metric_num(metrics.get("like")),
                "source": "cdp",
            }
        )
    return {
        "scouted_at_utc": now.isoformat(),
        "source": "cdp",
        "candidates": candidates,
    }
