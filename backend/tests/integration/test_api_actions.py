"""Integration tests for Phase 2 write actions: item status, sync, and Chrome CDP routes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.config import Settings
from src.repositories.events import EventRepository
from src.repositories.metrics import MetricSnapshotRepository
from src.services import execution as execution_svc
from src.services import live_sync as live_sync_svc
from src.services.ingestion import import_batch_file


def _seed_two_item_batch(app: Any, tmp_path: Path, cfg: Settings) -> tuple[int, list[int]]:
    draft = {
        "run": "on-demand",
        "date": "2026-11-23",
        "slot": "phase2",
        "window": "11:40-12:00 Africa/Lagos",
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
                "text": "initial reply draft one",
                "tap_link": "https://x.com/intent/post?in_reply_to=2124806688947781738&text=initial",
            },
            {
                "n": 2,
                "section": "Crypto / Backend",
                "type": "reply",
                "send_at": "11:52",
                "handle": "CoinDesk",
                "followers": 100000,
                "tweet_id": "2124803678414516461",
                "thread_url": "https://x.com/CoinDesk/status/2124803678414516461",
                "posted_at_utc": "2026-11-23T09:54:08Z",
                "text": "initial reply draft two",
                "tap_link": "https://x.com/intent/post?in_reply_to=2124803678414516461&text=initial2",
            },
        ],
    }
    draft_path = tmp_path / "postqueue_2026-11-23_phase2.json"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    with app.state.session_factory() as session:
        batch, _ = import_batch_file(session, draft_path, archive=False, settings=cfg)
        ids = [i.id for i in batch.items]
        return batch.id, ids


def test_item_status_transition_text_edit_and_audit_events(
    tmp_settings: Settings, tmp_path: Path
) -> None:
    app = create_app(settings=tmp_settings)
    batch_id, item_ids = _seed_two_item_batch(app, tmp_path, tmp_settings)
    client = TestClient(app)

    # Mark item 1 sent with edited text -> regenerates tap_link, batch becomes in_progress
    r1 = client.post(
        f"/api/v1/items/{item_ids[0]}/status",
        json={"status": "sent", "text": "edited edge blocking reply"},
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1["item"]["item_status"] == "sent"
    assert body1["item"]["text"] == "edited edge blocking reply"
    assert "edited%20edge%20blocking%20reply" in body1["item"]["tap_link"]
    assert body1["batch_status"] == "in_progress"

    # Mark item 2 skipped -> batch becomes completed
    r2 = client.post(f"/api/v1/items/{item_ids[1]}/status", json={"status": "skipped"})
    assert r2.status_code == 200
    assert r2.json()["batch_status"] == "completed"

    # Missing item -> 404 structured error
    r_missing = client.post("/api/v1/items/99999/status", json={"status": "sent"})
    assert r_missing.status_code == 404
    assert r_missing.json()["error"]["code"] == "item_not_found"

    # Audit trail recorded
    with app.state.session_factory() as session:
        events = EventRepository(session).recent(limit=10)
        actions = [e.action for e in events]
        assert actions.count("item_status_updated") == 2


def test_batch_sync_writes_metric_snapshots(
    tmp_settings: Settings, tmp_path: Path, monkeypatch: Any
) -> None:
    app = create_app(settings=tmp_settings)
    batch_id, _ = _seed_two_item_batch(app, tmp_path, tmp_settings)
    client = TestClient(app)

    def fake_fetch(tid: str, timeout: int = 8) -> dict[str, Any]:
        return {
            "tweet_id": tid,
            "likes_num": 88,
            "replies_num": 14,
            "display_name": "Live Name",
            "handle": "levelsio",
            "source": "syndication",
        }

    monkeypatch.setattr(live_sync_svc, "fetch_tweet_syndication", fake_fetch)
    resp = client.post(f"/api/v1/batches/{batch_id}/sync", json={"force": True})
    assert resp.status_code == 200
    assert resp.json()["refreshed"] == 2
    assert resp.json()["failed"] == 0

    with app.state.session_factory() as session:
        latest = MetricSnapshotRepository(session).latest_for_tweets(["2124806688947781738"])
        assert "2124806688947781738" in latest
        assert latest["2124806688947781738"].likes == 88
        assert latest["2124806688947781738"].replies == 14


def test_browser_check_and_execute_validation(
    tmp_settings: Settings, monkeypatch: Any
) -> None:
    app = create_app(settings=tmp_settings)
    client = TestClient(app)

    # Reject non-x.com links
    bad = client.post(
        "/api/v1/browser/execute",
        json={"tap_link": "https://evil.example/phish"},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "invalid_action"

    # Mock attached Chrome success
    def fake_ab(args: list[str], **_kwargs: Any) -> tuple[int, str, str]:
        if args == ["get", "url"]:
            return 0, "https://x.com/home", ""
        if args == ["get", "title"]:
            return 0, "Home / X", ""
        return 0, "true", ""

    monkeypatch.setattr(execution_svc, "run_agent_browser", fake_ab)

    chk = client.post("/api/v1/browser/check")
    assert chk.status_code == 200
    assert chk.json()["attached"] is True
    assert chk.json()["url"] == "https://x.com/home"

    ok = client.post(
        "/api/v1/browser/execute",
        json={"tap_link": "https://x.com/intent/post?text=hello"},
    )
    assert ok.status_code == 200
    assert ok.json()["ok"] is True

    # Mock detached Chrome -> 503
    monkeypatch.setattr(
        execution_svc, "run_agent_browser", lambda *_a, **_kw: (1, "", "CDP unreachable")
    )
    fail = client.post(
        "/api/v1/browser/execute",
        json={"tap_link": "https://x.com/intent/post?text=hello"},
    )
    assert fail.status_code == 503
    assert fail.json()["error"]["code"] == "browser_unavailable"
