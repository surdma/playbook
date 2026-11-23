"""Zero-token deterministic live metric refresh and @surdma CDP reply verification."""

from __future__ import annotations

import base64
import json
import math
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from src.collectors.base import run_agent_browser
from src.config import Settings, get_settings
from src.domain.exceptions import BatchNotFoundError, BrowserUnavailableError
from src.repositories.authors import AuthorRepository
from src.repositories.batches import BatchRepository
from src.repositories.events import EventRepository
from src.repositories.metrics import MetricSnapshotRepository
from src.repositories.settings import SettingsRepository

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


def _syndication_token(tweet_id: str) -> str:
    try:
        n = (int(tweet_id) / 1e15) * math.pi
        chars = "0123456789abcdefghijklmnopqrstuvwxyz"
        val = int(n * (36**6))
        out: list[str] = []
        while val > 0:
            val, rem = divmod(val, 36)
            out.append(chars[rem])
        tok = "".join(reversed(out)).lstrip("0")
        return tok or "4c2mmul6mnh"
    except Exception:
        return "4c2mmul6mnh"


def fetch_tweet_syndication(tweet_id: str, timeout: int = 8) -> dict[str, Any] | None:
    """Fetch live public metrics for one tweet via X syndication (zero browser, zero LLM tokens)."""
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
        return {
            "tweet_id": str(data.get("id_str")),
            "created_at": data.get("created_at"),
            "text": data.get("text"),
            "likes_num": data.get("favorite_count"),
            "replies_num": data.get("conversation_count"),
            "display_name": user.get("name"),
            "handle": user.get("screen_name"),
            "source": "syndication",
        }
    except Exception:
        return None


def sync_batch_metrics(
    session: Session,
    batch_id: int,
    *,
    settings: Settings | None = None,
    force: bool = True,
    max_age_seconds: int = 45,
) -> dict[str, Any]:
    """Refresh live metrics for all tweets in a batch and append new metric_snapshots rows."""
    batch = BatchRepository(session).get(batch_id)
    if batch is None:
        raise BatchNotFoundError(f"Batch #{batch_id} not found")

    now = datetime.now(timezone.utc)
    all_tids = sorted(
        {str(i.tweet_id).strip() for i in batch.items if i.tweet_id and str(i.tweet_id).strip().isdigit()}
    )
    metrics_repo = MetricSnapshotRepository(session)
    author_repo = AuthorRepository(session)
    latest_map = metrics_repo.latest_for_tweets(all_tids)

    to_fetch: list[str] = []
    for tid in all_tids:
        if not force and tid in latest_map:
            snap_dt = latest_map[tid].captured_at
            if snap_dt.tzinfo is None:
                snap_dt = snap_dt.replace(tzinfo=timezone.utc)
            if (now - snap_dt).total_seconds() < max_age_seconds:
                continue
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
                    metrics_repo.add_snapshot(
                        tweet_id=tid,
                        likes=res.get("likes_num"),
                        replies=res.get("replies_num"),
                        source=str(res.get("source") or "syndication"),
                        captured_at=now,
                    )
                    if res.get("handle") and res.get("display_name"):
                        author_repo.upsert(
                            handle=str(res["handle"]),
                            display_name=str(res["display_name"]),
                        )
                    refreshed += 1
                else:
                    failed += 1

    EventRepository(session).record(
        action="metrics_synced",
        batch_id=batch.id,
        detail=f"refreshed={refreshed}, skipped={len(all_tids) - len(to_fetch)}, failed={failed}",
    )
    session.commit()

    return {
        "batch_id": batch.id,
        "refreshed": refreshed,
        "cached_skipped": len(all_tids) - len(to_fetch),
        "failed": failed,
        "synced_at_utc": now.isoformat(),
    }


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
    return (len(p_words & d_words) / len(d_words)) >= 0.65


def _eval_cdp_json(session_name: str, js: str, pin_tab: bool = True) -> Any:
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    code, out, err = run_agent_browser(["eval", "-b", b64], session=session_name, pin_tab=pin_tab, timeout=25)
    if code != 0:
        raise BrowserUnavailableError(err or out or f"agent-browser exited with {code}")
    lines = [ln for ln in out.splitlines() if not ln.startswith("[agent-browser]")]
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


def verify_batch_on_x_cdp(
    session: Session,
    batch_id: int,
    *,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Inspect @surdma/with_replies via attached Chrome CDP and mark verified sent items."""
    cfg = settings or get_settings()
    batch_repo = BatchRepository(session)
    batch = batch_repo.get(batch_id)
    if batch is None:
        raise BatchNotFoundError(f"Batch #{batch_id} not found")

    app_cfg = SettingsRepository(session, cfg).get_all()
    browser_cfg = app_cfg.get("browser") or {}
    session_name = str(browser_cfg.get("session") or cfg.browser_session)
    pin_tab = bool(browser_cfg.get("pin_tab", True))
    handle = str(app_cfg.get("account") or cfg.account).lstrip("@")

    _eval_cdp_json(
        session_name,
        f"window.location.href = {json.dumps(f'https://x.com/{handle}/with_replies')}; true",
        pin_tab=pin_tab,
    )
    time.sleep(3.0)
    posts = _eval_cdp_json(session_name, EXTRACT_SURDMA_POSTS_JS, pin_tab=pin_tab) or []
    _eval_cdp_json(session_name, "window.location.href = 'https://x.com/home'; true", pin_tab=pin_tab)

    verified_ids: list[int] = []
    event_repo = EventRepository(session)

    for item in batch.items:
        if item.kind.startswith("spare_"):
            continue
        candidate_texts = [item.text, *(v.text for v in item.variants)]
        matched_url: str | None = None
        for post in posts:
            if not isinstance(post, dict):
                continue
            ref_ids = set(post.get("referenced_ids") or [])
            post_text = str(post.get("text") or "")
            if item.tweet_id and item.tweet_id in ref_ids:
                matched_url = str(post.get("self_url") or "") or item.thread_url
                break
            if any(_text_matches(post_text, t) for t in candidate_texts if t):
                matched_url = str(post.get("self_url") or "") or item.thread_url
                break

        if matched_url:
            prev_status = item.item_status
            item.item_status = "sent"
            item.verified_on_x = True
            item.verified_url = matched_url
            verified_ids.append(item.id)
            event_repo.record(
                action="verified_on_x",
                batch_id=batch.id,
                item_id=item.id,
                from_status=prev_status,
                to_status="sent",
                detail=matched_url,
            )

    batch_status = batch_repo.recalculate_status(batch)
    session.commit()

    return {
        "batch_id": batch.id,
        "verified_count": len(verified_ids),
        "verified_item_ids": verified_ids,
        "batch_status": batch_status,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
    }
