"""Integration tests for Phase 4: PUT /settings and POST /intent/build."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.config import Settings
from src.repositories.events import EventRepository


def test_put_settings_updates_toggles_and_validates_stagger(tmp_settings: Settings) -> None:
    app = create_app(settings=tmp_settings)
    client = TestClient(app)

    resp = client.put(
        "/api/v1/settings",
        json={
            "niche_lock": False,
            "headless_mode": False,
            "autonomous_mode": True,
            "autonomous_controls": {
                "auto_reply": True,
                "auto_quote": True,
                "stagger_minutes": 18,
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["niche_lock"] is False
    assert body["headless_mode"] is False
    assert body["autonomous_mode"] is True
    assert body["autonomous_controls"]["auto_quote"] is True
    assert body["autonomous_controls"]["stagger_minutes"] == 18

    # Stagger out of bounds (5..60) -> 422
    bad = client.put("/api/v1/settings", json={"autonomous_controls": {"stagger_minutes": 2}})
    assert bad.status_code == 422

    # Audit event recorded
    with app.state.session_factory() as session:
        actions = [e.action for e in EventRepository(session).recent(limit=5)]
        assert "settings_updated" in actions


def test_intent_build_endpoint(tmp_settings: Settings) -> None:
    app = create_app(settings=tmp_settings)
    client = TestClient(app)

    r_ok = client.post(
        "/api/v1/intent/build",
        json={"type": "reply", "tweet_id": "123456", "text": "clean backend take"},
    )
    assert r_ok.status_code == 200
    assert (
        r_ok.json()["tap_link"]
        == "https://x.com/intent/post?in_reply_to=123456&text=clean%20backend%20take"
    )

    r_bad = client.post("/api/v1/intent/build", json={"type": "reply", "text": "no id"})
    assert r_bad.status_code == 400
    assert r_bad.json()["error"]["code"] == "invalid_action"
