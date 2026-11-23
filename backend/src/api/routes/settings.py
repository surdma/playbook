"""Runtime settings read & update routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.deps import get_app_settings, get_db
from src.config import Settings
from src.domain.schemas import AppSettingsDTO
from src.repositories.events import EventRepository
from src.repositories.settings import SettingsRepository

router = APIRouter(prefix="/settings", tags=["settings"])


class AutonomousControlsPatch(BaseModel):
    auto_reply: bool | None = None
    auto_quote: bool | None = None
    auto_like: bool | None = None
    auto_original: bool | None = None
    stagger_minutes: int | None = Field(default=None, ge=5, le=60)


class SettingsUpdateRequest(BaseModel):
    mode: str | None = None
    niche_lock: bool | None = None
    headless_mode: bool | None = None
    autonomous_mode: bool | None = None
    autonomous_controls: AutonomousControlsPatch | None = None


@router.get("", response_model=AppSettingsDTO)
def get_settings_route(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AppSettingsDTO:
    raw = SettingsRepository(db, settings).get_all()
    return AppSettingsDTO.model_validate(raw)


@router.put("", response_model=AppSettingsDTO)
def put_settings_route(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AppSettingsDTO:
    updates = payload.model_dump(exclude_none=True)
    updated = SettingsRepository(db, settings).update_many(updates)
    EventRepository(db).record(
        action="settings_updated",
        detail=", ".join(sorted(updates.keys())) if updates else "no-op",
    )
    db.commit()
    return AppSettingsDTO.model_validate(updated)
