"""Item status transitions, draft edits, and attached Chrome CDP execution."""

from __future__ import annotations

import base64
import json
from typing import Any

from sqlalchemy.orm import Session

from src.collectors.base import run_agent_browser
from src.config import Settings, get_settings
from src.domain.exceptions import (
    BrowserUnavailableError,
    InvalidActionError,
    ItemNotFoundError,
    LikeTargetNotFoundError,
)
from src.domain.schemas import EnrichedItemDTO, ItemStatus, LikeStatus, LikeTargetDTO
from src.repositories.batches import BatchRepository
from src.repositories.events import EventRepository
from src.repositories.items import ItemRepository
from src.repositories.settings import SettingsRepository
from src.repositories.used_ids import UsedIdRepository
from src.services.drafting import build_intent_link
from src.services.enrichment import enrich_items


def update_item_status(
    session: Session,
    item_id: int,
    *,
    status: ItemStatus,
    text: str | None = None,
    settings: Settings | None = None,
) -> tuple[EnrichedItemDTO, str]:
    """Update an item's status (and optionally edited draft text), log audit event, and recalculate batch status."""
    cfg = settings or get_settings()
    item_repo = ItemRepository(session)
    batch_repo = BatchRepository(session)
    event_repo = EventRepository(session)

    item = item_repo.get(item_id)
    if item is None:
        raise ItemNotFoundError(f"Item #{item_id} not found")

    prev_status = item.item_status
    item.item_status = status

    text_edited = False
    if text is not None and text.strip() != item.text:
        cleaned = text.strip()
        item.text = cleaned
        text_edited = True
        try:
            new_link = build_intent_link(
                item.kind,
                text=cleaned,
                tweet_id=item.tweet_id,
                thread_url=item.thread_url,
            )
            item.tap_link = new_link
            if item.variants:
                first_variant = sorted(item.variants, key=lambda v: v.idx)[0]
                first_variant.text = cleaned
                first_variant.tap_link = new_link
        except InvalidActionError:
            pass

    if status == "sent" and item.tweet_id:
        UsedIdRepository(session).add_many([item.tweet_id], batch_id=item.batch_id)

    batch = batch_repo.get(item.batch_id)
    batch_status = batch_repo.recalculate_status(batch) if batch is not None else "unsent"

    detail = "text updated" if text_edited else None
    event_repo.record(
        action="item_status_updated",
        batch_id=item.batch_id,
        item_id=item.id,
        from_status=prev_status,
        to_status=status,
        detail=detail,
    )
    session.commit()

    # Re-enrich within the batch context so send-gap & repeat-author growth metrics stay accurate
    siblings = batch_repo.get(item.batch_id)
    target_pool = (
        [i for i in siblings.items if i.kind.startswith("spare_") == item.kind.startswith("spare_")]
        if siblings is not None
        else [item]
    )
    enriched_all = enrich_items(session, target_pool, settings=cfg)
    enriched_item = next(e for e in enriched_all if e.id == item.id)
    return enriched_item, batch_status


def check_browser_attachment(
    session: Session,
    *,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Check whether @surdma's live Chrome DevTools session is reachable via agent-browser."""
    cfg = settings or get_settings()
    app_cfg = SettingsRepository(session, cfg).get_all()
    browser_cfg = app_cfg.get("browser") or {}
    session_name = str(browser_cfg.get("session") or cfg.browser_session)
    pin_tab = bool(browser_cfg.get("pin_tab", True))

    code_url, out_url, err_url = run_agent_browser(["get", "url"], session=session_name, pin_tab=pin_tab)
    code_title, out_title, err_title = run_agent_browser(["get", "title"], session=session_name, pin_tab=pin_tab)
    attached = code_url == 0 and bool(out_url)
    return {
        "attached": attached,
        "session": session_name,
        "mode": "--auto-connect --pin-tab" if pin_tab else "--auto-connect",
        "headless_mode": bool(app_cfg.get("headless_mode", True)),
        "url": out_url if code_url == 0 else None,
        "title": out_title if code_title == 0 else None,
        "error": (err_url or err_title) if not attached else None,
    }


def open_intent_in_chrome(
    session: Session,
    *,
    tap_link: str,
    open_in_new_tab: bool = True,
    item_id: int | None = None,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Open a prefilled https://x.com/ intent URL in @surdma's attached Chrome CDP session."""
    if not tap_link.startswith("https://x.com/"):
        raise InvalidActionError("Only https://x.com/ links are permitted")

    cfg = settings or get_settings()
    app_cfg = SettingsRepository(session, cfg).get_all()
    browser_cfg = app_cfg.get("browser") or {}
    session_name = str(browser_cfg.get("session") or cfg.browser_session)
    pin_tab = bool(browser_cfg.get("pin_tab", True))

    js = (
        f"window.open({json.dumps(tap_link)}, '_blank', 'noopener,noreferrer'); true"
        if open_in_new_tab
        else f"window.location.href = {json.dumps(tap_link)}; true"
    )
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    code, out, err = run_agent_browser(
        ["eval", "-b", b64],
        session=session_name,
        pin_tab=pin_tab,
        timeout=25,
    )
    if code != 0:
        raise BrowserUnavailableError(err or out or "Failed to open link in attached Chrome")

    EventRepository(session).record(
        action="opened_in_chrome",
        item_id=item_id,
        detail=tap_link,
    )
    session.commit()

    return {
        "ok": True,
        "opened": tap_link,
        "headless_mode": bool(app_cfg.get("headless_mode", True)),
        "output": out,
    }


def update_like_status(
    session: Session,
    like_id: int,
    *,
    status: LikeStatus,
) -> LikeTargetDTO:
    """Update a like target's status (`unsent` | `done`) and log an audit event."""
    like = ItemRepository(session).get_like(like_id)
    if like is None:
        raise LikeTargetNotFoundError(f"Like target #{like_id} not found")
    prev_status = like.status
    like.status = status
    EventRepository(session).record(
        action="like_status_updated",
        batch_id=like.batch_id,
        from_status=prev_status,
        to_status=status,
        detail=f"like_id={like.id} tweet_id={like.tweet_id}",
    )
    session.commit()
    return LikeTargetDTO.model_validate(like)
