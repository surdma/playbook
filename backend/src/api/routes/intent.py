"""Ad-hoc X intent link builder route for the Composer view."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from src.services.drafting import build_intent_link

router = APIRouter(prefix="/intent", tags=["intent"])


class IntentBuildRequest(BaseModel):
    type: Literal["reply", "quote", "original", "like", "repost"]
    text: str = ""
    tweet_id: str | None = None
    thread_url: str | None = None


class IntentBuildResponse(BaseModel):
    ok: bool = True
    tap_link: str


@router.post("/build", response_model=IntentBuildResponse)
def post_build_intent(payload: IntentBuildRequest) -> IntentBuildResponse:
    link = build_intent_link(
        payload.type,
        text=payload.text,
        tweet_id=payload.tweet_id,
        thread_url=payload.thread_url,
    )
    return IntentBuildResponse(tap_link=link)
