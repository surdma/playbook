"""Batch draft validation and ingestion into SQLite."""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from sqlalchemy.orm import Session

from src.config import Settings, get_settings
from src.db.models import BatchORM
from src.domain.exceptions import BatchValidationError, FieldError
from src.repositories.authors import AuthorRepository
from src.repositories.batches import BatchRepository
from src.repositories.events import EventRepository
from src.repositories.items import ItemRepository
from src.repositories.used_ids import UsedIdRepository
from src.services.drafting import build_intent_link, normalize_draft_variants
from src.services.enrichment import load_seed_accounts, resolve_cohort

SLOT_FROM_FILENAME_RE = re.compile(r"postqueue_\d{4}-\d{2}-\d{2}_([A-Za-z0-9_-]+)\.json$")


def validate_draft_payload(payload: Any, schema_path: Path) -> None:
    """Validate draft JSON against batch-draft.schema.json and report ALL errors."""
    if not isinstance(payload, dict):
        raise BatchValidationError([FieldError(path="$", message="Root payload must be a JSON object")])
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    raw_errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
    if raw_errors:
        field_errors: list[FieldError] = []
        for err in raw_errors:
            loc = ".".join(str(p) for p in err.absolute_path) or "$"
            field_errors.append(FieldError(path=loc, message=err.message))
        raise BatchValidationError(field_errors)


def infer_slot(payload: dict[str, Any], source_path: Path | None = None) -> str:
    if payload.get("slot"):
        return str(payload["slot"]).strip()
    if source_path is not None:
        m = SLOT_FROM_FILENAME_RE.search(source_path.name)
        if m:
            return m.group(1)
    run = str(payload.get("run") or "ondemand").strip().lower()
    return re.sub(r"[^a-z0-9_-]+", "", run) or "ondemand"


def _prepare_item_row(
    raw: dict[str, Any],
    *,
    kind: str,
    n_fallback: int,
    source_text_by_tid: dict[str, str] | None = None,
) -> dict[str, Any]:
    tweet_id = str(raw["tweet_id"]).strip() if raw.get("tweet_id") else None
    thread_url = raw.get("thread_url")
    text = str(raw.get("text") or "").strip()
    tap_link = str(raw.get("tap_link") or "").strip()
    if not tap_link:
        try:
            tap_link = build_intent_link(kind, text=text, tweet_id=tweet_id, thread_url=thread_url)
        except Exception:
            tap_link = ""

    variants = normalize_draft_variants(
        raw_variants=raw.get("variants"),
        item_type=kind,
        base_text=text,
        tweet_id=tweet_id,
        thread_url=thread_url,
        fallback_tap_link=tap_link,
    )
    variants_rows = [
        {
            "idx": idx,
            "label": v.label,
            "angle": v.angle,
            "text": v.text,
            "tap_link": v.tap_link,
        }
        for idx, v in enumerate(variants)
    ]

    src_text = raw.get("source_text")
    if not src_text and tweet_id and source_text_by_tid:
        src_text = source_text_by_tid.get(tweet_id)

    raw_n = raw.get("n")
    item_n = int(raw_n) if raw_n is not None else n_fallback
    return {
        "n": item_n,
        "kind": kind,
        "section": raw.get("section"),
        "send_at": raw.get("send_at"),
        "tweet_id": tweet_id,
        "thread_url": thread_url,
        "author_handle": str(raw.get("handle") or "surdma").lstrip("@"),
        "author_followers": raw.get("followers"),
        "posted_at_lagos": raw.get("posted_at_lagos"),
        "posted_at_utc": raw.get("posted_at_utc"),
        "age_when_found_min": raw.get("age_when_found_min"),
        "age_note": raw.get("age_note"),
        "source_text": src_text,
        "context": raw.get("context"),
        "text": text,
        "item_status": str(raw.get("item_status") or "unsent"),
        "tap_link": tap_link,
        "verified_on_x": bool(raw.get("verified_on_x", False)),
        "verified_url": raw.get("verified_url"),
        "variants_rows": variants_rows,
    }


