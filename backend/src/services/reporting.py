"""Markdown report retrieval and synthesis from SQLite."""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.config import Settings, get_settings
from src.domain.exceptions import BatchNotFoundError
from src.repositories.batches import BatchRepository
from src.services.enrichment import enrich_items


def get_or_generate_batch_report(
    session: Session,
    batch_id: int,
    *,
    settings: Settings | None = None,
) -> tuple[str, bool]:
    """Return (markdown_text, was_generated) for a batch."""
    cfg = settings or get_settings()
    batch = BatchRepository(session).get(batch_id)
    if batch is None:
        raise BatchNotFoundError(f"Batch #{batch_id} not found")

    if batch.report_md and batch.report_md.strip():
        return batch.report_md, False

    raw_queue = [i for i in batch.items if not i.kind.startswith("spare_")]
    enriched = enrich_items(session, raw_queue, settings=cfg)

    lines: list[str] = [
        f"# AuraVibe Report — {batch.date} ({batch.slot})",
        "",
        f"- **Account:** `@{batch.account}`",
        f"- **Run:** {batch.run}",
        f"- **Status:** {batch.status}",
    ]
    if batch.window:
        lines.append(f"- **Window:** {batch.window}")
    if batch.goal:
        lines.append(f"- **Goal:** {batch.goal}")
    lines.append("")
    lines.append("## Queue (Ranked by Growth Priority)")
    lines.append("")

    ordered = sorted(
        enriched,
        key=lambda x: (x.growth.score if x.growth else -1, -x.n),
        reverse=True,
    )
    for item in ordered:
        g_label = f"{item.growth.score} ({item.growth.grade})" if item.growth else "Original"
        lines.append(
            f"### #{item.n} · @{item.author_handle} · {item.kind.upper()} · Growth {g_label}"
        )
        if item.send_at:
            lines.append(f"- **Send at:** {item.send_at} WAT · **Status:** `{item.item_status}`")
        if item.context:
            lines.append(f"- **Context:** {item.context}")
        lines.append(f"- **Draft:** {item.text}")
        lines.append(f"- **Tap link:** {item.tap_link}")
        lines.append("")

    if batch.likes:
        lines.append("## Like Targets")
        lines.append("")
        for like in batch.likes:
            why = f" — {like.why}" if like.why else ""
            lines.append(f"- `[{like.status}]` @{like.handle}{why} ({like.tap_link})")
        lines.append("")

    return "\n".join(lines).strip() + "\n", True
