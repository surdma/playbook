"""Intent link encoding and draft variant normalization."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from src.domain.constants import DEFAULT_TONE_LABELS
from src.domain.exceptions import InvalidActionError
from src.domain.schemas import DraftVariantDTO


def url_encode(text: str) -> str:
    return quote(text, safe="")


def build_intent_link(
    action_type: str,
    text: str = "",
    tweet_id: str | None = None,
    thread_url: str | None = None,
) -> str:
    """Build canonical prefilled X intent URL. Never posts."""
    kind = action_type.removeprefix("spare_")
    if kind == "reply":
        if not tweet_id:
            raise InvalidActionError("tweet_id is required for reply intent")
        return f"https://x.com/intent/post?in_reply_to={tweet_id}&text={url_encode(text)}"
    if kind == "quote":
        if not thread_url:
            raise InvalidActionError("thread_url is required for quote intent")
        return f"https://x.com/intent/post?text={url_encode(text + ' ' + thread_url)}"
    if kind == "original":
        return f"https://x.com/intent/post?text={url_encode(text)}"
    if kind == "like":
        if not tweet_id:
            raise InvalidActionError("tweet_id is required for like intent")
        return f"https://x.com/intent/like?tweet_id={tweet_id}"
    if kind in ("repost", "retweet"):
        if not tweet_id:
            raise InvalidActionError("tweet_id is required for repost intent")
        return f"https://x.com/intent/retweet?tweet_id={tweet_id}"
    raise InvalidActionError(f"Unsupported action_type: {action_type}")


def normalize_draft_variants(
    *,
    raw_variants: Any,
    item_type: str,
    base_text: str,
    tweet_id: str | None,
    thread_url: str | None,
    fallback_tap_link: str = "",
) -> list[DraftVariantDTO]:
    """Normalize up to 3 draft variants with prebuilt X intent links."""
    out: list[DraftVariantDTO] = []
    if isinstance(raw_variants, list) and raw_variants:
        for idx, v in enumerate(raw_variants[:3]):
            fallback_angle = DEFAULT_TONE_LABELS[min(idx, len(DEFAULT_TONE_LABELS) - 1)]
            if isinstance(v, str):
                v_text = v.strip()
                v_label = f"Option {idx + 1}"
                v_angle = fallback_angle
            elif isinstance(v, dict):
                v_text = str(v.get("text") or "").strip()
                v_label = str(v.get("label") or f"Option {idx + 1}")
                v_angle = str(v.get("angle") or fallback_angle)
            else:
                continue
            if not v_text:
                continue
            try:
                v_link = build_intent_link(
                    item_type, text=v_text, tweet_id=tweet_id, thread_url=thread_url
                )
            except InvalidActionError:
                v_link = fallback_tap_link
            out.append(DraftVariantDTO(label=v_label, angle=v_angle, text=v_text, tap_link=v_link))

    cleaned_base = base_text.strip()
    if not out and cleaned_base:
        try:
            v_link = build_intent_link(
                item_type, text=cleaned_base, tweet_id=tweet_id, thread_url=thread_url
            )
        except InvalidActionError:
            v_link = fallback_tap_link
        out.append(
            DraftVariantDTO(
                label="Option 1",
                angle=DEFAULT_TONE_LABELS[0],
                text=cleaned_base,
                tap_link=v_link,
            )
        )
    return out
