"""Integration tests for 1-hour queue TTL auto-purge and live Pull Queue flow."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.config import Settings
from src.db.models import BatchORM, ItemORM
from src.repositories.used_ids import UsedIdRepository
from src.services.ingestion import import_batch_file


def _make_draft(slot: str, tweet_id: str, handle: str = "levelsio") -> dict[str, Any]:
    return {
        "run": "on-demand",
        "date": "2026-11-23",
        "slot": slot,
        "window": "11:40-12:40 Africa/Lagos",
        "account": "surdma",
        "user_id": "4143323021",
        "status": "unsent",
        "queue": [
            {
                "n": 1,
                "section": "Backend / AI",
                "type": "reply",
                "send_at": "11:40",
                "handle": handle,
                "followers": 250000,
                "tweet_id": tweet_id,
                "thread_url": f"https://x.com/{handle}/status/{tweet_id}",
                "posted_at_utc": datetime.now(timezone.utc).isoformat(),
                "age_when_found_min": 10,
                "context": "Edge blocking",
                "text": "blocking tor exit nodes at the edge takes two minutes",
                "tap_link": f"https://x.com/intent/post?in_reply_to={tweet_id}&text=test",
            }
        ],
        "likes": [
            {
                "handle": handle,
                "tweet_id": tweet_id,
                "why": "Fresh thread",
                "tap_link": f"https://x.com/intent/like?tweet_id={tweet_id}",
            }
        ],
    }


def _seed(app: Any, tmp_path: Path, cfg: Settings, slot: str, tweet_id: str) -> int:
    draft_path = tmp_path / f"postqueue_2026-11-23_{slot}.json"
    draft_path.write_text(json.dumps(_make_draft(slot, tweet_id)), encoding="utf-8")
    with app.state.session_factory() as session:
        batch, _ = import_batch_file(session, draft_path, archive=False, settings=cfg)
        return batch.id


def test_batches_older_than_1_hour_are_auto_purged_on_read(
    tmp_settings: Settings, tmp_path: Path
) -> None:
    app = create_app(settings=tmp_settings)
    batch_id = _seed(app, tmp_path, tmp_settings, "old_slot", "2124806688947781738")

    # Backdate batch created_at to 65 minutes ago (> 60m TTL)
    with app.state.session_factory() as session:
        batch = session.get(BatchORM, batch_id)
        assert batch is not None
        batch.created_at = datetime.now(timezone.utc) - timedelta(minutes=65)
        session.commit()

    client = TestClient(app)
    resp = client.get("/api/v1/batches")
    assert resp.status_code == 200
    assert resp.json() == []

    # Direct read of the expired batch returns 404
    assert client.get(f"/api/v1/batches/{batch_id}").status_code == 404

    # Items cascaded out, but used_ids are preserved so we never double-reply
    with app.state.session_factory() as session:
        assert session.query(BatchORM).count() == 0
        assert session.query(ItemORM).count() == 0
        assert UsedIdRepository(session).count() == 1


def test_import_batch_from_chat_purges_previous_batches(
    tmp_settings: Settings, tmp_path: Path
) -> None:
    app = create_app(settings=tmp_settings)
    b1 = _seed(app, tmp_path, tmp_settings, "morning", "2124806688947781001")
    b2 = _seed(app, tmp_path, tmp_settings, "afternoon", "2124806688947781002")
    assert b1 != b2

    client = TestClient(app)
    batches = client.get("/api/v1/batches").json()
    assert len(batches) == 1
    assert batches[0]["id"] == b2
    assert batches[0]["slot"] == "afternoon"
    assert batches[0]["expires_at"] is not None

    # Both tweet IDs remain in used_ids history
    assert client.get("/api/v1/health").json()["used_ids_count"] == 2


def test_pull_endpoint_crawls_purges_old_and_creates_fresh_1h_queue(
    tmp_settings: Settings, tmp_path: Path, monkeypatch: Any
) -> None:
    app = create_app(settings=tmp_settings)
    old_id = _seed(app, tmp_path, tmp_settings, "previous", "2124806688947781001")

    now_utc = datetime.now(timezone.utc)
    fake_candidates = {
        "scouted_at_utc": now_utc.isoformat(),
        "source": "cdp",
        "candidates": [
            {
                "tweet_id": "2124806688947799001",
                "url": "https://x.com/rauchg/status/2124806688947799001",
                "handle": "rauchg",
                "display_name": "Guillermo Rauch",
                "created_at": (now_utc - timedelta(minutes=8)).isoformat(),
                "age_min": 8,
                "text": "Latency budgets on serverless backends matter more than cold start benchmarks.",
                "replies": 6,
                "retweets": 12,
                "likes": 85,
                "views": 14000,
                "followers": 300000,
                "source": "cdp",
            },
            {
                "tweet_id": "2124806688947799002",
                "url": "https://x.com/dan_abramov/status/2124806688947799002",
                "handle": "dan_abramov",
                "display_name": "Dan Abramov",
                "created_at": (now_utc - timedelta(minutes=14)).isoformat(),
                "age_min": 14,
                "text": "Simple data models make AI coding agents ten times more reliable on large repos.",
                "replies": 9,
                "retweets": 8,
                "likes": 42,
                "views": 6500,
                "followers": 400000,
                "source": "cdp",
            },
            {
                # Too old (> 45m weekday cap) -> should be dropped
                "tweet_id": "2124806688947799003",
                "url": "https://x.com/staleuser/status/2124806688947799003",
                "handle": "staleuser",
                "display_name": "Stale User",
                "created_at": (now_utc - timedelta(minutes=95)).isoformat(),
                "age_min": 95,
                "text": "Old backend thread from earlier today.",
                "replies": 10,
                "retweets": 2,
                "likes": 20,
                "source": "cdp",
            },
        ],
    }

    monkeypatch.setenv("AURAVIBE_AI_PROVIDER", "local")
    monkeypatch.setattr("src.services.pull.collect_cdp_candidates", lambda **_: fake_candidates)

    client = TestClient(app)
    resp = client.post("/api/v1/batches/pull", json={"source": "cdp", "max_items": 8})
    assert resp.status_code == 200
    body = resp.json()

    assert body["purged_batches"] == 1
    assert body["collected_count"] == 3
    assert body["kept_count"] == 2
    assert body["dropped_count"] == 1
    assert body["batch"]["id"] != old_id
    assert body["batch"]["expires_at"] is not None

    # Only the new batch exists in DB
    batches = client.get("/api/v1/batches").json()
    assert len(batches) == 1
    assert batches[0]["id"] == body["batch"]["id"]

    # Enriched items have drafts & intent tap links
    items_resp = client.get(f"/api/v1/batches/{body['batch']['id']}/items")
    assert items_resp.status_code == 200
    queue = items_resp.json()["queue"]
    assert len(queue) == 2
    assert all(len(it["draft_variants"]) >= 2 for it in queue)
    assert all("x.com/intent/post" in it["tap_link"] for it in queue)


def test_purge_endpoint_can_clear_all_batches(
    tmp_settings: Settings, tmp_path: Path
) -> None:
    app = create_app(settings=tmp_settings)
    _seed(app, tmp_path, tmp_settings, "fresh", "2124806688947781555")

    client = TestClient(app)
    assert len(client.get("/api/v1/batches").json()) == 1

    purge_resp = client.post("/api/v1/batches/purge", json={"all": True})
    assert purge_resp.status_code == 200
    assert purge_resp.json()["purged_count"] == 1
    assert client.get("/api/v1/batches").json() == []


def test_backend_packages_all_autonomous_prompt_and_playbook_md_files(
    tmp_settings: Settings,
) -> None:
    from src.services.pull import _load_pull_system_prompt

    expected_files = [
        "SYSTEM_PROMPT.md",
        "USER_PROMPT.md",
        "USER_PROMPT_SMALL_MODEL.md",
        "ROUTINE_PROMPT_auravibe_2x_daily.md",
        "AURAVIBE_PLAYBOOK.md",
    ]
    for name in expected_files:
        path = tmp_settings.prompts_dir / name
        assert path.exists(), f"Missing packaged markdown resource: {name}"
        assert path.stat().st_size > 100

    prompt = _load_pull_system_prompt()
    assert "surdma" in prompt.lower()
    assert '"drafts"' in prompt

