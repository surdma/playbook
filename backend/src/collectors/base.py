"""Shared collector utilities: snowflake math, metric parsing, and CDP wrapper."""

from __future__ import annotations

import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.domain.constants import TWITTER_EPOCH_MS

AGENT_BROWSER_BIN = shutil.which("agent-browser") or "agent-browser"

# Verified semantic DOM extractor for x.com (no data-testid="tweet" or <time> dependency)
EXTRACT_SEMANTIC_TIMELINE_JS = r"""
(() => {
  const parseAriaNum = (el) => {
    if (!el) return null;
    const aria = el.getAttribute('aria-label') || '';
    const m = aria.match(/([\d,]+)\s+(?:repl|repost|like|view)/i);
    if (m) return parseInt(m[1].replace(/,/g, ''), 10);
    return el.innerText.trim() || null;
  };
  const articles = Array.from(document.querySelectorAll('article'));
  return articles.slice(0, 40).map(a => {
    const statusAnchors = Array.from(a.querySelectorAll('a[href*="/status/"]'));
    let handle = '', tweet_id = '', url = '';
    for (const link of statusAnchors) {
      const m = (link.href || '').match(/^https:\/\/x\.com\/([^/]+)\/status\/(\d+)$/i);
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
      url,
      handle,
      display_name: displayName,
      tweet_id,
      datetime: createdAt,
      text,
      is_repost: isRepost,
      is_promoted: isPromoted,
      metrics: {
        reply: repliesVal ?? 0,
        retweet: parseAriaNum(repostBtn) ?? 0,
        like: parseAriaNum(likeBtn) ?? 0,
        views: viewsLink ? viewsLink.innerText.trim() : '',
      }
    };
  }).filter(x => x && x.tweet_id && x.text && !x.is_repost && !x.is_promoted);
})()
"""

HOME_TIMELINE_TABS: tuple[tuple[str, str, int], ...] = (
    ("home_following", "Following", 2),
    ("home_tech_founders", "Tech Founders", 2),
    ("home_for_you", "For you", 1),
)

LIVE_SEARCH_QUERIES: tuple[tuple[str, str], ...] = (
    (
        "naija_tech",
        "(Nigeria OR Lagos OR Naija) (tech OR developer OR backend OR fintech OR AI OR startup) -filter:replies -filter:retweets",
    ),
    (
        "ai_dev_seeds",
        "(from:karpathy OR from:sama OR from:OpenAI OR from:AnthropicAI OR from:levelsio OR from:dhh OR from:ThePrimeagen OR from:theo OR from:rauchg OR from:swyx OR from:cursor_ai OR from:simonw OR from:googledevs OR from:github) -filter:replies -filter:retweets",
    ),
    (
        "backend_ai",
        '(backend OR "system design" OR postgres OR webhook OR "coding agent" OR "vibe coding" OR "claude code") min_faves:10 lang:en -filter:replies -filter:retweets',
    ),
    (
        "crypto_web3",
        "(from:Cointelegraph OR from:WatcherGuru OR from:CoinDesk OR from:vitalikbuterin OR from:brian_armstrong OR from:WuBlockchain) -filter:replies -filter:retweets",
    ),
)


def normalize_extracted_tweet(
    row: dict[str, Any],
    *,
    source: str,
    now: datetime,
) -> dict[str, Any]:
    """Normalize a raw JS-extracted tweet card into the canonical candidate dict."""
    tid = str(row.get("tweet_id") or "")
    handle = str(row.get("handle") or "")
    metrics = row.get("metrics") or {}
    created_at = row.get("datetime") or row.get("created_at")
    if not created_at and tid:
        dt = snowflake_to_utc(tid)
        created_at = dt.isoformat() if dt else None
    display_name = str(row.get("display_name") or "").strip() or extract_display_name(
        row.get("user_header"), handle
    )
    views_num = parse_metric_num(metrics.get("views"))
    return {
        "tweet_id": tid,
        "url": row.get("url") or (f"https://x.com/{handle}/status/{tid}" if handle and tid else ""),
        "handle": handle,
        "display_name": display_name,
        "created_at": created_at,
        "age_min": compute_age_minutes(created_at, tid, now=now),
        "text": clean_tweet_text(row.get("text")),
        "replies": parse_metric_num(metrics.get("reply")),
        "retweets": parse_metric_num(metrics.get("retweet")),
        "likes": parse_metric_num(metrics.get("like")),
        "views": views_num,
        "impressions": views_num,
        "source": str(row.get("source") or source),
    }


