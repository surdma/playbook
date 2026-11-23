"""Health check route."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.repositories.used_ids import UsedIdRepository

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.2.0"
    used_ids_count: int
    server_time_utc: str


@router.get("/health", response_model=HealthResponse)
def get_health(db: Session = Depends(get_db)) -> HealthResponse:
    return HealthResponse(
        used_ids_count=UsedIdRepository(db).count(),
        server_time_utc=datetime.now(timezone.utc).isoformat(),
    )