def import_batch_file(
    session: Session,
    draft_path: Path,
    *,
    report_path: Path | None = None,
    archive: bool = True,
    purge_old: bool = True,
    settings: Settings | None = None,
    source_text_by_tid: dict[str, str] | None = None,
    display_name_by_handle: dict[str, str] | None = None,
    feed_source_by_handle: dict[str, str] | None = None,
) -> tuple[BatchORM, bool]:
    """Validate and import a draft JSON (+ optional markdown report) into SQLite."""
    cfg = settings or get_settings()
    try:
        payload = json.loads(draft_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BatchValidationError([FieldError(path="$", message=f"Invalid JSON: {exc}")]) from exc

    validate_draft_payload(payload, cfg.draft_schema_path)

    report_md: str | None = None
    if report_path and report_path.exists():
        report_md = report_path.read_text(encoding="utf-8")

    slot = infer_slot(payload, draft_path)
    batch_repo = BatchRepository(session)
    item_repo = ItemRepository(session)
    author_repo = AuthorRepository(session)
    used_repo = UsedIdRepository(session)
    event_repo = EventRepository(session)

    batch, created = batch_repo.upsert(
        run=str(payload["run"]),
        date=str(payload["date"]),
        slot=slot,
        window=payload.get("window"),
        account=str(payload["account"]),
        user_id=str(payload["user_id"]),
        status=str(payload.get("status") or "unsent"),
        note=payload.get("note"),
        goal=payload.get("goal"),
        report_md=report_md,
        imported_from=draft_path.name,
    )

    seeds = load_seed_accounts(cfg.seed_accounts_path)
    items_rows: list[dict[str, Any]] = []
    used_tids: list[str] = []

    for idx, raw_item in enumerate(payload.get("queue") or [], start=1):
        kind = str(raw_item.get("type") or "reply")
        row = _prepare_item_row(
            raw_item, kind=kind, n_fallback=idx, source_text_by_tid=source_text_by_tid
        )
        items_rows.append(row)
        if row["tweet_id"]:
            used_tids.append(row["tweet_id"])

    for idx, raw_spare in enumerate(payload.get("spare_replies_and_quotes") or [], start=1):
        base_type = str(raw_spare.get("type") or "reply")
        kind = "spare_quote" if base_type == "quote" else "spare_reply"
        row = _prepare_item_row(
            raw_spare, kind=kind, n_fallback=idx, source_text_by_tid=source_text_by_tid
        )
        items_rows.append(row)
        if row["tweet_id"]:
            used_tids.append(row["tweet_id"])

    # Upsert authors
    for row in items_rows:
        handle = row["author_handle"]
        h_key = handle.lower()
        f_src = (feed_source_by_handle or {}).get(h_key)
        cohort, prior = resolve_cohort(handle, f_src, seeds)
        dname = (display_name_by_handle or {}).get(h_key)
        author_repo.upsert(
            handle=handle,
            display_name=dname,
            followers=row["author_followers"],
            cohort=cohort,
            feed_source=f_src,
            prior_engaged=prior,
        )

    item_repo.replace_batch_items(batch.id, items_rows)

    likes_rows: list[dict[str, Any]] = []
    for raw_like in payload.get("likes") or []:
        tid = str(raw_like.get("tweet_id") or "").strip()
        if not tid:
            continue
        likes_rows.append(
            {
                "tweet_id": tid,
                "handle": str(raw_like.get("handle") or "").lstrip("@"),
                "why": raw_like.get("why"),
                "tap_link": str(raw_like.get("tap_link") or build_intent_link("like", tweet_id=tid)),
                "status": str(raw_like.get("status") or "unsent"),
            }
        )
        used_tids.append(tid)

    item_repo.replace_batch_likes(batch.id, likes_rows)
    used_repo.add_many(used_tids, batch_id=batch.id)

    if purge_old:
        purged_ids = batch_repo.purge_all_except(keep_batch_id=batch.id)
        if purged_ids:
            event_repo.record(
                action="batches_purged",
                batch_id=batch.id,
                detail=f"Purged {len(purged_ids)} previous batch(es) on new import: {purged_ids}",
            )

    event_repo.record(
        action="batch_imported" if created else "batch_reimported",
        batch_id=batch.id,
        to_status=batch.status,
        detail=f"Imported {len(items_rows)} items, {len(likes_rows)} likes from {draft_path.name}",
    )
    session.commit()

    if archive:
        cfg.ensure_data_dirs()
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        dest_draft = cfg.archive_dir / f"{ts}_{draft_path.name}"
        shutil.move(str(draft_path), str(dest_draft))
        if report_path and report_path.exists():
            dest_report = cfg.archive_dir / f"{ts}_{report_path.name}"
            shutil.move(str(report_path), str(dest_report))

    return batch, created
