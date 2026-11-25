"""Attached Chrome CDP timeline collector using X's semantic DOM (no data-testid dependency)."""

from __future__ import annotations

import base64
import json
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

from src.collectors.base import (
    EXTRACT_SEMANTIC_TIMELINE_JS,
    HOME_TIMELINE_TABS,
    LIVE_SEARCH_QUERIES,
    normalize_extracted_tweet,
    run_agent_browser,
)
from src.config import Settings, get_settings
from src.domain.exceptions import BrowserUnavailableError

# Backwards-compatible alias for any callers importing EXTRACT_TIMELINE_JS
EXTRACT_TIMELINE_JS = EXTRACT_SEMANTIC_TIMELINE_JS

WAIT_ARTICLES_JS = r"""
(() => ({
  count: document.querySelectorAll('article').length,
  url: location.href
}))()
"""


def _eval_json(js: str, *, session: str, pin_tab: bool = True, timeout: int = 25) -> Any:
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    code, out, err = run_agent_browser(["eval", "-b", b64], session=session, pin_tab=pin_tab, timeout=timeout)
    if code != 0:
        raise BrowserUnavailableError(err or out or f"CDP eval failed (exit {code})")
    lines = [
        ln
        for ln in out.splitlines()
        if not ln.startswith("[agent-browser]") and not ln.startswith("⚠")
    ]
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


def _wait_for_articles(*, session: str, pin_tab: bool = True, max_wait_s: float = 12.0) -> int:
    t0 = time.time()
    count = 0
    while time.time() - t0 < max_wait_s:
        try:
            state = _eval_json(WAIT_ARTICLES_JS, session=session, pin_tab=pin_tab) or {}
            count = int(state.get("count") or 0)
            if count > 0:
                return count
        except Exception:
            pass
        time.sleep(1.2)
    return count


def _collect_current_view(
    *,
    session: str,
    source_label: str,
    scrolls: int = 2,
    pin_tab: bool = True,
) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for step in range(scrolls + 1):
        rows = _eval_json(EXTRACT_SEMANTIC_TIMELINE_JS, session=session, pin_tab=pin_tab) or []
        for row in rows:
            tid = str(row.get("tweet_id") or "")
            if tid and tid not in seen:
                row["source"] = source_label
                seen[tid] = row
        if step < scrolls:
            run_agent_browser(["scroll", "down", "1600"], session=session, pin_tab=pin_tab, timeout=15)
            time.sleep(1.5)
    return list(seen.values())


def _click_tab(tab_name: str, *, session: str, pin_tab: bool = True) -> bool:
    js = f"""
    (() => {{
      const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
      const target = tabs.find(t => new RegExp({json.dumps(tab_name)}, 'i').test(t.innerText));
      if (target) {{ target.click(); return true; }}
      return false;
    }})()
    """
    return bool(_eval_json(js, session=session, pin_tab=pin_tab))


def collect_cdp_candidates(
    *,
    session_name: str | None = None,
    settings: Settings | None = None,
    include_searches: bool = True,
) -> dict[str, Any]:
    """Extract live timeline + search candidates from @surdma's attached Chrome CDP session."""
    cfg = settings or get_settings()
    sess = session_name or cfg.browser_session

    # 1. Navigate pinned tab to X Home and wait for semantic <article> hydration
    code, out, err = run_agent_browser(["open", "https://x.com/home"], session=sess, pin_tab=True, timeout=25)
    if code != 0:
        raise BrowserUnavailableError(err or out or f"CDP open failed (exit {code})")
    _wait_for_articles(session=sess, pin_tab=True, max_wait_s=12.0)

    all_raw: dict[str, dict[str, Any]] = {}

    def merge(rows: list[dict[str, Any]]) -> None:
        for r in rows:
            tid = str(r.get("tweet_id") or "")
            if tid and tid not in all_raw:
                all_raw[tid] = r

    # 2. Walk Home tabs (Following -> Tech Founders -> For you)
    any_tab_clicked = False
    for label, tab_name, scrolls in HOME_TIMELINE_TABS:
        if _click_tab(tab_name, session=sess, pin_tab=True):
            any_tab_clicked = True
            time.sleep(2.0)
            _wait_for_articles(session=sess, pin_tab=True, max_wait_s=10.0)
            merge(_collect_current_view(session=sess, source_label=label, scrolls=scrolls, pin_tab=True))

    if not any_tab_clicked:
        merge(_collect_current_view(session=sess, source_label="cdp", scrolls=2, pin_tab=True))

    # 3. Walk high-signal live searches (f=live)
    if include_searches:
        for label, q in LIVE_SEARCH_QUERIES:
            url = f"https://x.com/search?q={quote(q, safe='')}&src=typed_query&f=live"
            try:
                _eval_json(f"window.location.href = {json.dumps(url)}; true", session=sess, pin_tab=True)
                time.sleep(2.2)
                if _wait_for_articles(session=sess, pin_tab=True, max_wait_s=10.0) > 0:
                    merge(_collect_current_view(session=sess, source_label=label, scrolls=1, pin_tab=True))
            except Exception:
                continue

    # 4. Return cleanly to Home
    run_agent_browser(["open", "https://x.com/home"], session=sess, pin_tab=True, timeout=20)

    now = datetime.now(timezone.utc)
    candidates = [
        normalize_extracted_tweet(row, source="cdp", now=now)
        for row in all_raw.values()
    ]
    candidates.sort(key=lambda x: (x["age_min"] is None, x["age_min"] if x["age_min"] is not None else 999999))

    return {
        "scouted_at_utc": now.isoformat(),
        "source": "cdp",
        "candidates": candidates,
    }