def snowflake_to_utc(tweet_id: str | int | None) -> datetime | None:
    """Convert an X snowflake ID to a timezone-aware UTC datetime."""
    if not tweet_id:
        return None
    try:
        tid = int(str(tweet_id).strip())
        ms = (tid >> 22) + TWITTER_EPOCH_MS
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def parse_iso_utc(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def compute_age_minutes(
    posted_at_utc: str | None = None,
    tweet_id: str | int | None = None,
    fallback_age_min: int | None = None,
    now: datetime | None = None,
) -> int | None:
    """Compute non-negative age in whole minutes from timestamp or snowflake."""
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    dt = parse_iso_utc(posted_at_utc)
    if dt is None and tweet_id:
        dt = snowflake_to_utc(tweet_id)
    if dt is not None:
        return max(0, int((ref - dt).total_seconds() // 60))
    return fallback_age_min


def parse_metric_num(raw: Any) -> int | None:
    """Parse X metric strings (e.g. '12.4K', '1.2M', '16\\n17') into an integer."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return int(raw)
    text = str(raw).strip()
    if not text:
        return None
    parts = [p.strip() for p in text.splitlines() if p.strip()]
    token = parts[-1] if parts else text
    token = token.replace(",", "").upper()
    m = re.match(r"^(\d+(?:\.\d+)?)([KMB])?$", token)
    if not m:
        return None
    val = float(m.group(1))
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(m.group(2) or "", 1)
    return int(val * mult)


def format_compact_num(n: int | None) -> str:
    if n is None:
        return "—"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".rstrip("0").rstrip(".")
    if n >= 1_000:
        return f"{n / 1_000:.1f}K".replace(".0K", "K")
    return str(n)


def extract_display_name(header: str | None, handle: str) -> str:
    if not header:
        return handle
    cleaned = header.split("·")[0].strip()
    at_idx = cleaned.lower().find(f"@{handle.lower()}")
    if at_idx > 0:
        name = cleaned[:at_idx].strip()
        if name:
            return name
    return handle


def clean_tweet_text(raw_text: str | None) -> str | None:
    """Rejoin X DOM innerText artifacts where @mentions/$cashtags/#tags/URLs break lines."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    cleaned = re.sub(r"\n+([@$#][A-Za-z0-9_]+)\n+", r" \1 ", cleaned)
    cleaned = re.sub(r"([@$#][A-Za-z0-9_]+)\s+('s\b|[.,!?;:])", r"\1\2", cleaned)
    cleaned = re.sub(r"https?://\s*\n\s*", "https://", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def run_agent_browser(
    args: list[str],
    session: str,
    pin_tab: bool = True,
    timeout: int = 20,
    cwd: Path | None = None,
) -> tuple[int, str, str]:
    """Run agent-browser attached to @surdma's live Chrome CDP instance.

    Never spawns an isolated browser and never runs `close`.
    """
    if args and args[0] == "close":
        raise ValueError("Refusing to run `agent-browser close` against attached Chrome session")
    cmd = [AGENT_BROWSER_BIN, "--session", session, "--auto-connect"]
    if pin_tab:
        cmd.append("--pin-tab")
    cmd.extend(args)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=str(cwd) if cwd else None,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", "agent-browser CLI not found in PATH"
    except subprocess.TimeoutExpired:
        return 124, "", "agent-browser command timed out"
