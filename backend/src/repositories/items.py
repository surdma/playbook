"""Items, variants, and like targets repository."""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from src.db.models import ItemORM, ItemVariantORM, LikeTargetORM


class ItemRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, item_id: int) -> ItemORM | None:
        stmt = (
            select(ItemORM)
            .where(ItemORM.id == item_id)
            .options(selectinload(ItemORM.variants), selectinload(ItemORM.batch))
        )
        return self.session.scalar(stmt)

    def list_by_batch(self, batch_id: int, include_spares: bool = True) -> list[ItemORM]:
        stmt = (
            select(ItemORM)
            .where(ItemORM.batch_id == batch_id)
            .options(selectinload(ItemORM.variants))
            .order_by(ItemORM.kind, ItemORM.n)
        )
        items = list(self.session.scalars(stmt).all())
        if not include_spares:
            return [i for i in items if not i.kind.startswith("spare_")]
        return items

    def replace_batch_items(self, batch_id: int, items_payload: list[dict[str, Any]]) -> list[ItemORM]:
        self.session.execute(delete(ItemORM).where(ItemORM.batch_id == batch_id))
        self.session.flush()
        self.session.expire_all()
        created: list[ItemORM] = []
        for payload in items_payload:
            variants_data = payload.pop("variants_rows", [])
            item = ItemORM(batch_id=batch_id, **payload)
            self.session.add(item)
            self.session.flush()
            for v in variants_data:
                self.session.add(ItemVariantORM(item_id=item.id, **v))
            created.append(item)
        self.session.flush()
        return created

    def replace_batch_likes(self, batch_id: int, likes_payload: list[dict[str, Any]]) -> list[LikeTargetORM]:
        self.session.execute(delete(LikeTargetORM).where(LikeTargetORM.batch_id == batch_id))
        self.session.flush()
        seen: set[str] = set()
        created: list[LikeTargetORM] = []
        for payload in likes_payload:
            tid = str(payload["tweet_id"])
            if tid in seen:
                continue
            seen.add(tid)
            row = LikeTargetORM(batch_id=batch_id, **payload)
            self.session.add(row)
            created.append(row)
        self.session.flush()
        return created

    def get_like(self, like_id: int) -> LikeTargetORM | None:
        return self.session.get(LikeTargetORM, like_id)
