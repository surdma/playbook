"""AuraVibe FastAPI Control Panel & Local API.

Run:
    python -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8765 --reload
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from playbook.sync_live_state import load_live_cache, snowflake_to_utc, sync_queue_file

ROOT_DIR = Path(__file__).resolve().parent.parent
AGENT_BROWSER_BIN = shutil.which("agent-browser") or "agent-browser"
CONFIG_PATH = ROOT_DIR / "auravibe_config.json"
AURAVIBE_DIR = ROOT_DIR / "auravibe"
THEBUZTER_DIR = ROOT_DIR / "thebuzter"
USED_IDS_PATH = ROOT_DIR / "used_ids.txt"
SEED_ACCOUNTS_PATH = ROOT_DIR / "playbook" / "seed_accounts.json"
DASHBOARD_HTML = Path(__file__).resolve().parent / "index.html"
DASHBOARD_HTML_V2 = Path(__file__).resolve().parent / "index_v2.html"
DEFAULT_CONFIG: dict[str, Any] = {
    "account": "surdma",
    "user_id": "4143323021",
    "mode": "on-demand",
    "niche_lock": True,
    "browser": {
        "tool": "agent-browser",
        "session": "auravibe-b225eeac6ef5",
        "auto_connect": True,
        "pin_tab": True,
        "tab_hint": "t4",
        "target_url": "https://x.com/home",
        "isolated_browser_allowed": False,
    },
    "headless_mode": True,
    "autonomous_mode": False,
    "autonomous_controls": {
        "auto_reply": True,
        "auto_quote": False,
        "auto_like": True,
        "auto_original": False,
        "stagger_minutes": 12,
    },
}

app = FastAPI(title="AuraVibe Control Panel", version="1.1.0")


@app.middleware("http")
async def disable_browser_cache(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        CONFIG_PATH.write_text(json.dumps(DEFAULT_CONFIG, indent=2) + "\n", encoding="utf-8")
        return json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        merged = json.loads(json.dumps(DEFAULT_CONFIG))
        merged.update(data)
        if "browser" in data and isinstance(data["browser"], dict):
            merged["browser"].update(data["browser"])
        if "autonomous_controls" in data and isinstance(data["autonomous_controls"], dict):
            merged["autonomous_controls"].update(data["autonomous_controls"])
        return merged
    except Exception:
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(cfg: dict[str, Any]) -> dict[str, Any]:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return cfg


def build_intent_link(
    action_type: str,
    text: str = "",
    tweet_id: str | None = None,
    thread_url: str | None = None,
) -> str:
    enc = lambda s: quote(s, safe="")
    if action_type == "reply":
        if not tweet_id:
            raise ValueError("tweet_id is required for reply intent")
        return f"https://x.com/intent/post?in_reply_to={tweet_id}&text={enc(text)}"
    if action_type == "quote":
        if not thread_url:
            raise ValueError("thread_url is required for quote intent")
        return f"https://x.com/intent/post?text={enc(text + ' ' + thread_url)}"
    if action_type == "original":
        return f"https://x.com/intent/post?text={enc(text)}"
    if action_type == "like":
        if not tweet_id:
            raise ValueError("tweet_id is required for like intent")
        return f"https://x.com/intent/like?tweet_id={tweet_id}"
    if action_type == "repost":
        if not tweet_id:
            raise ValueError("tweet_id is required for repost intent")
        return f"https://x.com/intent/retweet?tweet_id={tweet_id}"
    raise ValueError(f"Unsupported action_type: {action_type}")


def safe_queue_path(filename: str) -> Path:
    if "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Invalid queue filename")
    path = AURAVIBE_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Queue file not found: {filename}")
    return path


def run_agent_browser(args: list[str], timeout: int = 20) -> tuple[int, str, str]:
    cfg = load_config()
    session = cfg["browser"]["session"]
    cmd = [AGENT_BROWSER_BIN, "--session", session, "--auto-connect"]
    if cfg["browser"].get("pin_tab", True):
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
            cwd=str(ROOT_DIR),
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", "agent-browser CLI not found in PATH"
    except subprocess.TimeoutExpired:
        return 124, "", "agent-browser command timed out"


class AutonomousControlsUpdate(BaseModel):
    auto_reply: bool | None = None
    auto_quote: bool | None = None
    auto_like: bool | None = None
    auto_original: bool | None = None
    stagger_minutes: int | None = Field(default=None, ge=5, le=60)


class ConfigUpdate(BaseModel):
    mode: str | None = None
    niche_lock: bool | None = None
    headless_mode: bool | None = None
    autonomous_mode: bool | None = None
    autonomous_controls: AutonomousControlsUpdate | None = None


class ItemStatusUpdate(BaseModel):
    status: Literal["unsent", "sent", "skipped"]
    text: str | None = None


class LikeStatusUpdate(BaseModel):
    status: Literal["unsent", "done"]


class IntentRequest(BaseModel):
    type: Literal["reply", "quote", "original", "like", "repost"]
    text: str = ""
    tweet_id: str | None = None
    thread_url: str | None = None


class ExecuteRequest(BaseModel):
    tap_link: str
    open_in_new_tab: bool = True


class SyncRequest(BaseModel):
    force: bool = True
    verify_cdp: bool = False


@app.get("/")
def serve_dashboard() -> FileResponse:
    return FileResponse(DASHBOARD_HTML)


@app.get("/v2/")
def serve_dashboard_v2() -> FileResponse:
    return FileResponse(DASHBOARD_HTML_V2)


@app.get("/api/state")
def get_state() -> dict[str, Any]:
    AURAVIBE_DIR.mkdir(parents=True, exist_ok=True)
    THEBUZTER_DIR.mkdir(parents=True, exist_ok=True)
    cfg = load_config()

    queue_files = sorted(
        [p.name for p in AURAVIBE_DIR.glob("postqueue_*.json")],
        reverse=True,
    )
    report_files = sorted(
        [p.name for p in AURAVIBE_DIR.glob("report_*.md")],
        reverse=True,
    )
    used_count = 0
    if USED_IDS_PATH.exists():
        used_count = len([line for line in USED_IDS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()])

    return {
        "config": cfg,
        "queues": queue_files,
        "reports": report_files,
        "used_ids_count": used_count,
        "server_time_utc": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/config")
def update_config(payload: ConfigUpdate) -> dict[str, Any]:
    cfg = load_config()
    if payload.mode is not None:
        cfg["mode"] = payload.mode
    if payload.niche_lock is not None:
        cfg["niche_lock"] = payload.niche_lock
    if payload.headless_mode is not None:
        cfg["headless_mode"] = payload.headless_mode
    if payload.autonomous_mode is not None:
        cfg["autonomous_mode"] = payload.autonomous_mode
    if payload.autonomous_controls is not None:
        updates = payload.autonomous_controls.model_dump(exclude_none=True)
        cfg["autonomous_controls"].update(updates)
    return {"ok": True, "config": save_config(cfg)}


def _parse_metric_num(raw: Any) -> int | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return int(raw)
    text = str(raw).strip()
    if not text:
        return None
    # Handle DOM scrape artifacts like "16\n17" -> take last token
    parts = [p.strip() for p in text.splitlines() if p.strip()]
    token = parts[-1] if parts else text
    token = token.replace(",", "").upper()
    m = re.match(r"^(\d+(?:\.\d+)?)([KMB])?$", token)
    if not m:
        return None
    val = float(m.group(1))
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(m.group(2) or "", 1)
    return int(val * mult)


def _format_compact_num(n: int | None) -> str:
    if n is None:
        return "—"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".rstrip("0").rstrip(".")
    if n >= 1_000:
        return f"{n / 1_000:.1f}K".replace(".0K", "K")
    return str(n)


def _extract_display_name(header: str | None, handle: str) -> str:
    if not header:
        return handle
    cleaned = header.split("·")[0].strip()
    at_idx = cleaned.lower().find(f"@{handle.lower()}")
    if at_idx > 0:
        name = cleaned[:at_idx].strip()
        if name:
            return name
    return handle


def _load_enrichment_sources() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
    candidates_by_id: dict[str, dict[str, Any]] = {}
    cand_path = AURAVIBE_DIR / "candidates_live.json"
    if cand_path.exists():
        try:
            raw = json.loads(cand_path.read_text(encoding="utf-8"))
            for c in raw.get("candidates", []):
                tid = str(c.get("tweet_id") or "")
                if tid:
                    candidates_by_id[tid] = c
        except Exception:
            pass

    threads_by_url: dict[str, dict[str, Any]] = {}
    thread_path = AURAVIBE_DIR / "thread_replies_live.json"
    if thread_path.exists():
        try:
            raw_t = json.loads(thread_path.read_text(encoding="utf-8"))
            for url, entries in raw_t.items():
                if isinstance(entries, list) and entries:
                    threads_by_url[url] = entries[0]
        except Exception:
            pass

    seeds: dict[str, Any] = {}
    if SEED_ACCOUNTS_PATH.exists():
        try:
            seeds = json.loads(SEED_ACCOUNTS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    return candidates_by_id, threads_by_url, seeds, load_live_cache()


def _compute_live_age_min(
    posted_at_utc: str | None,
    tweet_id: str | None,
    fallback_age_min: int | None,
) -> int | None:
    dt = None
    if posted_at_utc:
        try:
            dt = datetime.fromisoformat(str(posted_at_utc).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception:
            dt = None
    if dt is None and tweet_id:
        dt = snowflake_to_utc(tweet_id)
    if dt is not None:
        return max(0, int((datetime.now(timezone.utc) - dt).total_seconds() // 60))
    return fallback_age_min


def _resolve_cohort(handle: str, feed_source: str | None, seeds: dict[str, Any]) -> tuple[str, bool]:
    hl = handle.lower().lstrip("@")
    cohort_map = [
        ("ai_dev_large", "AI / Dev Leader"),
        ("crypto_web3_large", "Crypto / Web3 Media"),
        ("naija_tech", "Naija Tech"),
        ("thebuzter_tier_a", "Tier A Mutual"),
        ("thebuzter_tier_b", "Tier B Network"),
        ("thebuzter_tier_c", "Tier C Reach"),
    ]
    cohort = None
    for key, label in cohort_map:
        if any(str(h).lower() == hl for h in seeds.get(key, [])):
            cohort = label
            break
    if not cohort:
        source_labels = {
            "following": "Following Feed",
            "naija_tech": "Naija Tech",
            "crypto_web3": "Crypto / Web3",
            "for_you": "For You Discovery",
        }
        cohort = source_labels.get(feed_source or "", "Discovered Account")
    prior = any(str(h).lower() == hl for h in seeds.get("used_in_queues_nov10_21", []))
    return cohort, prior


def _parse_age_note_metrics(age_note: str | None) -> tuple[int | None, int | None]:
    if not age_note:
        return None, None
    views = None
    replies = None
    mv = re.search(r"(\d+(?:\.\d+)?[KMB]?)\s+views", age_note, flags=re.I)
    if mv:
        views = _parse_metric_num(mv.group(1))
    mr = re.search(r"(\d+(?:\.\d+)?[KMB]?)\s+repl(?:y|ies)", age_note, flags=re.I)
    if mr:
        replies = _parse_metric_num(mr.group(1))
    return views, replies


def _build_draft_variants(item: dict[str, Any]) -> list[dict[str, Any]]:
    raw_variants = item.get("variants")
    item_type = item.get("type") or "reply"
    tweet_id = item.get("tweet_id")
    thread_url = item.get("thread_url")
    base_text = str(item.get("text") or "").strip()

    default_tones = ("Raw Field Notes", "Dry / Deadpan Wit", "Gist & Banter")
    out: list[dict[str, Any]] = []
    if isinstance(raw_variants, list) and raw_variants:
        for idx, v in enumerate(raw_variants[:3]):
            fallback_angle = default_tones[min(idx, len(default_tones) - 1)]
            if isinstance(v, str):
                v_text = v.strip()
                v_label = f"Option {idx + 1}"
                v_angle = fallback_angle
            elif isinstance(v, dict):
                v_text = str(v.get("text") or "").strip()
                v_label = str(v.get("label") or f"Option {idx + 1}")
                v_angle = str(v.get("angle") or fallback_angle)
            else:
                continue
            if not v_text:
                continue
            try:
                v_link = build_intent_link(item_type, text=v_text, tweet_id=tweet_id, thread_url=thread_url)
            except ValueError:
                v_link = item.get("tap_link") or ""
            out.append({"label": v_label, "angle": v_angle, "text": v_text, "tap_link": v_link})

    if not out and base_text:
        try:
            v_link = build_intent_link(item_type, text=base_text, tweet_id=tweet_id, thread_url=thread_url)
        except ValueError:
            v_link = item.get("tap_link") or ""
        out.append({"label": "Option 1", "angle": default_tones[0], "text": base_text, "tap_link": v_link})
    return out


def _enrich_item(
    item: dict[str, Any],
    candidates_by_id: dict[str, dict[str, Any]],
    threads_by_url: dict[str, dict[str, Any]],
    seeds: dict[str, Any],
    live_cache: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    enriched = dict(item)
    item_type = enriched.get("type") or "reply"
    handle = str(enriched.get("handle") or "surdma").lstrip("@")
    tid = str(enriched.get("tweet_id") or "")
    turl = str(enriched.get("thread_url") or "")

    cand = candidates_by_id.get(tid) or {}
    thread_root = threads_by_url.get(turl) or {}
    live_entry = (live_cache or {}).get(tid) or {}

    if item_type == "original" and not tid:
        enriched["author_intel"] = {
            "display_name": "surdma",
            "handle": "surdma",
            "cohort": "Your Account",
            "feed_source": "original",
            "prior_engaged": True,
            "followers": enriched.get("followers"),
        }
        enriched["source_tweet"] = None
        enriched["thread_intel"] = None
        enriched["draft_variants"] = _build_draft_variants(enriched)
        return enriched

    feed_source = cand.get("source")
    cohort, prior = _resolve_cohort(handle, feed_source, seeds)
    display_name = live_entry.get("display_name") or _extract_display_name(
        thread_root.get("user") or cand.get("user_header"),
        handle,
    )

    cand_metrics = cand.get("metrics") or {}
    thread_metrics = thread_root.get("metrics") or {}
    note_views, note_replies = _parse_age_note_metrics(enriched.get("age_note") or enriched.get("context"))

    views_num = _parse_metric_num(cand_metrics.get("views"))
    if views_num is None:
        views_num = note_views
    likes_num = _parse_metric_num(live_entry.get("likes_num"))
    if likes_num is None:
        likes_num = _parse_metric_num(thread_metrics.get("like"))
    if likes_num is None:
        likes_num = _parse_metric_num(cand_metrics.get("like"))
    replies_num = _parse_metric_num(live_entry.get("replies_num"))
    if replies_num is None:
        replies_num = _parse_metric_num(thread_metrics.get("reply"))
    if replies_num is None:
        replies_num = _parse_metric_num(cand_metrics.get("reply"))
    if replies_num is None:
        replies_num = note_replies
    retweets_num = _parse_metric_num(thread_metrics.get("retweet"))
    if retweets_num is None:
        retweets_num = _parse_metric_num(cand_metrics.get("retweet"))

    posted_at_utc = live_entry.get("created_at") or enriched.get("posted_at_utc") or cand.get("datetime")
    fallback_age = enriched.get("age_when_found_min")
    if fallback_age is None:
        fallback_age = cand.get("age_min")
    age_min = _compute_live_age_min(posted_at_utc, tid, fallback_age)
    if age_min is not None:
        enriched["flag_over_45"] = age_min > 45

    # Compute 0-100 sub-scores for decision clarity
    if age_min is None:
        freshness_score = 65
    elif age_min <= 10:
        freshness_score = 96
    elif age_min <= 20:
        freshness_score = 86
    elif age_min <= 35:
        freshness_score = 72
    elif age_min <= 45:
        freshness_score = 54
    else:
        freshness_score = 28

    if replies_num is None:
        openness_score = 75
    elif replies_num <= 8:
        openness_score = 95
    elif replies_num <= 20:
        openness_score = 84
    elif replies_num <= 40:
        openness_score = 66
    else:
        openness_score = 38

    v = views_num or 0
    l = likes_num or 0
    if v >= 10_000 or l >= 60:
        traction_score = 92
    elif v >= 3_000 or l >= 20:
        traction_score = 78
    elif v >= 1_000 or l >= 8:
        traction_score = 64
    elif age_min is not None and age_min <= 5:
        traction_score = 70  # Breaking post — too early for high views yet
    else:
        traction_score = 45

    quality_score = int(round(freshness_score * 0.40 + openness_score * 0.35 + traction_score * 0.25))
    if enriched.get("flag_over_45"):
        quality_score = min(quality_score, 58)

    if quality_score >= 82:
        grade = "Prime Window"
        grade_tone = "prime"
    elif quality_score >= 68:
        grade = "Strong"
        grade_tone = "strong"
    elif quality_score >= 52:
        grade = "Moderate"
        grade_tone = "moderate"
    else:
        grade = "Stale / Risky"
        grade_tone = "stale"

    # Concise decision verdict
    verdict_parts = []
    if age_min is not None:
        if age_min <= 5:
            verdict_parts.append(f"Breaking ({age_min}m)")
        elif age_min <= 20:
            verdict_parts.append(f"Fresh ({age_min}m)")
        elif age_min <= 45:
            verdict_parts.append(f"Active ({age_min}m)")
        else:
            verdict_parts.append(f"Aging ({age_min}m)")
    if replies_num is not None:
        if replies_num <= 12:
            verdict_parts.append(f"wide-open thread ({replies_num} replies)")
        elif replies_num <= 35:
            verdict_parts.append(f"active discussion ({replies_num} replies)")
        else:
            verdict_parts.append(f"crowded thread ({replies_num} replies)")
    if views_num is not None and views_num >= 1_000:
        verdict_parts.append(f"{_format_compact_num(views_num)} views")
    verdict = " · ".join(verdict_parts) if verdict_parts else (enriched.get("age_note") or "In-niche target")

    raw_tweet_text = thread_root.get("text") or cand.get("text")
    if raw_tweet_text:
        # Rejoin X DOM innerText artifacts where @mentions, $cashtags, #tags, or URLs get split onto their own lines
        cleaned_t = raw_tweet_text.strip()
        cleaned_t = re.sub(r"\n+([@$#][A-Za-z0-9_]+)\n+", r" \1 ", cleaned_t)
        cleaned_t = re.sub(r"([@$#][A-Za-z0-9_]+)\s+('s\b|[.,!?;:])", r"\1\2", cleaned_t)
        cleaned_t = re.sub(r"https?://\s*\n\s*", "https://", cleaned_t)
        cleaned_t = re.sub(r"\n{3,}", "\n\n", cleaned_t)
        raw_tweet_text = cleaned_t.strip()

    enriched["author_intel"] = {
        "display_name": display_name,
        "handle": handle,
        "cohort": cohort,
        "feed_source": feed_source,
        "prior_engaged": prior,
        "followers": enriched.get("followers"),
    }
    enriched["source_tweet"] = {
        "text": raw_tweet_text,
        "posted_at_lagos": enriched.get("posted_at_lagos"),
        "posted_at_utc": enriched.get("posted_at_utc") or cand.get("datetime"),
        "url": turl or cand.get("url"),
    }
    # Compute velocity & saturation intelligence
    views_per_min = None
    if views_num is not None and age_min is not None and age_min > 0:
        views_per_min = int(round(views_num / max(age_min, 1)))

    engagement_rate = None
    if views_num and views_num > 0 and (likes_num is not None or replies_num is not None):
        eng_total = (likes_num or 0) + (replies_num or 0) + (retweets_num or 0)
        engagement_rate = round((eng_total / views_num) * 100, 2)

    if replies_num is None:
        saturation_label = "Unknown"
    elif replies_num <= 12:
        saturation_label = "Wide Open"
    elif replies_num <= 35:
        saturation_label = "Active"
    else:
        saturation_label = "Crowded"

    if age_min is None:
        freshness_label = "Unknown"
    elif age_min <= 5:
        freshness_label = "Breaking"
    elif age_min <= 20:
        freshness_label = "Prime"
    elif age_min <= 45:
        freshness_label = "Active"
    else:
        freshness_label = "Stale"

    enriched["thread_intel"] = {
        "views": _format_compact_num(views_num),
        "views_num": views_num,
        "likes": _format_compact_num(likes_num),
        "likes_num": likes_num,
        "replies": _format_compact_num(replies_num),
        "replies_num": replies_num,
        "retweets": _format_compact_num(retweets_num),
        "retweets_num": retweets_num,
        "age_min": age_min,
        "age_when_found_min": enriched.get("age_when_found_min"),
        "synced_at_utc": live_entry.get("synced_at_utc"),
        "views_per_min": _format_compact_num(views_per_min) if views_per_min is not None else "—",
        "views_per_min_num": views_per_min,
        "engagement_rate": f"{engagement_rate:.1f}%" if engagement_rate is not None else "—",
        "saturation_label": saturation_label,
        "freshness_label": freshness_label,
        "quality_score": quality_score,
        "grade": grade,
        "grade_tone": grade_tone,
        "freshness_score": freshness_score,
        "openness_score": openness_score,
        "traction_score": traction_score,
        "verdict": verdict,
    }
    enriched["draft_variants"] = _build_draft_variants(enriched)
    return enriched


def _parse_send_minutes(value: Any) -> int | None:
    """Parse a HH:MM send slot into minutes since midnight."""
    m = re.match(r"^\s*(\d{1,2}):(\d{2})", str(value or ""))
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def _growth_tier(score: int) -> tuple[str, str]:
    if score >= 80:
        return "Prime Signal", "prime"
    if score >= 66:
        return "Strong", "strong"
    if score >= 50:
        return "Moderate", "moderate"
    return "Low / Risky", "stale"


def _growth_priority_for(
    item: dict[str, Any],
    handle_counts: dict[str, int],
    gap_minutes: int | None,
) -> dict[str, Any] | None:
    """Score how much a reply here can grow @surdma, net of risk.

    Growth potential = audience reach + reply opportunity + freshness +
    momentum + human fit. Risk (age, saturation, repeat authors, tight
    cadence, dead threads) is subtracted so bot-flag / wasted-effort
    targets sink instead of ranking high on raw reach alone.
    """
    ti = item.get("thread_intel")
    if not ti:
        return None

    ai = item.get("author_intel") or {}
    handle = str(ai.get("handle") or item.get("handle") or "").lstrip("@").lower()

    views = ti.get("views_num")
    likes = ti.get("likes_num") or 0
    replies = ti.get("replies_num")
    age = ti.get("age_min")
    followers = item.get("followers") or ai.get("followers") or 0

    # 1. Reach ceiling (0-30): how big is the audience we borrow
    if followers >= 100_000:
        reach = 30
    elif followers >= 50_000:
        reach = 26
    elif followers >= 10_000:
        reach = 21
    elif followers >= 3_000:
        reach = 16
    elif followers >= 1_000:
        reach = 11
    elif followers:
        reach = 7
    else:
        reach = 6  # unknown, judge by views instead
    if views:
        if views >= 100_000:
            reach += 4
        elif views >= 25_000:
            reach += 3
        elif views >= 8_000:
            reach += 2
        elif views >= 2_000:
            reach += 1
    reach = min(30, reach)

    # 2. Reply opportunity (0-25): fewer replies = our reply sits near the top
    if replies is None:
        opportunity = 17
    elif replies <= 5:
        opportunity = 25
    elif replies <= 12:
        opportunity = 22
    elif replies <= 25:
        opportunity = 16
    elif replies <= 50:
        opportunity = 9
    else:
        opportunity = 4
    if views and replies and (replies / views) > 0.02:
        opportunity -= 4  # reply pile-up relative to reach
    opportunity = max(0, opportunity)

    # 3. Freshness (0-20): age decay, the main staleness signal
    if age is None:
        fresh = 13
    elif age <= 5:
        fresh = 20
    elif age <= 10:
        fresh = 18
    elif age <= 20:
        fresh = 15
    elif age <= 30:
        fresh = 11
    elif age <= 45:
        fresh = 7
    elif age <= 90:
        fresh = 3
    else:
        fresh = 0

    # 4. Momentum (0-15): views per minute + like velocity
    vpm = ti.get("views_per_min_num") or 0
    if vpm >= 500:
        momentum = 15
    elif vpm >= 200:
        momentum = 13
    elif vpm >= 80:
        momentum = 10
    elif vpm >= 30:
        momentum = 7
    elif likes >= 20:
        momentum = 6
    elif likes >= 5:
        momentum = 4
    else:
        momentum = 2
    if views and age and age <= 20 and (likes / views) >= 0.01:
        momentum = min(15, momentum + 2)

    # 5. Human fit (0-10): warm relationships read as natural, repeats read as bot
    fit = 4
    if ai.get("prior_engaged"):
        fit += 3
    cohort = str(ai.get("cohort") or "")
    if cohort and cohort != "Unknown":
        fit += 1
    if item.get("context") or item.get("text"):
        fit += 1
    if handle_counts.get(handle, 0) > 1:
        fit -= 3
    fit = max(0, min(10, fit))

    base = reach + opportunity + fresh + momentum + fit

    # Risk penalties: staleness, saturation, bot-shaped patterns, dead threads
    risk = 0
    flags: list[str] = []
    if age is not None and age > 90:
        risk += 22
        flags.append(f"{age}m stale")
    elif age is not None and age > 45:
        risk += 10
        flags.append(f"{age}m old")
    if replies is not None and replies > 80:
        risk += 14
        flags.append(f"crowded {replies} replies")
    elif replies is not None and replies > 50:
        risk += 8
        flags.append(f"crowded {replies} replies")
    if handle_counts.get(handle, 0) > 1:
        risk += 10
        flags.append("author repeated in batch")
    if gap_minutes is not None and gap_minutes < 10:
        risk += 8 if gap_minutes < 6 else 4
        flags.append(f"{gap_minutes}m send gap")
    if age is not None and age > 25 and likes < 5:
        risk += 6
        flags.append("low engagement")
    if not views:
        risk += 3
        flags.append("views unknown")

    score = max(0, min(100, int(round(base - risk))))
    grade, tone = _growth_tier(score)

    if handle_counts.get(handle, 0) > 1:
        bot_safety = "Repeat author: vary targets"
    elif gap_minutes is not None and gap_minutes < 10:
        bot_safety = f"Tight cadence ({gap_minutes}m)"
    else:
        bot_safety = "Human spacing OK"

    return {
        "score": score,
        "grade": grade,
        "tone": tone,
        "base": int(round(base)),
        "risk": risk,
        "risk_flags": flags,
        "bot_safety": bot_safety,
        "components": {
            "reach": reach,
            "opportunity": opportunity,
            "freshness": fresh,
            "momentum": momentum,
            "fit": fit,
        },
        "why": f"Reach {reach} + Open {opportunity} + Fresh {fresh} + Momentum {momentum} + Fit {fit} - Risk {risk}",
    }


def _apply_growth_priority(items: list[dict[str, Any]]) -> None:
    """Attach a batch-aware growth priority score to every enriched item."""
    handles: dict[str, int] = {}
    for item in items:
        ai = item.get("author_intel") or {}
        h = str(ai.get("handle") or item.get("handle") or "").lstrip("@").lower()
        if h:
            handles[h] = handles.get(h, 0) + 1

    timed = sorted(
        (item for item in items if _parse_send_minutes(item.get("send_at")) is not None),
        key=lambda i: _parse_send_minutes(i.get("send_at")) or 0,
    )
    prev_minutes: int | None = None
    gaps: dict[int, int | None] = {}
    for item in timed:
        minutes = _parse_send_minutes(item.get("send_at"))
        gaps[id(item)] = None if prev_minutes is None else minutes - prev_minutes
        prev_minutes = minutes

    for item in items:
        item["growth"] = _growth_priority_for(item, handles, gaps.get(id(item)))


@app.get("/api/queue/{filename}")
def get_queue(filename: str, live: bool = True, force: bool = False) -> dict[str, Any]:
    path = safe_queue_path(filename)
    sync_meta = None
    if live:
        try:
            sync_meta = sync_queue_file(path, force_metrics=force, verify_cdp=False)
        except Exception:
            sync_meta = None

    data = json.loads(path.read_text(encoding="utf-8"))

    candidates_by_id, threads_by_url, seeds, live_cache = _load_enrichment_sources()
    if isinstance(data.get("queue"), list):
        data["queue"] = [_enrich_item(i, candidates_by_id, threads_by_url, seeds, live_cache) for i in data["queue"]]
    if isinstance(data.get("spare_replies_and_quotes"), list):
        data["spare_replies_and_quotes"] = [
            _enrich_item(i, candidates_by_id, threads_by_url, seeds, live_cache)
            for i in data["spare_replies_and_quotes"]
        ]

    for key in ("queue", "spare_replies_and_quotes"):
        if isinstance(data.get(key), list):
            _apply_growth_priority(data[key])

    # Look for matching markdown report (postqueue_X.json -> report_X.md)
    report_name = filename.replace("postqueue_", "report_").replace(".json", ".md")
    report_path = AURAVIBE_DIR / report_name
    report_md = report_path.read_text(encoding="utf-8") if report_path.exists() else None

    return {
        "filename": filename,
        "data": data,
        "report_filename": report_name if report_md is not None else None,
        "report_md": report_md,
        "sync_meta": sync_meta,
    }


@app.post("/api/queue/{filename}/sync")
def sync_queue(filename: str, payload: SyncRequest) -> dict[str, Any]:
    """Zero-token deterministic live metric refresh & optional @surdma CDP reply verification."""
    path = safe_queue_path(filename)
    try:
        result = sync_queue_file(path, force_metrics=payload.force, verify_cdp=payload.verify_cdp)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Live sync failed: {exc}") from exc


@app.post("/api/queue/{filename}/item/{item_n}")
def update_queue_item(filename: str, item_n: int, payload: ItemStatusUpdate) -> dict[str, Any]:
    path = safe_queue_path(filename)
    data = json.loads(path.read_text(encoding="utf-8"))

    updated_item = None
    for item in data.get("queue", []):
        if item.get("n") == item_n:
            item["item_status"] = payload.status
            item["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
            if payload.text is not None and payload.text != item.get("text"):
                item["text"] = payload.text
                try:
                    item["tap_link"] = build_intent_link(
                        item.get("type", "original"),
                        text=payload.text,
                        tweet_id=item.get("tweet_id"),
                        thread_url=item.get("thread_url"),
                    )
                except ValueError:
                    pass
            updated_item = item
            break

    if updated_item is None:
        raise HTTPException(status_code=404, detail=f"Item #{item_n} not found in {filename}")

    # Update overall queue status
    statuses = [i.get("item_status", "unsent") for i in data.get("queue", [])]
    if statuses and all(s in ("sent", "skipped") for s in statuses):
        data["status"] = "completed"
    elif any(s == "sent" for s in statuses):
        data["status"] = "in_progress"
    else:
        data["status"] = "unsent"

    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"ok": True, "item": updated_item, "queue_status": data["status"]}


@app.post("/api/queue/{filename}/like/{tweet_id}")
def update_like_status(filename: str, tweet_id: str, payload: LikeStatusUpdate) -> dict[str, Any]:
    path = safe_queue_path(filename)
    data = json.loads(path.read_text(encoding="utf-8"))

    found = None
    for like in data.get("likes", []):
        if str(like.get("tweet_id")) == str(tweet_id):
            like["status"] = payload.status
            found = like
            break

    if found is None:
        raise HTTPException(status_code=404, detail=f"Like target {tweet_id} not found")

    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"ok": True, "like": found}


@app.post("/api/intent/build")
def api_build_intent(payload: IntentRequest) -> dict[str, Any]:
    try:
        link = build_intent_link(
            payload.type,
            text=payload.text,
            tweet_id=payload.tweet_id,
            thread_url=payload.thread_url,
        )
        return {"ok": True, "tap_link": link}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/browser/check")
def check_browser_attachment() -> dict[str, Any]:
    cfg = load_config()
    code_url, out_url, err_url = run_agent_browser(["get", "url"])
    code_title, out_title, err_title = run_agent_browser(["get", "title"])
    attached = code_url == 0 and bool(out_url)
    return {
        "attached": attached,
        "session": cfg["browser"]["session"],
        "mode": "--auto-connect --pin-tab",
        "headless_mode": cfg["headless_mode"],
        "url": out_url if code_url == 0 else None,
        "title": out_title if code_title == 0 else None,
        "error": (err_url or err_title) if not attached else None,
    }


@app.post("/api/browser/execute")
def execute_in_attached_chrome(payload: ExecuteRequest) -> dict[str, Any]:
    """Open a prefilled X intent link directly inside @surdma's attached Chrome CDP session."""
    if not payload.tap_link.startswith("https://x.com/"):
        raise HTTPException(status_code=400, detail="Only https://x.com/ links are permitted")

    import base64
    js = (
        f"window.open({json.dumps(payload.tap_link)}, '_blank', 'noopener,noreferrer'); true"
        if payload.open_in_new_tab
        else f"window.location.href = {json.dumps(payload.tap_link)}; true"
    )
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    code, out, err = run_agent_browser(["eval", "-b", b64], timeout=25)
    if code != 0:
        raise HTTPException(status_code=500, detail=err or out or "Failed to open link in attached Chrome")

    return {
        "ok": True,
        "opened": payload.tap_link,
        "headless_mode": load_config()["headless_mode"],
        "output": out,
    }
