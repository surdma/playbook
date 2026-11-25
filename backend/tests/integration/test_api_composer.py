"""Integration tests for the AI Composer endpoints and Vercel AI SDK v1 SSE stream."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.config import Settings


def test_composer_status_and_audit(tmp_settings: Settings, monkeypatch) -> None:
    monkeypatch.setenv("AURAVIBE_AI_PROVIDER", "local")
    client = TestClient(create_app(tmp_settings))
    res = client.get("/api/v1/composer/status")
    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "local"
    assert body["live"] is False

    clean = client.post(
        "/api/v1/composer/audit",
        json={"text": "most payment bugs are duplicate webhooks hitting at the same time."},
    )
    assert clean.status_code == 200
    assert clean.json()["passed"] is True

    dirty = client.post(
        "/api/v1/composer/audit",
        json={"text": "Here's the thing — let's delve into #fintech. Thoughts?"},
    )
    assert dirty.status_code == 200
    audit = dirty.json()
    assert audit["passed"] is False
    assert audit["noHashtag"] is False
    assert audit["noEmDash"] is False
    assert audit["noAiTells"] is False


def test_composer_chat_streams_valid_ai_sdk_ui_message_stream(
    tmp_settings: Settings, monkeypatch
) -> None:
    monkeypatch.setenv("AURAVIBE_AI_PROVIDER", "local")
    client = TestClient(create_app(tmp_settings))

    payload = {
        "id": "chat-1",
        "messages": [
            {
                "id": "u1",
                "role": "user",
                "parts": [{"type": "text", "text": "Draft 3 sharp replies for this tweet"}],
            }
        ],
        "context": {
            "actionType": "reply",
            "tweetId": "2124806688947781738",
            "threadUrl": "https://x.com/levelsio/status/2124806688947781738",
            "currentDraft": "",
        },
    }

    with client.stream("POST", "/api/v1/composer/chat", json=payload) as resp:
        assert resp.status_code == 200
        assert resp.headers.get("x-vercel-ai-ui-message-stream") == "v1"
        assert "text/event-stream" in (resp.headers.get("content-type") or "")
        raw_lines = [line for line in resp.iter_lines() if line.startswith("data: ")]

    assert raw_lines[-1] == "data: [DONE]"
    chunks = [json.loads(line.removeprefix("data: ")) for line in raw_lines[:-1]]
    chunk_types = [c["type"] for c in chunks]

    assert "start" in chunk_types
    assert "start-step" in chunk_types
    assert "reasoning-delta" in chunk_types
    assert "text-delta" in chunk_types
    assert "finish-step" in chunk_types
    assert "finish" in chunk_types

    tool_outputs = [c for c in chunks if c["type"] == "tool-output-available"]
    drafts_output = next(
        (c["output"] for c in tool_outputs if isinstance(c.get("output"), dict) and "variants" in c["output"]),
        None,
    )
    assert drafts_output is not None
    assert len(drafts_output["variants"]) == 3
    for v in drafts_output["variants"]:
        assert v["audit"]["under280"] is True
        assert v["tap_link"].startswith("https://x.com/intent/post?in_reply_to=2124806688947781738")
