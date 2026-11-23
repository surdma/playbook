#!/usr/bin/env python3
"""Zero-token deterministic live metric refresh & @surdma reply/quote verification.

Designed to be called automatically by the FastAPI dashboard on page load/refresh
or replayed anytime from CLI with identical deterministic results and ZERO LLM tokens.

Usage:
    python playbook/sync_live_state.py auravibe/postqueue_2026-11-23_ondemand.json
    python playbook/sync_live_state.py auravibe/postqueue_2026-11-23_ondemand.json --verify-cdp
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import re
import shutil
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "auravibe_config.json"
AURAVIBE_DIR = ROOT / "auravibe"
LIVE_CACHE_PATH = AURAVIBE_DIR / "live_metrics_cache.json"
SYNC_LOG_PATH = AURAVIBE_DIR / "last_sync_log.json"
AGENT_BROWSER_BIN = shutil.which("agent-browser") or "agent-browser"
TWITTER_EPOCH_MS = 1288834974657


def snowflake_to_utc(tweet_id: str | int | None) -> datetime | None:
    if not tweet_id:
        return None
    try:
        tid = int(str(tweet_id).strip())
        ms = (tid >> 22) + TWITTER_EPOCH_MS
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    except Exception:
        return None


def _syndication_token(tweet_id: str) -> str:
    # Deterministic token formula used by X's public embed widget
    try:
        n = (int(tweet_id) / 1e15) * math.pi
        chars = "0123456789abcdefghijklmnopqrstuvwxyz"
        val = int(n * (36**6))
        out = []
        while val > 0:
            val, rem = divmod(val, 36)
            out.append(chars[rem])
        tok = "".join(reversed(out)).lstrip("0")
        return tok or "4c2mmul6mnh"
    except Exception:
        return "4c2mmul6mnh"


def fetch_tweet_syndication(tweet_id: str, timeout: int = 8) -> dict[str, Any] | None:
    """Fetch live public metrics for one tweet via X syndication (zero browser, ~300ms)."""
    tid = str(tweet_id).strip()
    if not tid.isdigit():
        return None
    tok = _syndication_token(tid)
    url = f"https://cdn.syndication.twimg.com/tweet-result?id={tid}&token={tok}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        if not isinstance(data, dict) or not data.get("id_str"):
            return None
        user = data.get("user") or {}
        now_iso = datetime.now(timezone.utc).isoformat()
        return {
            "tweet_id": str(data.get("id_str")),
            "created_at": data.get("created_at"),
            "text": data.get("text"),
            "likes_num": data.get("favorite_count"),
            "replies_num": data.get("conversation_count"),
            "display_name": user.get("name"),
            "handle": user.get("screen_name"),
            "is_blue_verified": user.get("is_blue_verified"),
            "synced_at_utc": now_iso,
            "source": "syndication",
        }
    except Exception:
        return None


def load_live_cache() -> dict[str, dict[str, Any]]:
    if not LIVE_CACHE_PATH.exists():
        return {}
    try:
        raw = json.loads(LIVE_CACHE_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_live_cache(cache: dict[str, dict[str, Any]]) -> None:
    AURAVIBE_DIR.mkdir(parents=True, exist_ok=True)
    LIVE_CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sync_live_metrics(tweet_ids: list[str], max_age_seconds: int = 45, force: bool = False) -> dict[str, Any]:
    """Refresh live metrics for all given tweet IDs concurrently (zero browser, zero LLM tokens)."""
    cache = load_live_cache()
    now = datetime.now(timezone.utc)
    to_fetch: list[str] = []

    for raw_tid in tweet_ids:
        tid = str(raw_tid or "").strip()
        if not tid.isdigit():
            continue
        if not force and tid in cache:
            synced_at = cache[tid].get("synced_at_utc")
            if synced_at:
                try:
                    dt = datetime.fromisoformat(synced_at.replace("Z", "+00:00"))
                    if (now - dt).total_seconds() < max_age_seconds:
                        continue
                except Exception:
                    pass
        if tid not in to_fetch:
            to_fetch.append(tid)

    refreshed = 0
    failed = 0
    if to_fetch:
        with ThreadPoolExecutor(max_workers=min(8, len(to_fetch))) as pool:
            futs = {pool.submit(fetch_tweet_syndication, tid): tid for tid in to_fetch}
            for fut in as_completed(futs):
                tid = futs[fut]
                res = fut.result()
                if res:
                    cache[tid] = res
                    refreshed += 1
                else:
                    failed += 1
        save_live_cache(cache)

    return {
        "refreshed": refreshed,
        "cached_skipped": len(set(str(t) for t in tweet_ids if str(t or "").isdigit())) - len(to_fetch),
        "failed": failed,
        "synced_at_utc": now.isoformat(),
    }


EXTRACT_SURDMA_POSTS_JS = r"""
(() => {
  const articles = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
  const results = [];
  for (const a of articles.slice(0, 25)) {
    const timeEls = Array.from(a.querySelectorAll('time'));
    const statusLinks = Array.from(a.querySelectorAll('a[href*="/status/"]'))
      .map(el => el.href)
      .filter(Boolean);
    const uniqueLinks = Array.from(new Set(statusLinks));
    const surdmaLink = uniqueLinks.find(u => /x\.com\/surdma\/status\/\d+/i.test(u)) || '';
    const otherLinks = uniqueLinks.filter(u => !/x\.com\/surdma\/status\/\d+/i.test(u));
    const textEl = a.querySelector('[data-testid="tweetText"]');
    const text = textEl ? textEl.innerText.trim() : '';
    const mSelf = surdmaLink.match(/status\/(\d+)/);
    const otherIds = otherLinks
      .map(u => { const m = u.match(/status\/(\d+)/); return m ? m[1] : null; })
      .filter(Boolean);
    const dt = timeEls.length ? timeEls[timeEls.length - 1].getAttribute('datetime') : '';
    if (surdmaLink || otherIds.length) {
      results.push({
        self_url: surdmaLink,
        self_id: mSelf ? mSelf[1] : '',
        referenced_ids: Array.from(new Set(otherIds)),
        text,
        datetime: dt,
        full_text: a.innerText || ''
      });
    }
  }
  return results;
})()
"""


def _norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", "", (s or "").lower())).strip()


def _text_matches(posted: str, draft: str) -> bool:
    p = _norm_text(posted)
    d = _norm_text(draft)
    if not p or not d or len(d) < 18:
        return False
    if d[:36] in p or p[:36] in d:
        return True
    p_words = set(p.split())
    d_words = set(d.split())
    if not d_words:
        return False
    overlap = len(p_words & d_words) / len(d_words)
    return overlap >= 0.65


def _ab(session: str, *args: str, timeout: int = 25) -> str:
    cmd = [AGENT_BROWSER_BIN, "--session", session, "--auto-connect", "--pin-tab", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=str(ROOT))
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr or proc.stdout or f"exit {proc.returncode}")
    return proc.stdout.strip()


def _eval_json(session: str, js: str) -> Any:
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    raw = _ab(session, "eval", "-b", b64)
    lines = [ln for ln in raw.splitlines() if not ln.startswith("[agent-browser]")]
    joined = "\n".join(lines).strip()
    if not joined:
        return []
    parsed = json.loads(joined)
    if isinstance(parsed, str) and parsed[:1] in ("{", "["):
        try:
            return json.loads(parsed)
        except Exception:
            return parsed
    return parsed


def verify_surdma_actions_cdp(queue_path: Path) -> dict[str, Any]:
    """Deterministically inspect @surdma/with_replies via attached Chrome CDP (zero LLM tokens)."""
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    session = cfg["browser"]["session"]
    handle = str(cfg.get("account") or "surdma").lstrip("@")
    now_iso = datetime.now(timezone.utc).isoformat()

    # Navigate via JS to avoid Windows cmd metacharacter issues
    _eval_json(session, f"window.location.href = {json.dumps(f'https://x.com/{handle}/with_replies')}; true")
    time.sleep(3.2)
    posts = _eval_json(session, EXTRACT_SURDMA_POSTS_JS) or []
    # Return cleanly to X Home
    _eval_json(session, "window.location.href = 'https://x.com/home'; true")

    data = json.loads(queue_path.read_text(encoding="utf-8"))
    verified_items: list[dict[str, Any]] = []

    for item in data.get("queue", []):
        tid = str(item.get("tweet_id") or "").strip()
        target_handle = str(item.get("handle") or "").lstrip("@").lower()
        draft_texts = [str(item.get("text") or "")]
        for v in item.get("variants") or []:
            if isinstance(v, dict) and v.get("text"):
                draft_texts.append(str(v["text"]))
            elif isinstance(v, str):
                draft_texts.append(v)

        matched_post = None
        for p in posts:
            if not p.get("self_url"):
                continue
            ref_ids = [str(r) for r in (p.get("referenced_ids") or [])]
            if tid and tid in ref_ids:
                matched_post = p
                break
            if any(_text_matches(p.get("text", ""), dt) for dt in draft_texts):
                matched_post = p
                break
            if target_handle and target_handle != handle.lower():
                if f"@{target_handle}" in (p.get("full_text") or "").lower() and any(
                    _text_matches(p.get("text", ""), dt) for dt in draft_texts
                ):
                    matched_post = p
                    break

        if matched_post:
            item["item_status"] = "sent"
            item["verified_on_x"] = True
            item["verified_url"] = matched_post.get("self_url")
            item["verified_at_utc"] = now_iso
            verified_items.append({"n": item.get("n"), "verified_url": matched_post.get("self_url")})

    # Recompute batch status
    statuses = [i.get("item_status", "unsent") for i in data.get("queue", [])]
    if statuses and all(s in ("sent", "skipped") for s in statuses):
        data["status"] = "completed"
    elif any(s == "sent" for s in statuses):
        data["status"] = "in_progress"

    queue_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = {
        "checked_posts_count": len(posts),
        "verified_count": len(verified_items),
        "verified_items": verified_items,
        "verified_at_utc": now_iso,
    }
    SYNC_LOG_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def sync_queue_file(queue_path: Path, force_metrics: bool = False, verify_cdp: bool = False) -> dict[str, Any]:
    data = json.loads(queue_path.read_text(encoding="utf-8"))
    tids = []
    for item in data.get("queue", []):
        if item.get("tweet_id"):
            tids.append(str(item["tweet_id"]))
    for sp in data.get("spare_replies_and_quotes", []):
        if sp.get("tweet_id"):
            tids.append(str(sp["tweet_id"]))

    metrics_result = sync_live_metrics(tids, max_age_seconds=45, force=force_metrics)
    cdp_result = None
    if verify_cdp:
        cdp_result = verify_surdma_actions_cdp(queue_path)

    return {
        "ok": True,
        "queue_file": queue_path.name,
        "metrics": metrics_result,
        "cdp_verification": cdp_result,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("queue_file", type=Path)
    p.add_argument("--force", action="store_true", help="Ignore 45s cache and force-fetch live metrics")
    p.add_argument("--verify-cdp", action="store_true", help="Also verify sent replies/quotes on @surdma via attached Chrome CDP")
    args = p.parse_args()
    res = sync_queue_file(args.queue_file, force_metrics=args.force, verify_cdp=args.verify_cdp)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
