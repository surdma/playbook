"""Batch repository."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from src.db.models import BatchORM, ItemORM, LikeTargetORM


class BatchRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, batch_id: int) -> BatchORM | None:
        stmt = (
            select(BatchORM)
            .where(BatchORM.id == batch_id)
            .options(
                selectinload(BatchORM.items).selectinload(ItemORM.variants),
                selectinload(BatchORM.likes),
            )
        )
        return self.session.scalar(stmt)

    def get_by_date_slot(self, date: str, slot: str) -> BatchORM | None:
        stmt = (
            select(BatchORM)
            .where(BatchORM.date == date, BatchORM.slot == slot)
            .options(
                selectinload(BatchORM.items).selectinload(ItemORM.variants),
                selectinload(BatchORM.likes),
            )
        )
        return self.session.scalar(stmt)

    def list_all(self) -> list[BatchORM]:
        stmt = (
            select(BatchORM)
            .order_by(BatchORM.date.desc(), BatchORM.created_at.desc(), BatchORM.id.desc())
            .options(selectinload(BatchORM.items), selectinload(BatchORM.likes))
        )
        return list(self.session.scalars(stmt).all())

    def upsert(
        self,
        *,
        run: str,
        date: str,
        slot: str,
        window: str | None,
        account: str,
        user_id: str,
        status: str,
        note: str | None,
        goal: str | None,
        report_md: str | None,
        imported_from: str | None,
    ) -> tuple[BatchORM, bool]:
        existing = self.get_by_date_slot(date, slot)
        if existing is not None:
            existing.run = run
            existing.window = window
            existing.account = account
            existing.user_id = user_id
            existing.status = status
            existing.note = note
            existing.goal = goal
            if report_md is not None:
                existing.report_md = report_md
            if imported_from is not None:
                existing.imported_from = imported_from
            self.session.flush()
            return existing, False

        batch = BatchORM(
            run=run,
            date=date,
            slot=slot,
            window=window,
            account=account,
            user_id=user_id,
            status=status,
            note=note,
            goal=goal,
            report_md=report_md,
            imported_from=imported_from,
        )
        self.session.add(batch)
        self.session.flush()
        return batch, True

    def recalculate_status(self, batch: BatchORM) -> str:
        queue_statuses = [
            i.item_status
            for i in batch.items
            if i.kind not in ("spare_reply", "spare_quote")
        ]
        if queue_statuses and all(s in ("sent", "skipped") for s in queue_statuses):
            batch.status = "completed"
        elif any(s == "sent" for s in queue_statuses):
            batch.status = "in_progress"
        else:
            batch.status = "unsent"
        self.session.flush()
        return batch.status

    def count_likes(self, batch_id: int) -> int:
        stmt = select(func.count(LikeTargetORM.id)).where(LikeTargetORM.batch_id == batch_id)
        return int(self.session.scalar(stmt) or 0)
