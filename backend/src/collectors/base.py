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
