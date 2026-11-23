"""Item action routes (status updates and inline draft edits)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api.deps import get_app_settings, get_db
from src.config import Settings
from src.domain.schemas import EnrichedItemDTO, ItemStatus
from src.services.execution import update_item_status

router = APIRouter(prefix="/items", tags=["items"])


class ItemStatusUpdateRequest(BaseModel):
    status: ItemStatus
    text: str | None = None


class ItemStatusUpdateResponse(BaseModel):
    ok: bool = True
    item: EnrichedItemDTO
    batch_status: str


@router.post("/{item_id}/status", response_model=ItemStatusUpdateResponse)
def post_item_status(
    item_id: int,
    payload: ItemStatusUpdateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> ItemStatusUpdateResponse:
    item, batch_status = update_item_status(
        db,
        item_id,
        status=payload.status,
        text=payload.text,
        settings=settings,
    )
    return ItemStatusUpdateResponse(item=item, batch_status=batch_status)
