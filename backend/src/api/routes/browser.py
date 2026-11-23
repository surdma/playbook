"""Attached Chrome DevTools (CDP) check and single-link execution routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api.deps import get_app_settings, get_db
from src.config import Settings
from src.services.execution import check_browser_attachment, open_intent_in_chrome

router = APIRouter(prefix="/browser", tags=["browser"])


class BrowserCheckResponse(BaseModel):
    attached: bool
    session: str
    mode: str
    headless_mode: bool
    url: str | None = None
    title: str | None = None
    error: str | None = None


class BrowserExecuteRequest(BaseModel):
    tap_link: str
    open_in_new_tab: bool = True
    item_id: int | None = None


class BrowserExecuteResponse(BaseModel):
    ok: bool
    opened: str
    headless_mode: bool
    output: str


@router.post("/check", response_model=BrowserCheckResponse)
def post_browser_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BrowserCheckResponse:
    result = check_browser_attachment(db, settings=settings)
    return BrowserCheckResponse(**result)


@router.post("/execute", response_model=BrowserExecuteResponse)
def post_browser_execute(
    payload: BrowserExecuteRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BrowserExecuteResponse:
    result = open_intent_in_chrome(
        db,
        tap_link=payload.tap_link,
        open_in_new_tab=payload.open_in_new_tab,
        item_id=payload.item_id,
        settings=settings,
    )
    return BrowserExecuteResponse(**result)
