"""One-off additive legacy migration from root auravibe/ files into SQLite."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from src.collectors.base import extract_display_name, parse_iso_utc, parse_metric_num
from src.config import Settings, get_settings
from src.repositories.authors import AuthorRepository
from src.repositories.events import EventRepository
from src.repositories.metrics import MetricSnapshotRepository
from src.repositories.settings import SettingsRepository
from src.repositories.used_ids import UsedIdRepository
from src.services.ingestion import import_batch_file


def import_legacy_workspace(
    session: Session,
    *,
    settings: Settings | None = None,
    archive_files: bool = False,
) -> dict[str, Any]:
    """Import existing auravibe/*.json, reports, caches, used_ids.txt, and config into SQLite.

    Additive and non-destructive: when `archive_files=True`, copies originals into
    `data/archive/legacy/` without deleting source files until Phase 5 cutover.
    """
    cfg = settings or get_settings()
    cfg.ensure_data_dirs()
    legacy_root = cfg.legacy_root
    legacy_auravibe = legacy_root / "auravibe"

    summary: dict[str, Any] = {
        "batches_imported": 0,
        "metric_snapshots_added": 0,
        "used_ids_added": 0,
        "config_imported": False,
        "archived_files": 0,
    }

    # 1. Import auravibe_config.json -> app_settings
    legacy_cfg_path = legacy_root / "auravibe_config.json"
    if legacy_cfg_path.exists():
        raw_cfg = json.loads(legacy_cfg_path.read_text(encoding="utf-8"))
        if isinstance(raw_cfg, dict):
            SettingsRepository(session, cfg).update_many(raw_cfg)
            summary["config_imported"] = True

    # 2. Load enrichment metadata from candidates_live.json, thread_replies_live.json, live_metrics_cache.json
    source_text_by_tid: dict[str, str] = {}
    display_name_by_handle: dict[str, str] = {}
    feed_source_by_handle: dict[str, str] = {}
    metrics_repo = MetricSnapshotRepository(session)
    author_repo = AuthorRepository(session)

    cand_path = legacy_auravibe / "candidates_live.json"
    if cand_path.exists():
        raw_c = json.loads(cand_path.read_text(encoding="utf-8"))
        captured = parse_iso_utc(raw_c.get("scouted_at_utc")) or datetime.now(timezone.utc)
        for c in raw_c.get("candidates", []):
            tid = str(c.get("tweet_id") or "").strip()
            handle = str(c.get("handle") or "").lstrip("@").lower()
            if tid and c.get("text"):
                source_text_by_tid[tid] = str(c["text"])
            if handle:
                if c.get("source"):
                    feed_source_by_handle[handle] = str(c["source"])
                if c.get("user_header"):
                    display_name_by_handle[handle] = extract_display_name(
                        str(c["user_header"]), handle
                    )
            m = c.get("metrics") or {}
            if tid and any(m.get(k) is not None for k in ("views", "like", "reply", "retweet")):
                metrics_repo.add_snapshot(
                    tweet_id=tid,
                    views=parse_metric_num(m.get("views")),
                    likes=parse_metric_num(m.get("like")),
                    replies=parse_metric_num(m.get("reply")),
                    retweets=parse_metric_num(m.get("retweet")),
                    source="candidates_live",
                    captured_at=captured,
                )
                summary["metric_snapshots_added"] += 1

    thread_path = legacy_auravibe / "thread_replies_live.json"
    if thread_path.exists():
        raw_t = json.loads(thread_path.read_text(encoding="utf-8"))
        ts_t = datetime.fromtimestamp(thread_path.stat().st_mtime, tz=timezone.utc)
        for url, entries in raw_t.items():
            if not (isinstance(entries, list) and entries):
                continue
            root = entries[0]
            tid = str(root.get("tweet_id") or "").strip()
            if not tid and "/status/" in url:
                tid = url.split("/status/")[-1].split("?")[0].strip()
            if tid and root.get("text"):
                source_text_by_tid[tid] = str(root["text"])
            m = root.get("metrics") or {}
            if tid and any(m.get(k) is not None for k in ("like", "reply", "retweet")):
                metrics_repo.add_snapshot(
                    tweet_id=tid,
                    views=None,
                    likes=parse_metric_num(m.get("like")),
                    replies=parse_metric_num(m.get("reply")),
                    retweets=parse_metric_num(m.get("retweet")),
                    source="thread_replies_live",
                    captured_at=ts_t,
                )
                summary["metric_snapshots_added"] += 1

    cache_path = legacy_auravibe / "live_metrics_cache.json"
    if cache_path.exists():
        raw_cache = json.loads(cache_path.read_text(encoding="utf-8"))
        if isinstance(raw_cache, dict):
            for tid, entry in raw_cache.items():
                if not isinstance(entry, dict):
                    continue
                handle = str(entry.get("handle") or "").lstrip("@").lower()
                if handle and entry.get("display_name"):
                    display_name_by_handle[handle] = str(entry["display_name"])
                    author_repo.upsert(handle=handle, display_name=str(entry["display_name"]))
                ts_c = parse_iso_utc(entry.get("synced_at_utc")) or datetime.now(timezone.utc)
                metrics_repo.add_snapshot(
                    tweet_id=str(tid),
                    views=None,
                    likes=parse_metric_num(entry.get("likes_num")),
                    replies=parse_metric_num(entry.get("replies_num")),
                    retweets=None,
                    source=str(entry.get("source") or "syndication"),
                    captured_at=ts_c,
                )
                summary["metric_snapshots_added"] += 1

    # 3. Import all postqueue_*.json + matching report_*.md
    if legacy_auravibe.exists():
        for q_path in sorted(legacy_auravibe.glob("postqueue_*.json")):
            rep_name = q_path.name.replace("postqueue_", "report_").replace(".json", ".md")
            rep_path = legacy_auravibe / rep_name
            import_batch_file(
                session,
                q_path,
                report_path=rep_path if rep_path.exists() else None,
                archive=False,
                purge_old=False,
                settings=cfg,
                source_text_by_tid=source_text_by_tid,
                display_name_by_handle=display_name_by_handle,
                feed_source_by_handle=feed_source_by_handle,
            )
            summary["batches_imported"] += 1

    # 4. Import used_ids.txt
    used_path = legacy_root / "used_ids.txt"
    if used_path.exists():
        ids = [ln.strip() for ln in used_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        summary["used_ids_added"] = UsedIdRepository(session).add_many(ids)

    EventRepository(session).record(
        action="legacy_import",
        detail=json.dumps(summary),
    )
    session.commit()

    # 5. Optional non-destructive archive copy
    if archive_files:
        dest = cfg.legacy_archive_dir
        dest.mkdir(parents=True, exist_ok=True)
        to_copy: list[Path] = []
        if legacy_auravibe.exists():
            to_copy.extend(p for p in legacy_auravibe.iterdir() if p.is_file() and p.name != ".gitkeep")
        for f in (legacy_cfg_path, used_path):
            if f.exists():
                to_copy.append(f)
        for src in to_copy:
            shutil.copy2(src, dest / src.name)
            summary["archived_files"] += 1

    return summary
