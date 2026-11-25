"""Batch and enriched items read/pull/purge routes."""

from __future__ import annotations

from datetime import timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.deps import get_app_settings, get_db
from src.config import Settings
from src.db.models import BatchORM
from src.domain.exceptions import BatchNotFoundError
from src.domain.schemas import BatchDetailDTO, BatchSummaryDTO, EnrichedItemDTO, LikeTargetDTO
from src.repositories.batches import BatchRepository
from src.repositories.events import EventRepository
from src.services.enrichment import enrich_items
from src.services.live_sync import sync_batch_metrics, verify_batch_on_x_cdp
from src.services.pull import pull_live_queue, purge_stale_batches
from src.services.reporting import get_or_generate_batch_report

router = APIRouter(prefix="/batches", tags=["batches"])


class BatchItemsResponse(BaseModel):
    batch_id: int
    queue: list[EnrichedItemDTO]
    spares: list[EnrichedItemDTO]


class BatchSyncRequest(BaseModel):
    force: bool = True


class BatchSyncResponse(BaseModel):
    batch_id: int
    refreshed: int
    cached_skipped: int
    failed: int
    synced_at_utc: str


class BatchVerifyResponse(BaseModel):
    batch_id: int
    verified_count: int
    verified_item_ids: list[int]
    batch_status: str
    verified_at_utc: str


class BatchReportResponse(BaseModel):
    batch_id: int
    report_md: str
    generated: bool


class BatchPullRequest(BaseModel):
    source: Literal["cdp", "api", "playwright"] = "cdp"
    max_items: int = Field(default=8, ge=1, le=20)
    weekend: bool = False


class BatchPullResponse(BaseModel):
    batch: BatchSummaryDTO
    purged_batches: int
    collected_count: int
    kept_count: int
    dropped_count: int
    spares_count: int
    likes_count: int
    draft_engine: str
    pulled_at_utc: str
    expires_at_utc: str


class BatchPurgeRequest(BaseModel):
    all: bool = False


class BatchPurgeResponse(BaseModel):
    purged_count: int
    purged_ids: list[int]


def _to_summary(batch: BatchORM, *, max_age_minutes: int = 60) -> BatchSummaryDTO:
    queue_items = [i for i in batch.items if not i.kind.startswith("spare_")]
    spares = [i for i in batch.items if i.kind.startswith("spare_")]
    created = batch.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    expires_at = created + timedelta(minutes=max(1, max_age_minutes))
    return BatchSummaryDTO(
        id=batch.id,
        run=batch.run,
        date=batch.date,
        slot=batch.slot,
        window=batch.window,
        account=batch.account,
        user_id=batch.user_id,
        status=batch.status,
        note=batch.note,
        goal=batch.goal,
        imported_from=batch.imported_from,
        created_at=created,
        expires_at=expires_at,
        queue_count=len(queue_items),
        sent_count=sum(1 for i in queue_items if i.item_status == "sent"),
        skipped_count=sum(1 for i in queue_items if i.item_status == "skipped"),
        spares_count=len(spares),
        likes_count=len(batch.likes),
    )


@router.get("", response_model=list[BatchSummaryDTO])
def list_batches(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> list[BatchSummaryDTO]:
    purge_stale_batches(db, settings=settings)
    batches = BatchRepository(db).list_all()
    return [_to_summary(b, max_age_minutes=settings.queue_max_age_minutes) for b in batches]


@router.post("/pull", response_model=BatchPullResponse)
def post_pull_batch(
    payload: BatchPullRequest | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchPullResponse:
    req = payload or BatchPullRequest()
    result = pull_live_queue(
        db,
        source=req.source,
        max_items=req.max_items,
        weekend=req.weekend,
        settings=settings,
    )
    batch_orm: BatchORM = result.pop("batch")
    return BatchPullResponse(
        batch=_to_summary(batch_orm, max_age_minutes=settings.queue_max_age_minutes),
        **result,
    )


@router.post("/purge", response_model=BatchPurgeResponse)
def post_purge_batches(
    payload: BatchPurgeRequest | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchPurgeResponse:
    req = payload or BatchPurgeRequest()
    if req.all:
        purged_ids = BatchRepository(db).purge_all_except(keep_batch_id=None)
        if purged_ids:
            EventRepository(db).record(
                action="batches_purged",
                detail=f"Manually purged all {len(purged_ids)} batch(es): {purged_ids}",
            )
            db.commit()
    else:
        purged_ids = purge_stale_batches(db, settings=settings)
    return BatchPurgeResponse(purged_count=len(purged_ids), purged_ids=purged_ids)


@router.get("/{batch_id}", response_model=BatchDetailDTO)
def get_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchDetailDTO:
    purge_stale_batches(db, settings=settings)
    batch = BatchRepository(db).get(batch_id)
    if batch is None:
        raise BatchNotFoundError(f"Batch #{batch_id} not found")
    summary = _to_summary(batch, max_age_minutes=settings.queue_max_age_minutes)
    return BatchDetailDTO(
        **summary.model_dump(),
        report_md=batch.report_md,
        likes=[LikeTargetDTO.model_validate(like) for like in batch.likes],
    )


@router.get("/{batch_id}/items", response_model=BatchItemsResponse)
def get_batch_items(
    batch_id: int,
    include_spares: bool = Query(default=True),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchItemsResponse:
    purge_stale_batches(db, settings=settings)
    batch = BatchRepository(db).get(batch_id)
    if batch is None:
        raise BatchNotFoundError(f"Batch #{batch_id} not found")

    raw_queue = [i for i in batch.items if not i.kind.startswith("spare_")]
    raw_spares = [i for i in batch.items if i.kind.startswith("spare_")] if include_spares else []

    enriched_queue = enrich_items(db, raw_queue, settings=settings)
    enriched_spares = enrich_items(db, raw_spares, settings=settings) if raw_spares else []

    return BatchItemsResponse(
        batch_id=batch.id,
        queue=enriched_queue,
        spares=enriched_spares,
    )


@router.post("/{batch_id}/sync", response_model=BatchSyncResponse)
def post_batch_sync(
    batch_id: int,
    payload: BatchSyncRequest | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchSyncResponse:
    force = payload.force if payload is not None else True
    result = sync_batch_metrics(db, batch_id, settings=settings, force=force)
    return BatchSyncResponse(**result)


@router.post("/{batch_id}/verify", response_model=BatchVerifyResponse)
def post_batch_verify(
    batch_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchVerifyResponse:
    result = verify_batch_on_x_cdp(db, batch_id, settings=settings)
    return BatchVerifyResponse(**result)


@router.get("/{batch_id}/report", response_model=BatchReportResponse)
def get_batch_report(
    batch_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> BatchReportResponse:
    report_md, generated = get_or_generate_batch_report(db, batch_id, settings=settings)
    return BatchReportResponse(batch_id=batch_id, report_md=report_md, generated=generated)
