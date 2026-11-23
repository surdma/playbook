"""Integration & OpenAPI contract tests for /api/v1 read endpoints."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.config import Settings
from src.services.ingestion import import_batch_file


def _seed_batch(app, tmp_path: Path, cfg: Settings) -> int:
    draft = {
        "run": "on-demand",
        "date": "2026-11-23",
        "slot": "ondemand",
        "window": "11:40-12:44 Africa/Lagos",
        "account": "surdma",
        "user_id": "4143323021",
        "status": "in_progress",
        "note": "API test batch",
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
                "age_note": "Fresh (15m, 7K views, 10 replies)",
                "context": "Edge blocking observation",
                "text": "blocking tor exit nodes at the edge takes two minutes",
                "tap_link": "https://x.com/intent/post?in_reply_to=2124806688947781738&text=test",
            }
        ],
        "spare_replies_and_quotes": [
            {
                "n": 1,
                "section": "Crypto / Backend",
                "type": "reply",
                "handle": "CoinDesk",
                "tweet_id": "2124803678414516461",
                "thread_url": "https://x.com/CoinDesk/status/2124803678414516461",
                "text": "circuit breakers save thin fiat pairs",
                "tap_link": "https://x.com/intent/post?in_reply_to=2124803678414516461&text=test",
            }
        ],
        "likes": [
            {
                "handle": "levelsio",
                "tweet_id": "2124806688947781738",
                "why": "Fresh thread",
                "tap_link": "https://x.com/intent/like?tweet_id=2124806688947781738",
            }
        ],
    }
    draft_path = tmp_path / "postqueue_2026-11-23_ondemand.json"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    with app.state.session_factory() as session:
        batch, _ = import_batch_file(session, draft_path, archive=False, settings=cfg)
        return batch.id


def test_read_api_round_trip(tmp_settings: Settings, tmp_path: Path) -> None:
    app = create_app(settings=tmp_settings)
    batch_id = _seed_batch(app, tmp_path, tmp_settings)
    client = TestClient(app)

    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"
    assert health_resp.json()["used_ids_count"] == 2

    list_resp = client.get("/api/v1/batches")
    assert list_resp.status_code == 200
    batches = list_resp.json()
    assert len(batches) == 1
    assert batches[0]["queue_count"] == 1
    assert batches[0]["spares_count"] == 1
    assert batches[0]["likes_count"] == 1

    detail_resp = client.get(f"/api/v1/batches/{batch_id}")
    assert detail_resp.status_code == 200
    assert len(detail_resp.json()["likes"]) == 1

    items_resp = client.get(f"/api/v1/batches/{batch_id}/items")
    assert items_resp.status_code == 200
    body = items_resp.json()
    assert len(body["queue"]) == 1
    assert len(body["spares"]) == 1
    assert body["queue"][0]["growth"]["score"] is not None
    assert body["queue"][0]["thread_intel"]["quality_score"] is not None

    settings_resp = client.get("/api/v1/settings")
    assert settings_resp.status_code == 200
    assert settings_resp.json()["account"] == "surdma"
    assert settings_resp.json()["autonomous_mode"] is False

    missing = client.get("/api/v1/batches/9999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "batch_not_found"


def test_openapi_contract_exposes_v1_read_paths(tmp_settings: Settings) -> None:
    app = create_app(settings=tmp_settings)
    client = TestClient(app)
    schema = client.get("/openapi.json").json()
    paths = set(schema["paths"].keys())
    expected = {
        "/api/v1/health",
        "/api/v1/batches",
        "/api/v1/batches/{batch_id}",
        "/api/v1/batches/{batch_id}/items",
        "/api/v1/settings",
    }
    assert expected.issubset(paths)
