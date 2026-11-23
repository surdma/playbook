"""Integration tests for Phase 3 routes: like status updates and batch report export."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.config import Settings
from src.repositories.events import EventRepository
from src.services.ingestion import import_batch_file


def _seed_batch_with_likes(
    app: Any, tmp_path: Path, cfg: Settings, report_text: str | None = None
) -> tuple[int, int]:
    draft = {
        "run": "on-demand",
        "date": "2026-11-23",
        "slot": "phase3",
        "window": "12:00-12:30 Africa/Lagos",
        "account": "surdma",
        "user_id": "4143323021",
        "status": "unsent",
        "queue": [
            {
                "n": 1,
                "section": "Backend / AI",
                "type": "reply",
                "send_at": "12:00",
                "handle": "levelsio",
                "tweet_id": "2124806688947781738",
                "thread_url": "https://x.com/levelsio/status/2124806688947781738",
                "text": "blocking tor exit nodes at the edge takes two minutes",
                "tap_link": "https://x.com/intent/post?in_reply_to=2124806688947781738&text=test",
            }
        ],
        "likes": [
            {
                "handle": "levelsio",
                "tweet_id": "2124806688947781738",
                "why": "Fresh high-signal thread",
                "tap_link": "https://x.com/intent/like?tweet_id=2124806688947781738",
            }
        ],
    }
    draft_path = tmp_path / "postqueue_2026-11-23_phase3.json"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    report_path = None
    if report_text is not None:
        report_path = tmp_path / "report_2026-11-23_phase3.md"
        report_path.write_text(report_text, encoding="utf-8")
    with app.state.session_factory() as session:
        batch, _ = import_batch_file(
            session, draft_path, report_path=report_path, archive=False, settings=cfg
        )
        return batch.id, batch.likes[0].id


def test_like_status_transition_and_audit(tmp_settings: Settings, tmp_path: Path) -> None:
    app = create_app(settings=tmp_settings)
    _batch_id, like_id = _seed_batch_with_likes(app, tmp_path, tmp_settings)
    client = TestClient(app)

    r_done = client.post(f"/api/v1/likes/{like_id}/status", json={"status": "done"})
    assert r_done.status_code == 200
    assert r_done.json()["like"]["status"] == "done"

    r_undo = client.post(f"/api/v1/likes/{like_id}/status", json={"status": "unsent"})
    assert r_undo.status_code == 200
    assert r_undo.json()["like"]["status"] == "unsent"

    r_missing = client.post("/api/v1/likes/99999/status", json={"status": "done"})
    assert r_missing.status_code == 404
    assert r_missing.json()["error"]["code"] == "like_target_not_found"

    with app.state.session_factory() as session:
        actions = [e.action for e in EventRepository(session).recent(limit=10)]
        assert actions.count("like_status_updated") == 2


def test_report_endpoint_stored_and_synthesized(tmp_settings: Settings, tmp_path: Path) -> None:
    app = create_app(settings=tmp_settings)
    batch_id, _ = _seed_batch_with_likes(app, tmp_path, tmp_settings, report_text=None)
    client = TestClient(app)

    # Synthesized fallback when no report file was imported
    r_synth = client.get(f"/api/v1/batches/{batch_id}/report")
    assert r_synth.status_code == 200
    assert r_synth.json()["generated"] is True
    assert "@levelsio" in r_synth.json()["report_md"]

    # Stored report takes precedence
    _seed_batch_with_likes(app, tmp_path, tmp_settings, report_text="# Custom Report\n\nStored body.")
    r_stored = client.get(f"/api/v1/batches/{batch_id}/report")
    assert r_stored.status_code == 200
    assert r_stored.json()["generated"] is False
    assert "Stored body." in r_stored.json()["report_md"]
