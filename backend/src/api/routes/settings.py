"""Runtime settings read route."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.deps import get_app_settings, get_db
from src.config import Settings
from src.domain.schemas import AppSettingsDTO
from src.repositories.settings import SettingsRepository

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=AppSettingsDTO)
def get_settings_route(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AppSettingsDTO:
    raw = SettingsRepository(db, settings).get_all()
    return AppSettingsDTO.model_validate(raw)
