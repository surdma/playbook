"""Integration tests for SQLite batch import, re-import idempotency, and legacy migration."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from sqlalchemy.orm import Session

from src.config import REPO_ROOT, Settings
from src.repositories.batches import BatchRepository
from src.repositories.events import EventRepository
from src.repositories.used_ids import UsedIdRepository
from src.services.enrichment import enrich_items
from src.services.ingestion import import_batch_file
from src.services.legacy_import import import_legacy_workspace


def test_import_and_idempotent_reimport(db_session: Session, tmp_settings: Settings, tmp_path: Path) -> None:
    draft = {
        "run": "on-demand",
        "date": "2026-11-23",
        "slot": "ondemand",
        "window": "11:40-12:44 Africa/Lagos",
        "account": "surdma",
        "user_id": "4143323021",
        "status": "unsent",
        "queue": [
            {
                "n": 1,
                "section": "Backend / AI",
                "type": "reply",
                "send_at": "11:40",
                "handle": "levelsio",
                "followers": 500000,
                "tweet_id": "2124806688947781738",
                "thread_url": "https://x.com/levelsio/status/2124806688947781738",
                "posted_at_utc": "2026-11-23T10:06:06Z",
                "age_when_found_min": 15,
                "context": "Edge blocking observation",
                "text": "blocking tor exit nodes at the edge takes two minutes",
                "variants": [
                    {"label": "Option 1", "angle": "Primary", "text": "blocking tor exit nodes at the edge takes two minutes"},
                    {"label": "Option 2", "angle": "Punchy", "text": "nothing validates a blocklist faster than a flood"},
                ],
                "tap_link": "https://x.com/intent/post?in_reply_to=2124806688947781738&text=test",
            }
        ],
        "likes": [
            {
                "handle": "levelsio",
                "tweet_id": "2124806688947781738",
                "why": "High-signal thread",
                "tap_link": "https://x.com/intent/like?tweet_id=2124806688947781738",
            }
        ],
    }
    draft_path = tmp_path / "postqueue_2026-11-23_ondemand.json"
    report_path = tmp_path / "report_2026-11-23_ondemand.md"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    report_path.write_text("# Report\n\nLooks great.", encoding="utf-8")

    batch1, created1 = import_batch_file(
        db_session, draft_path, report_path=report_path, archive=False, settings=tmp_settings
    )
    assert created1 is True
    assert batch1.report_md == "# Report\n\nLooks great."
    assert UsedIdRepository(db_session).count() == 1

    # Re-import same (date, slot) updates in place instead of duplicating
    draft["status"] = "in_progress"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    batch2, created2 = import_batch_file(
        db_session, draft_path, report_path=report_path, archive=True, settings=tmp_settings
    )
    assert created2 is False
    assert batch2.id == batch1.id
    assert batch2.status == "in_progress"
    assert not draft_path.exists()
    assert len(list(tmp_settings.archive_dir.glob("*postqueue_2026-11-23_ondemand.json"))) == 1

    # Enrich reads derived growth score cleanly
    loaded = BatchRepository(db_session).get(batch1.id)
    assert loaded is not None
    enriched = enrich_items(db_session, loaded.items, settings=tmp_settings)
    assert len(enriched) == 1
    assert enriched[0].growth is not None
    assert len(enriched[0].draft_variants) == 2
    assert len(EventRepository(db_session).recent()) >= 2


def test_import_legacy_workspace_reads_real_files(db_session: Session, tmp_path: Path) -> None:
    legacy_base = REPO_ROOT / "legacy" if (REPO_ROOT / "legacy" / "auravibe").exists() else REPO_ROOT
    legacy_src = legacy_base / "auravibe" / "postqueue_2026-11-23_ondemand.json"
    if not legacy_src.exists():
        return

    fake_root = tmp_path / "legacy_root"
    (fake_root / "auravibe").mkdir(parents=True)
    for fname in (
        "postqueue_2026-11-23_ondemand.json",
        "report_2026-11-23_ondemand.md",
        "candidates_live.json",
        "live_metrics_cache.json",
        "thread_replies_live.json",
    ):
        src = legacy_base / "auravibe" / fname
        if src.exists():
            shutil.copy2(src, fake_root / "auravibe" / fname)
    for root_f in ("auravibe_config.json", "used_ids.txt"):
        src = legacy_base / root_f
        if src.exists():
            shutil.copy2(src, fake_root / root_f)

    cfg = Settings(data_dir=tmp_path / "data", legacy_root=fake_root)
    summary = import_legacy_workspace(db_session, settings=cfg, archive_files=True)
    assert summary["batches_imported"] == 1
    assert summary["config_imported"] is True
    assert summary["metric_snapshots_added"] > 0
    assert summary["archived_files"] >= 2

    batches = BatchRepository(db_session).list_all()
    assert len(batches) == 1
    assert batches[0].date == "2026-11-23"
    assert batches[0].report_md is not None
