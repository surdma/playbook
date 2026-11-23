"""Playwright VPS-ready candidate collector sharing collectors.base utilities."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.domain.exceptions import BrowserUnavailableError


def collect_playwright_candidates(*, storage_state: str | None = None) -> dict[str, Any]:
    """Run headless Playwright collection (optional dependency for VPS environments)."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except ImportError as exc:
        raise BrowserUnavailableError(
            "Playwright is not installed. Use `--source cdp` locally or install playwright on VPS."
        ) from exc

    now = datetime.now(timezone.utc)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(storage_state=storage_state) if storage_state else browser.new_context()
        page = context.new_page()
        page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=30_000)
        browser.close()
    return {"scouted_at_utc": now.isoformat(), "source": "playwright", "candidates": []}
