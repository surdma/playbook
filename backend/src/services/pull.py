"""Live queue pull (crawl -> score -> draft -> purge old -> persist) and 1h TTL purge."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from src.collectors.api import collect_api_candidates
from src.collectors.base import parse_iso_utc
from src.collectors.cdp import collect_cdp_candidates
from src.collectors.playwright import collect_playwright_candidates
from src.config import RESOURCES_DIR, Settings, get_settings
from src.db.models import BatchORM
from src.domain.constants import AURAVIBE_TONES, DEFAULT_TONE_LABELS, LAGOS_TZ
from src.domain.exceptions import InvalidActionError
from src.repositories.authors import AuthorRepository
from src.repositories.batches import BatchRepository
from src.repositories.events import EventRepository
from src.repositories.items import ItemRepository
from src.repositories.metrics import MetricSnapshotRepository
from src.repositories.settings import SettingsRepository
from src.repositories.used_ids import UsedIdRepository
from src.services.composer_ai import humanize_local_text, resolve_provider_config
from src.services.drafting import build_intent_link, normalize_draft_variants
from src.services.enrichment import load_seed_accounts, resolve_cohort
from src.services.scoring import score_candidate_row


def purge_stale_batches(
    session: Session,
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> list[int]:
    """Auto-purge any batches older than `settings.queue_max_age_minutes` (default 60m)."""
    cfg = settings or get_settings()
    batch_repo = BatchRepository(session)
    purged_ids = batch_repo.purge_expired(
        max_age_minutes=cfg.queue_max_age_minutes,
        now=now,
    )
    if purged_ids:
        EventRepository(session).record(
            action="batches_purged",
            detail=(
                f"Auto-purged {len(purged_ids)} expired batch(es) "
                f"(> {cfg.queue_max_age_minutes}m): {purged_ids}"
            ),
        )
        session.commit()
    return purged_ids


def _format_lagos_hm(dt_utc: datetime | None) -> str | None:
    if dt_utc is None:
        return None
    return dt_utc.astimezone(LAGOS_TZ).strftime("%H:%M WAT")


def _draft_local_variants(handle: str, source_text: str) -> list[dict[str, str]]:
    """Fast, deterministic @surdma-voice reply starters picking 3 dynamic tones out of 5."""
    clean = re.sub(r"https?://\S+", "", source_text or "").strip()
    lower = clean.lower()

    if any(k in lower for k in ("lagos", "naija", "nigeria", "naira", "omo", "wahala", "paystack", "mtn")):
        picks = [
            (
                "Gist & Banter",
                "you can always tell who has actually tested this on lagos network and who only ran it on localhost.",
            ),
            (
                "Sharp Vernacular / Pidgin Touch",
                "omo once real users enter the app on shaky network, all those clean assumptions go scatter immediately.",
            ),
            (
                "Dry / Deadpan Wit",
                "works smoothly in every demo until someone taps submit four times in traffic.",
            ),
        ]
    elif any(k in lower for k in ("payment", "webhook", "ledger", "payout", "settlement", "fintech")):
        picks = [
            (
                "Raw Field Notes",
                "the happy path is never the hard part here, it's duplicate webhooks arriving while your retry job is still running at 2am.",
            ),
            (
                "Dry / Deadpan Wit",
                "most payment bugs politely wait until a provider times out right after debiting the user.",
            ),
            (
                "Playful Provocation",
                "everyone talks about checkout ui until reconciliation has to explain why two webhooks settled one invoice.",
            ),
        ]
    elif any(k in lower for k in ("agent", "llm", "ai", "claude", "codex", "cursor", "prompt", "vibe")):
        picks = [
            (
                "Playful Provocation",
                "fast drafts are cheap now, the real bottleneck is still verifying weird edge cases nobody thought to prompt for.",
            ),
            (
                "Dry / Deadpan Wit",
                "agents happily finish the first 80% in ten minutes and leave you with a 3-hour race condition for the last 20%.",
            ),
            (
                "Raw Field Notes",
                "i still end up spending more time reading the diff and checking failure paths than writing the initial code.",
            ),
        ]
    elif any(k in lower for k in ("postgres", "sql", "db", "redis", "queue", "kafka", "backend", "api", "latency")):
        picks = [
            (
                "Raw Field Notes",
                "most backend outages trace back to missing timeouts or unbounded retries rather than whatever framework people are arguing about.",
            ),
            (
                "Playful Provocation",
                "boring data models age way better than clever abstractions the moment traffic stops being polite.",
            ),
            (
                "Dry / Deadpan Wit",
                "every 'we don't need rate limits yet' story has the exact same ending.",
            ),
        ]
    elif any(k in lower for k in ("startup", "founder", "ship", "launch", "users", "pricing", "mvp")):
        picks = [
            (
                "Gist & Banter",
                "five real users trying to break your flow will kill half the roadmap faster than any strategy doc.",
            ),
            (
                "Raw Field Notes",
                "distribution exposes product gaps way quicker than another quiet week polishing internals.",
            ),
            (
                "Dry / Deadpan Wit",
                "nothing humbles a neat launch plan like watching a real user miss the button you spent two days styling.",
            ),
        ]
    elif any(k in lower for k in ("crypto", "onchain", "wallet", "defi", "token", "solana", "eth", "btc")):
        picks = [
            (
                "Playful Provocation",
                "ux friction kills more good onchain products than smart contract bugs ever do.",
            ),
            (
                "Dry / Deadpan Wit",
                "if onboarding needs four steps and a gas lecture, normal people bounce before they even see the app.",
            ),
            (
                "Gist & Banter",
                "nobody outside crypto twitter wants to learn three new acronyms just to move money.",
            ),
        ]
    else:
        snippet = clean[:70].rstrip(" .,!?:;")
        if snippet:
            picks = [
                (
                    "Raw Field Notes",
                    "fair point on this, the real test is always how it holds up once real traffic and messy edge cases show up.",
                ),
                (
                    "Dry / Deadpan Wit",
                    "this is usually where the small operational details quietly ruin the clean theory.",
                ),
                (
                    "Gist & Banter",
                    "sounds simple on the timeline until you're the one maintaining it six months later.",
                ),
            ]
        else:
            picks = [
                (
                    "Raw Field Notes",
                    f"solid point @{handle}, the edge cases usually decide whether this survives in practice.",
                ),
                (
                    "Dry / Deadpan Wit",
                    "execution details tend to humble the headline take pretty quickly here.",
                ),
                (
                    "Gist & Banter",
                    "easy to nod along in theory, way messier once real users touch it.",
                ),
            ]

    return [
        {"label": f"Option {idx + 1}", "angle": angle, "text": humanize_local_text(txt)}
        for idx, (angle, txt) in enumerate(picks)
    ]


def _load_pull_system_prompt() -> str:
    """Load packaged SYSTEM_PROMPT.md for autonomous @surdma batch drafting."""
    prompt_path = RESOURCES_DIR / "prompts" / "SYSTEM_PROMPT.md"
    base = ""
    if prompt_path.exists():
        try:
            base = prompt_path.read_text(encoding="utf-8").strip()
        except Exception:
            base = ""
    if not base:
        base = (
            "You draft replies for @surdma (Sodiq, backend TypeScript/Node/NestJS engineer in Lagos). "
            "Voice: plain casual Nigerian English with earned Pidgin when it fits, asymmetric pacing, "
            "1-2 lines under 180 chars. STRICT RULES: NO em-dashes, NO hashtags, NO compliments, "
            "NO empty bait closers ('Thoughts?', 'Agree?', 'What are your thoughts?'), "
            "NO contrast clichés ('It's not X, it's Y', 'Stop doing X. Start doing Y.'), max 1 emoji, "
            "never invent fake metrics or claim Leja has shipped."
        )
    tone_names = ", ".join(t["label"] for t in AURAVIBE_TONES)
    return (
        f"{base}\n\n"
        "---\n"
        "BATCH DRAFTING OUTPUT CONTRACT:\n"
        f"For each target tweet, dynamically pick the 3 best tones out of these 5 ({tone_names}) "
        "based on the tweet's mood, trend, and context. NEVER use rigid Primary / Punchy / Builder labels.\n"
        'Return ONLY valid JSON: {"drafts": {"<tweet_id>": ['
        '{"label": "Option 1", "angle": "<chosen tone 1>", "text": "..."}, '
        '{"label": "Option 2", "angle": "<chosen tone 2>", "text": "..."}, '
        '{"label": "Option 3", "angle": "<chosen tone 3>", "text": "..."}]}}'
    )


def _draft_with_llm(candidates: list[dict[str, Any]]) -> tuple[dict[str, list[dict[str, str]]], str]:
    """Batch-draft 3 dynamic-tone @surdma reply variants per candidate via configured LLM, with local fallback."""
    cfg = resolve_provider_config()
    if not cfg.live or not candidates:
        return {}, f"{cfg.provider}:{cfg.model}"

    compact_targets = [
        {
            "tweet_id": str(c.get("tweet_id") or ""),
            "handle": str(c.get("handle") or ""),
            "text": str(c.get("text") or "")[:280],
        }
        for c in candidates
    ]
    system_prompt = _load_pull_system_prompt()
    user_prompt = (
        "For each tweet, read the mood/context and draft 3 distinct replies using the 3 best-fitting tones "
        f"out of the 5 AuraVibe tones:\n{json.dumps(compact_targets, ensure_ascii=False)}"
    )

    try:
        with httpx.Client(timeout=25.0) as client:
            if cfg.provider == "anthropic":
                resp = client.post(
                    cfg.base_url,
                    headers={
                        "x-api-key": cfg.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": cfg.model,
                        "max_tokens": 1800,
                        "system": system_prompt,
                        "messages": [{"role": "user", "content": user_prompt}],
                    },
                )
                resp.raise_for_status()
                raw_content = "".join(
                    block.get("text", "")
                    for block in (resp.json().get("content") or [])
                    if isinstance(block, dict)
                )
            else:
                headers = {
                    "Authorization": f"Bearer {cfg.api_key}",
                    "Content-Type": "application/json",
                }
                if cfg.provider == "openrouter":
                    headers["HTTP-Referer"] = "https://auravibe.local"
                    headers["X-Title"] = "AuraVibe Pull Queue"
                resp = client.post(
                    cfg.base_url,
                    headers=headers,
                    json={
                        "model": cfg.model,
                        "temperature": 0.7,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                raw_content = (
                    (resp.json().get("choices") or [{}])[0]
                    .get("message", {})
                    .get("content", "")
                )

        # Extract JSON block even if wrapped in markdown fences
        m = re.search(r"\{.*\}", raw_content, flags=re.S)
        parsed = json.loads(m.group(0) if m else raw_content)
        drafts_map = parsed.get("drafts") if isinstance(parsed, dict) else None
        if not isinstance(drafts_map, dict):
            return {}, "local:auravibe-voice-v1"

        cleaned: dict[str, list[dict[str, str]]] = {}
        for tid, raw_variants in drafts_map.items():
            if not isinstance(raw_variants, list):
                continue
            out_v: list[dict[str, str]] = []
            for idx, v in enumerate(raw_variants[:3]):
                if isinstance(v, dict) and str(v.get("text") or "").strip():
                    fallback_angle = DEFAULT_TONE_LABELS[min(idx, len(DEFAULT_TONE_LABELS) - 1)]
                    out_v.append(
                        {
                            "label": str(v.get("label") or f"Option {idx + 1}"),
                            "angle": str(v.get("angle") or fallback_angle),
                            "text": humanize_local_text(str(v["text"])),
                        }
                    )
            if out_v:
                cleaned[str(tid)] = out_v
        return cleaned, f"{cfg.provider}:{cfg.model}"
    except Exception:
        return {}, "local:auravibe-voice-v1"


def pull_live_queue(
    session: Session,
    *,
    source: str = "cdp",
    max_items: int = 8,
    weekend: bool = False,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Crawl live X candidates, score, draft, purge all old batches, and persist a fresh 1h queue."""
    cfg = settings or get_settings()
    app_cfg = SettingsRepository(session, cfg).get_all()
    browser_cfg = app_cfg.get("browser") or {}
    session_name = str(browser_cfg.get("session") or cfg.browser_session)
    niche_lock = bool(app_cfg.get("niche_lock", True))
    account = str(app_cfg.get("account") or cfg.account).lstrip("@")
    user_id = str(app_cfg.get("user_id") or cfg.user_id)
    stagger_min = int((app_cfg.get("autonomous_controls") or {}).get("stagger_minutes") or 12)

    if source == "cdp":
        collected = collect_cdp_candidates(session_name=session_name, settings=cfg)
    elif source == "api":
        collected = collect_api_candidates()
    elif source == "playwright":
        collected = collect_playwright_candidates()
    else:
        raise InvalidActionError(f"Unsupported collector source: {source}")

    raw_candidates = collected.get("candidates") or []
    now_utc = datetime.now(timezone.utc)
    now_lagos = now_utc.astimezone(LAGOS_TZ)

    used_repo = UsedIdRepository(session)
    used_ids = used_repo.list_all()
    seeds = load_seed_accounts(cfg.seed_accounts_path)

    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    seen_tids: set[str] = set()

    for row in raw_candidates:
        tid = str(row.get("tweet_id") or "").strip()
        if not tid or tid in seen_tids:
            continue
        seen_tids.add(tid)

        handle = str(row.get("handle") or "").lstrip("@")
        if handle.lower() == account.lower():
            dropped.append({**row, "filter_reason": "own account"})
            continue

        cohort, prior = resolve_cohort(handle, str(row.get("source") or source), seeds)
        enriched_row = {**row, "cohort": cohort, "prior_engaged": prior}
        ok, reason, sc, scored_row = score_candidate_row(
            enriched_row,
            now=now_utc,
            used_ids=used_ids,
            weekend=weekend,
            allow_crossover=not niche_lock,
        )
        scored_row["score"] = sc
        scored_row["filter_reason"] = reason
        if ok:
            kept.append(scored_row)
        else:
            dropped.append(scored_row)

    kept.sort(key=lambda r: int(r.get("score") or 0), reverse=True)

    # Cap per-handle repeats (max 1 in primary queue)
    primary_candidates: list[dict[str, Any]] = []
    spare_candidates: list[dict[str, Any]] = []
    handle_seen: set[str] = set()
    for row in kept:
        h_key = str(row.get("handle") or "").lstrip("@").lower()
        if len(primary_candidates) < max_items and h_key not in handle_seen:
            primary_candidates.append(row)
            handle_seen.add(h_key)
        elif len(spare_candidates) < 3:
            spare_candidates.append(row)

    all_draft_targets = primary_candidates + spare_candidates
    llm_drafts, draft_engine = _draft_with_llm(all_draft_targets)

    batch_repo = BatchRepository(session)
    item_repo = ItemRepository(session)
    author_repo = AuthorRepository(session)
    metrics_repo = MetricSnapshotRepository(session)
    event_repo = EventRepository(session)

    date_str = now_lagos.strftime("%Y-%m-%d")
    slot_str = f"pull_{now_lagos.strftime('%H%M')}"
    end_lagos = now_lagos + timedelta(minutes=cfg.queue_max_age_minutes)
    window_str = f"{now_lagos.strftime('%H:%M')}-{end_lagos.strftime('%H:%M')} Africa/Lagos"

    batch, _ = batch_repo.upsert(
        run="live-pull",
        date=date_str,
        slot=slot_str,
        window=window_str,
        account=account,
        user_id=user_id,
        status="unsent",
        note=(
            f"Live {source.upper()} pull: {len(primary_candidates)} queue, "
            f"{len(spare_candidates)} spares from {len(raw_candidates)} crawled "
            f"(auto-expires in {cfg.queue_max_age_minutes}m)"
        ),
        goal="Fresh in-niche replies pulled directly from live X timeline",
        report_md=None,
        imported_from=f"live_pull:{source}",
        created_at=now_utc,
    )

    # Purge ALL previous batches after creating the new one so batch IDs never collide
    purged_ids = batch_repo.purge_all_except(keep_batch_id=batch.id)
    if purged_ids:
        event_repo.record(
            action="batches_purged",
            batch_id=batch.id,
            detail=f"Purged {len(purged_ids)} old batch(es) on fresh {source} pull: {purged_ids}",
        )

    items_rows: list[dict[str, Any]] = []
    used_tids: list[str] = []

    def _build_item_payload(row: dict[str, Any], *, kind: str, idx: int) -> dict[str, Any]:
        tid = str(row.get("tweet_id") or "").strip()
        handle = str(row.get("handle") or "").lstrip("@")
        thread_url = str(row.get("url") or (f"https://x.com/{handle}/status/{tid}" if handle and tid else ""))
        source_text = str(row.get("text") or "").strip()
        raw_variants = llm_drafts.get(tid) or _draft_local_variants(handle, source_text)
        base_text = raw_variants[0]["text"]
        tap_link = build_intent_link(kind, text=base_text, tweet_id=tid, thread_url=thread_url)
        norm_variants = normalize_draft_variants(
            raw_variants=raw_variants,
            item_type=kind,
            base_text=base_text,
            tweet_id=tid,
            thread_url=thread_url,
            fallback_tap_link=tap_link,
        )
        posted_dt = parse_iso_utc(row.get("created_at") or row.get("datetime"))
        send_dt = now_lagos + timedelta(minutes=(idx - 1) * min(stagger_min, 8))
        age_min = row.get("age_min")
        replies_n = row.get("replies")
        likes_n = row.get("likes")
        note_bits: list[str] = []
        if age_min is not None:
            note_bits.append(f"{age_min}m old")
        if replies_n is not None:
            note_bits.append(f"{replies_n} replies")
        if likes_n is not None:
            note_bits.append(f"{likes_n} likes")

        return {
            "n": idx,
            "kind": kind,
            "section": str(row.get("cohort") or "Live Feed"),
            "send_at": send_dt.strftime("%H:%M") if kind == "reply" else None,
            "tweet_id": tid,
            "thread_url": thread_url,
            "author_handle": handle,
            "author_followers": row.get("followers"),
            "posted_at_lagos": _format_lagos_hm(posted_dt),
            "posted_at_utc": posted_dt.isoformat() if posted_dt else row.get("created_at"),
            "age_when_found_min": int(age_min) if isinstance(age_min, (int, float)) else None,
            "age_note": " · ".join(note_bits) if note_bits else None,
            "source_text": source_text,
            "context": f"Live {source.upper()} pull · score {row.get('score', 0)}",
            "text": base_text,
            "item_status": "unsent",
            "tap_link": tap_link,
            "verified_on_x": False,
            "verified_url": None,
            "variants_rows": [
                {
                    "idx": v_idx,
                    "label": v.label,
                    "angle": v.angle,
                    "text": v.text,
                    "tap_link": v.tap_link,
                }
                for v_idx, v in enumerate(norm_variants)
            ],
        }

    for idx, row in enumerate(primary_candidates, start=1):
        payload = _build_item_payload(row, kind="reply", idx=idx)
        items_rows.append(payload)
        if payload["tweet_id"]:
            used_tids.append(payload["tweet_id"])

    for idx, row in enumerate(spare_candidates, start=1):
        payload = _build_item_payload(row, kind="spare_reply", idx=idx)
        items_rows.append(payload)
        if payload["tweet_id"]:
            used_tids.append(payload["tweet_id"])

    # Upsert authors & record initial live metric snapshots
    for row in all_draft_targets:
        handle = str(row.get("handle") or "").lstrip("@")
        if handle:
            cohort, prior = resolve_cohort(handle, str(row.get("source") or source), seeds)
            author_repo.upsert(
                handle=handle,
                display_name=row.get("display_name"),
                followers=row.get("followers"),
                cohort=cohort,
                feed_source=str(row.get("source") or source),
                prior_engaged=prior,
            )
        tid = str(row.get("tweet_id") or "").strip()
        if tid:
            metrics_repo.add_snapshot(
                tweet_id=tid,
                views=row.get("views") or row.get("impressions"),
                likes=row.get("likes"),
                replies=row.get("replies"),
                retweets=row.get("retweets"),
                source=source,
                captured_at=now_utc,
            )

    item_repo.replace_batch_items(batch.id, items_rows)

    likes_rows: list[dict[str, Any]] = []
    for row in primary_candidates[:5]:
        tid = str(row.get("tweet_id") or "").strip()
        handle = str(row.get("handle") or "").lstrip("@")
        if not tid:
            continue
        likes_rows.append(
            {
                "tweet_id": tid,
                "handle": handle,
                "why": f"Fresh live thread (score {row.get('score', 0)})",
                "tap_link": build_intent_link("like", tweet_id=tid),
                "status": "unsent",
            }
        )
    item_repo.replace_batch_likes(batch.id, likes_rows)
    used_repo.add_many(used_tids, batch_id=batch.id)

    event_repo.record(
        action="batch_pulled",
        batch_id=batch.id,
        to_status=batch.status,
        detail=(
            f"Pulled {len(primary_candidates)} queue, {len(spare_candidates)} spares, "
            f"{len(likes_rows)} likes from {source} (purged {len(purged_ids)} old)"
        ),
    )
    session.commit()

    refreshed_batch: BatchORM = batch_repo.get(batch.id) or batch
    expires_at = now_utc + timedelta(minutes=cfg.queue_max_age_minutes)
    return {
        "batch": refreshed_batch,
        "purged_batches": len(purged_ids),
        "collected_count": len(raw_candidates),
        "kept_count": len(primary_candidates),
        "dropped_count": len(dropped),
        "spares_count": len(spare_candidates),
        "likes_count": len(likes_rows),
        "draft_engine": draft_engine,
        "pulled_at_utc": now_utc.isoformat(),
        "expires_at_utc": expires_at.isoformat(),
    }
