"""Like target action routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.domain.schemas import LikeStatus, LikeTargetDTO
from src.services.execution import update_like_status

router = APIRouter(prefix="/likes", tags=["likes"])


class LikeStatusUpdateRequest(BaseModel):
    status: LikeStatus


class LikeStatusUpdateResponse(BaseModel):
    ok: bool = True
    like: LikeTargetDTO


@router.post("/{like_id}/status", response_model=LikeStatusUpdateResponse)
def post_like_status(
    like_id: int,
    payload: LikeStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> LikeStatusUpdateResponse:
    like = update_like_status(db, like_id, status=payload.status)
    return LikeStatusUpdateResponse(like=like)
