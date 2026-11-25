"""Playwright zero-LLM candidate collector using X's semantic DOM (CDP attach or storage_state)."""

from __future__ import annotations

import os
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from src.collectors.base import (
    EXTRACT_SEMANTIC_TIMELINE_JS,
    HOME_TIMELINE_TABS,
    LIVE_SEARCH_QUERIES,
    normalize_extracted_tweet,
)
from src.domain.exceptions import BrowserUnavailableError


def _jitter(a: float = 1.4, b: float = 2.4) -> None:
    time.sleep(random.uniform(a, b))


def _collect_page_view(page: Any, source_label: str, scrolls: int = 2) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for step in range(scrolls + 1):
        rows = page.evaluate(EXTRACT_SEMANTIC_TIMELINE_JS) or []
        for row in rows:
            tid = str(row.get("tweet_id") or "")
            if tid and tid not in seen:
                row["source"] = source_label
                seen[tid] = row
        if step < scrolls:
            page.mouse.wheel(0, 1600)
            _jitter(1.4, 2.1)
    return list(seen.values())


def collect_playwright_candidates(
    *,
    storage_state: str | None = None,
    cdp_url: str | None = None,
    include_searches: bool = True,
    headless: bool = True,
) -> dict[str, Any]:
    """Run deterministic Playwright collection via attached Chrome CDP or saved storage_state."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except ImportError as exc:
        raise BrowserUnavailableError(
            "Playwright is not installed. Install with `pip install playwright && playwright install chromium` or use `--source cdp`."
        ) from exc

    resolved_cdp = cdp_url or os.environ.get("AURAVIBE_PLAYWRIGHT_CDP_URL")
    resolved_state = storage_state or os.environ.get("X_STORAGE_STATE")

    all_raw: dict[str, dict[str, Any]] = {}

    def merge(rows: list[dict[str, Any]]) -> None:
        for r in rows:
            tid = str(r.get("tweet_id") or "")
            if tid and tid not in all_raw:
                all_raw[tid] = r

    with sync_playwright() as p:
        attached_cdp = False
        if resolved_cdp:
            browser = p.chromium.connect_over_cdp(resolved_cdp)
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.new_page()
            attached_cdp = True
        else:
            browser = p.chromium.launch(headless=headless)
            if resolved_state and Path(resolved_state).exists():
                context = browser.new_context(storage_state=resolved_state, locale="en-US")
            else:
                context = browser.new_context(locale="en-US")
            page = context.new_page()

        try:
            # 1. Home timeline
            page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=30_000)
            page.wait_for_selector("article", timeout=15_000)

            any_tab = False
            for label, tab_name, scrolls in HOME_TIMELINE_TABS:
                tab = page.get_by_role("tab", name=re.compile(tab_name, re.I)).first
                if tab.count():
                    any_tab = True
                    tab.click()
                    _jitter(1.8, 2.5)
                    try:
                        page.wait_for_selector("article", timeout=15_000)
                        merge(_collect_page_view(page, label, scrolls=scrolls))
                    except Exception:
                        continue

            if not any_tab:
                merge(_collect_page_view(page, "playwright", scrolls=2))

            # 2. Live searches (f=live)
            if include_searches:
                for label, q in LIVE_SEARCH_QUERIES:
                    url = f"https://x.com/search?q={quote(q, safe='')}&src=typed_query&f=live"
                    page.goto(url, wait_until="domcontentloaded", timeout=30_000)
                    _jitter(2.0, 2.8)
                    try:
                        page.wait_for_selector("article", timeout=15_000)
                        merge(_collect_page_view(page, label, scrolls=1))
                    except Exception:
                        continue
        finally:
            if attached_cdp:
                page.close()
            else:
                if resolved_state and Path(resolved_state).parent.exists():
                    try:
                        context.storage_state(path=resolved_state)
                    except Exception:
                        pass
                browser.close()

    now = datetime.now(timezone.utc)
    candidates = [
        normalize_extracted_tweet(row, source="playwright", now=now)
        for row in all_raw.values()
    ]
    candidates.sort(key=lambda x: (x["age_min"] is None, x["age_min"] if x["age_min"] is not None else 999999))

    return {
        "scouted_at_utc": now.isoformat(),
        "source": "playwright",
        "candidates": candidates,
    }
