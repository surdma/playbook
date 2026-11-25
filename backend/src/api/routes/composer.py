"""AI Composer endpoints: status, tweet inspection, and Vercel AI SDK v1 streaming chat."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.services.composer_ai import (
    UI_MESSAGE_STREAM_HEADERS,
    audit_voice_text,
    inspect_target_tweet,
    resolve_provider_config,
    stream_composer_chat,
)

router = APIRouter(prefix="/composer", tags=["composer"])


class ComposerStatusResponse(BaseModel):
    provider: str
    model: str
    live: bool


class ComposerInspectRequest(BaseModel):
    tweet_id: str | None = None
    thread_url: str | None = None


class ComposerInspectResponse(BaseModel):
    found: bool
    source: str
    tweet_id: str | None = None
    handle: str | None = None
    display_name: str | None = None
    thread_url: str | None = None
    text: str | None = None
    posted_at_lagos: str | None = None
    likes: int | None = None
    replies: int | None = None
    note: str | None = None


class ComposerContextPayload(BaseModel):
    actionType: Literal["reply", "quote", "original", "like", "repost"] = "reply"
    tweetId: str | None = None
    threadUrl: str | None = None
    currentDraft: str = ""
    targetTweetText: str | None = None
    targetHandle: str | None = None


class ComposerChatRequest(BaseModel):
    id: str | None = None
    messages: list[dict[str, Any]] = Field(default_factory=list)
    context: ComposerContextPayload = Field(default_factory=ComposerContextPayload)


class ComposerAuditRequest(BaseModel):
    text: str = ""


@router.get("/status", response_model=ComposerStatusResponse)
def get_composer_status() -> ComposerStatusResponse:
    cfg = resolve_provider_config()
    return ComposerStatusResponse(provider=cfg.provider, model=cfg.model, live=cfg.live)


@router.post("/inspect", response_model=ComposerInspectResponse)
async def post_inspect_target(
    payload: ComposerInspectRequest,
    db: Session = Depends(get_db),
) -> ComposerInspectResponse:
    info = await inspect_target_tweet(
        db,
        tweet_id=payload.tweet_id,
        thread_url=payload.thread_url,
    )
    return ComposerInspectResponse(**info)


@router.post("/audit")
def post_audit_draft(payload: ComposerAuditRequest) -> dict[str, Any]:
    return audit_voice_text(payload.text)


@router.post("/chat")
async def post_composer_chat(
    payload: ComposerChatRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    return StreamingResponse(
        stream_composer_chat(
            session=db,
            messages=payload.messages,
            context=payload.context.model_dump(),
        ),
        media_type="text/event-stream",
        headers=UI_MESSAGE_STREAM_HEADERS,
    )
