"""End-to-end AI Composer engine speaking Vercel AI SDK UI Message Stream v1.

Supports OpenRouter, OpenAI, and Anthropic-compatible endpoints via httpx,
with a deterministic local @surdma voice engine fallback when offline or unconfigured.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.config import RESOURCES_DIR
from src.db.models import ItemORM
from src.domain.constants import AURAVIBE_TONES, DEFAULT_TONE_LABELS
from src.domain.exceptions import InvalidActionError
from src.services.drafting import build_intent_link

UI_MESSAGE_STREAM_HEADERS: dict[str, str] = {
    "content-type": "text/event-stream",
    "cache-control": "no-cache",
    "connection": "keep-alive",
    "x-vercel-ai-ui-message-stream": "v1",
    "x-accel-buffering": "no",
}

BANNED_AI_PHRASES: tuple[str, ...] = (
    "here's the thing",
    "let's talk about",
    "hot take:",
    "unpopular opinion:",
    "in today's world",
    "game-changer",
    "game changer",
    "delve",
    "leverage",
    "unlock",
    "seamless",
    "robust",
    "landscape",
    "journey",
    "elevate",
    "navigate",
    "crucial",
    "empower",
    "let that sink in",
    "what are your thoughts?",
    "thoughts?",
    "agree?",
)

TWEET_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:x\.com|twitter\.com)/([A-Za-z0-9_]+)/status/(\d+)"
)
PURE_ID_RE = re.compile(r"^\d{6,25}$")
IT_IS_NOT_X_RE = re.compile(r"\bit(?:'s| is) not [^,.!?]+,\s*it(?:'s| is)\b", re.IGNORECASE)
STOP_DOING_X_RE = re.compile(r"\bstop doing [^,.!?]+[.,;]\s*start doing\b", re.IGNORECASE)


@dataclass(frozen=True)
class ProviderConfig:
    provider: str  # "openrouter" | "openai" | "anthropic" | "local"
    model: str
    base_url: str
    api_key: str
    live: bool


def resolve_provider_config() -> ProviderConfig:
    """Resolve active LLM provider from environment variables."""
    forced = (os.environ.get("AURAVIBE_AI_PROVIDER") or "").strip().lower()
    if forced == "local":
        return ProviderConfig(
            provider="local",
            model="auravibe-voice-v1",
            base_url="",
            api_key="",
            live=False,
        )

    openrouter_key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    openai_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    anthropic_key = (
        os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN") or ""
    ).strip()
    anthropic_base = (
        os.environ.get("ANTHROPIC_BASE_URL") or "https://api.anthropic.com"
    ).rstrip("/")

    if (forced == "openrouter" or not forced) and openrouter_key:
        return ProviderConfig(
            provider="openrouter",
            model=os.environ.get("AURAVIBE_AI_MODEL") or "openai/gpt-4o-mini",
            base_url="https://openrouter.ai/api/v1/chat/completions",
            api_key=openrouter_key,
            live=True,
        )

    if (forced == "openai" or not forced) and openai_key:
        return ProviderConfig(
            provider="openai",
            model=os.environ.get("AURAVIBE_AI_MODEL") or "gpt-4o-mini",
            base_url=(
                os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
            ).rstrip("/")
            + "/chat/completions",
            api_key=openai_key,
            live=True,
        )

    if (forced == "anthropic" or not forced) and anthropic_key:
        return ProviderConfig(
            provider="anthropic",
            model=os.environ.get("AURAVIBE_AI_MODEL") or "claude-3-5-haiku-latest",
            base_url=f"{anthropic_base}/v1/messages",
            api_key=anthropic_key,
            live=True,
        )

    return ProviderConfig(
        provider="local",
        model="auravibe-voice-v1",
        base_url="",
        api_key="",
        live=False,
    )


def parse_tweet_reference(
    tweet_id: str | None = None, thread_url: str | None = None
) -> tuple[str | None, str | None, str | None]:
    """Extract (tweet_id, handle, canonical_url) from either a numeric ID or an X URL."""
    raw_url = (thread_url or "").strip()
    raw_id = (tweet_id or "").strip()

    for candidate in (raw_url, raw_id):
        if not candidate:
            continue
        m = TWEET_URL_RE.search(candidate)
        if m:
            handle, tid = m.group(1), m.group(2)
            return tid, handle, f"https://x.com/{handle}/status/{tid}"

    if PURE_ID_RE.match(raw_id):
        return raw_id, None, raw_url or None

    return (raw_id or None), None, (raw_url or None)


def audit_voice_text(text: str) -> dict[str, Any]:
    """Audit draft copy against @surdma voice and AuraVibe humanizer guardrails."""
    cleaned = text.strip()
    length = len(cleaned)
    words = len(cleaned.split()) if cleaned else 0
    lower = cleaned.lower()

    has_hashtag = bool(re.search(r"#[A-Za-z0-9_]+", cleaned))
    has_em_dash = "—" in cleaned
    has_not_x_y = bool(IT_IS_NOT_X_RE.search(cleaned))
    has_stop_start = bool(STOP_DOING_X_RE.search(cleaned))
    matched_tells = [p for p in BANNED_AI_PHRASES if p in lower]

    issues: list[str] = []
    if length == 0:
        issues.append("Empty draft")
    if length > 280:
        issues.append(f"{length - 280} chars over 280 limit")
    if has_hashtag:
        issues.append("Contains hashtag")
    if has_em_dash:
        issues.append("Contains em-dash")
    if has_not_x_y:
        issues.append("Uses 'it's not X, it's Y' cadence")
    if has_stop_start:
        issues.append("Uses 'Stop doing X. Start doing Y.' cliché")
    for tell in matched_tells:
        issues.append(f"AI tell: '{tell}'")

    return {
        "length": length,
        "words": words,
        "under280": length <= 280,
        "noHashtag": not has_hashtag,
        "noEmDash": not has_em_dash,
        "noAiTells": len(matched_tells) == 0 and not has_not_x_y and not has_stop_start,
        "issues": issues,
        "passed": length > 0 and len(issues) == 0,
    }


def humanize_local_text(text: str) -> str:
    """Apply deterministic @surdma humanizer cleanup to a draft."""
    out = text.strip()
    out = out.replace(" — ", ", ").replace("—", ", ")
    out = re.sub(r"\s*#[A-Za-z0-9_]+", "", out)
    for phrase in (
        "Here's the thing:",
        "Here's the thing,",
        "Here's the thing",
        "Hot take:",
        "Unpopular opinion:",
        "Let's talk about",
        "Let that sink in.",
        "Thoughts?",
        "Agree?",
    ):
        out = re.sub(re.escape(phrase), "", out, flags=re.IGNORECASE)
    out = re.sub(r"\s{2,}", " ", out).strip(" ,;-")
    if len(out) > 275:
        out = out[:272].rsplit(" ", 1)[0].rstrip(".,;:") + "."
    return out


async def inspect_target_tweet(
    session: Session,
    *,
    tweet_id: str | None = None,
    thread_url: str | None = None,
) -> dict[str, Any]:
    """Resolve target tweet context from SQLite first, then X public syndication."""
    tid, handle, canonical_url = parse_tweet_reference(tweet_id, thread_url)
    if not tid:
        return {
            "found": False,
            "source": "none",
            "tweet_id": None,
            "handle": handle,
            "thread_url": canonical_url,
            "text": None,
            "note": "No valid numeric Tweet ID or X status URL supplied.",
        }

    # 1. Local SQLite lookup (0 network calls)
    stmt = (
        select(ItemORM)
        .where(ItemORM.tweet_id == tid)
        .order_by(ItemORM.id.desc())
        .limit(1)
    )
    row = session.execute(stmt).scalar_one_or_none()
    if row and (row.source_text or row.context):
        resolved_handle = (row.author_handle or handle or "").lstrip("@") or None
        resolved_url = row.thread_url or canonical_url or (
            f"https://x.com/{resolved_handle}/status/{tid}" if resolved_handle else None
        )
        return {
            "found": True,
            "source": "sqlite",
            "tweet_id": tid,
            "handle": resolved_handle,
            "thread_url": resolved_url,
            "text": (row.source_text or row.context or "").strip(),
            "posted_at_lagos": row.posted_at_lagos,
            "note": "Loaded from local AuraVibe batch history.",
        }

    # 2. X public syndication lookup (best-effort, short timeout)
    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            resp = await client.get(
                "https://cdn.syndication.twimg.com/tweet-result",
                params={"id": tid, "lang": "en", "token": "a"},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if resp.status_code == 200:
                data = resp.json()
                text = (data.get("text") or "").strip()
                user = data.get("user") or {}
                screen_name = user.get("screen_name") or handle
                if text:
                    return {
                        "found": True,
                        "source": "syndication",
                        "tweet_id": tid,
                        "handle": screen_name,
                        "display_name": user.get("name"),
                        "thread_url": (
                            f"https://x.com/{screen_name}/status/{tid}"
                            if screen_name
                            else canonical_url
                        ),
                        "text": text,
                        "likes": data.get("favorite_count"),
                        "replies": data.get("conversation_count"),
                        "note": "Fetched live from X syndication.",
                    }
    except Exception:
        pass

    return {
        "found": False,
        "source": "unresolved",
        "tweet_id": tid,
        "handle": handle,
        "thread_url": canonical_url,
        "text": None,
        "note": "Could not fetch tweet text automatically; paste the tweet text in chat for sharper drafts.",
    }


def _load_voice_excerpt() -> str:
    prompt_path = RESOURCES_DIR / "prompts" / "SYSTEM_PROMPT.md"
    if prompt_path.exists():
        try:
            raw = prompt_path.read_text(encoding="utf-8")
            return raw[:6500]
        except Exception:
            pass
    return (
        "You are drafting X posts for @surdma, a backend engineer in Lagos (TypeScript, Node, NestJS, "
        "payments, ride-hailing, real-time systems). Plain casual Nigerian English with earned Pidgin "
        "when it fits, asymmetric pacing, 1-2 lines under 180 chars, no hashtags, no em-dashes, "
        "no contrast clichés, no empty wrap-ups, no title-bragging, never invent stories."
    )


def _extract_message_text(msg: dict[str, Any]) -> str:
    parts = msg.get("parts")
    if isinstance(parts, list):
        chunks: list[str] = []
        for part in parts:
            if isinstance(part, dict) and part.get("type") == "text":
                t = part.get("text")
                if isinstance(t, str):
                    chunks.append(t)
        if chunks:
            return "\n".join(chunks).strip()
    content = msg.get("content")
    if isinstance(content, str):
        return content.strip()
    return ""


def _build_system_prompt(context: dict[str, Any], target_info: dict[str, Any] | None) -> str:
    voice_rules = _load_voice_excerpt()
    action_type = context.get("actionType") or "reply"
    current_draft = (context.get("currentDraft") or "").strip()
    tweet_id = context.get("tweetId") or (target_info.get("tweet_id") if target_info else None)
    thread_url = context.get("threadUrl") or (target_info.get("thread_url") if target_info else None)
    target_text = (
        context.get("targetTweetText")
        or (target_info.get("text") if target_info else None)
        or ""
    ).strip()
    target_handle = (
        context.get("targetHandle")
        or (target_info.get("handle") if target_info else None)
        or ""
    ).strip()

    ctx_lines = [
        f"Active Action Type: {action_type}",
        f"Target Tweet ID: {tweet_id or 'none'}",
        f"Target Thread URL: {thread_url or 'none'}",
        f"Target Author: @{target_handle}" if target_handle else "Target Author: unknown",
        f"Target Tweet Text: {target_text or 'not provided'}",
        f"Current Draft in Editor: {current_draft or '(empty)'}",
    ]

    tones_block = "\n".join(
        f"- {t['label']}: {t['vibe']} (Best for: {t['best_for']})" for t in AURAVIBE_TONES
    )

    return (
        "You are AuraVibe Composer Co-Pilot for @surdma (powered by x-nigerian-aura, conversation-ng, and humanizer-ng principles).\n\n"
        "=== VOICE & GUARDRAILS ===\n"
        f"{voice_rules}\n\n"
        "=== 5 HIGH-ENGAGEMENT HUMAN TONES (PICK ANY 3 DYNAMICALLY) ===\n"
        f"{tones_block}\n\n"
        "=== LIVE COMPOSER CONTEXT ===\n"
        + "\n".join(ctx_lines)
        + "\n\n"
        "=== RESPONSE FORMAT (STRICT JSON ONLY) ===\n"
        "Return a single valid JSON object (no markdown fences) with keys:\n"
        '{\n'
        '  "reasoning": "1-2 short sentences on thread mood, whether to reply to OP or a reply-to-reply, and why you picked these 3 tones out of the 5",\n'
        '  "reply": "Short, direct coaching note for @surdma (1-3 sentences, no fluff)",\n'
        '  "variants": [\n'
        '    {"label": "Option 1", "angle": "<chosen tone 1 from the 5 tones>", "text": "tweet copy <= 220 chars"},\n'
        '    {"label": "Option 2", "angle": "<chosen tone 2 from the 5 tones>", "text": "tweet copy <= 220 chars"},\n'
        '    {"label": "Option 3", "angle": "<chosen tone 3 from the 5 tones>", "text": "tweet copy <= 220 chars"}\n'
        '  ]\n'
        '}\n'
        "Rules for variants:\n"
        "- NEVER use rigid Primary / Punchy / Builder labels. Always pick the 3 tones out of the 5 that best fit the thread's mood, trend, and context.\n"
        "- Every variant MUST be <= 260 characters (ideally 60-180 chars) with natural asymmetric pacing.\n"
        "- ZERO hashtags, ZERO em-dashes (—), ZERO contrast clichés ('It's not X, it's Y', 'Stop doing X. Start doing Y.'), ZERO empty wrap-ups ('What are your thoughts?', 'Thoughts?', 'Agree?').\n"
        "- Keep Nigerian/Pidgin cadence earned and natural, never slapped onto dry corporate prose.\n"
        "- If the user pastes replies or mentions a saturated OP, note when replying to a specific commenter (reply-to-reply) is stronger.\n"
        "- If action type is 'like' or 'repost', return an empty variants array and explain in 'reply'.\n"
    )


def _safe_build_tap_link(
    action_type: str,
    text: str,
    tweet_id: str | None,
    thread_url: str | None,
) -> str | None:
    try:
        return build_intent_link(
            action_type,
            text=text,
            tweet_id=tweet_id,
            thread_url=thread_url,
        )
    except InvalidActionError:
        return None


def _finalize_variants(
    raw_variants: list[dict[str, Any]],
    *,
    action_type: str,
    tweet_id: str | None,
    thread_url: str | None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_variants[:3]):
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        label = str(item.get("label") or f"Option {idx + 1}")
        fallback_angle = DEFAULT_TONE_LABELS[min(idx, len(DEFAULT_TONE_LABELS) - 1)]
        angle = str(item.get("angle") or fallback_angle)
        audit = audit_voice_text(text)
        out.append(
            {
                "label": label,
                "angle": angle,
                "text": text,
                "audit": audit,
                "tap_link": _safe_build_tap_link(action_type, text, tweet_id, thread_url),
            }
        )
    return out


def _generate_local_response(
    user_prompt: str,
    context: dict[str, Any],
    target_info: dict[str, Any] | None,
) -> dict[str, Any]:
    """Deterministic @surdma voice engine used when offline or when no LLM key is active."""
    action_type = str(context.get("actionType") or "reply")
    current_draft = str(context.get("currentDraft") or "").strip()
    target_text = str(
        context.get("targetTweetText")
        or (target_info.get("text") if target_info else "")
        or ""
    ).strip()
    prompt_lower = user_prompt.lower()

    if action_type in ("like", "repost"):
        return {
            "reasoning": f"Action type is {action_type}, which does not require draft copy.",
            "reply": (
                f"{action_type.title()} intents only need the target Tweet ID. "
                "Drop the Tweet ID or X link on the right and click Open on X or Open in Chrome."
            ),
            "variants": [],
        }

    if current_draft and any(
        k in prompt_lower for k in ("humanize", "tighten", "casual", "rewrite", "audit", "fix", "shorter")
    ):
        cleaned = humanize_local_text(current_draft)
        audit_before = audit_voice_text(current_draft)
        short_take = cleaned
        if len(short_take) > 150 and "." in short_take:
            first_sentence = short_take.split(".", 1)[0].strip()
            if len(first_sentence) >= 24:
                short_take = first_sentence + "."
        casual_take = cleaned[0].lower() + cleaned[1:] if len(cleaned) > 1 else cleaned
        issues_note = (
            f"Flagged: {', '.join(audit_before['issues'])}."
            if audit_before["issues"]
            else "Current draft passes baseline guardrails; here are tighter variations."
        )
        return {
            "reasoning": "Audited the active editor draft against @surdma voice rules, stripped AI tells, and shaped 3 dynamic tone variations.",
            "reply": f"{issues_note} Pick any tone below to load it straight into the Action Desk.",
            "variants": [
                {"label": "Option 1", "angle": "Raw Field Notes", "text": cleaned},
                {"label": "Option 2", "angle": "Dry / Deadpan Wit", "text": short_take},
                {"label": "Option 3", "angle": "Gist & Banter", "text": casual_take},
            ],
        }

    if action_type == "original":
        topic = user_prompt.strip()
        if len(topic) < 8 or "original" in prompt_lower:
            return {
                "reasoning": "Picked Raw Field Notes, Playful Provocation, and Gist & Banter to give 3 distinct Lagos-dev original angles without robotic cadence.",
                "reply": "Here are 3 originals across 3 dynamic tones (payments friction, AI debugging, Lagos network reality). Load one to tweak before opening on X.",
                "variants": [
                    {
                        "label": "Option 1",
                        "angle": "Raw Field Notes",
                        "text": "most payment bugs aren't even the gateway failing, it's webhooks arriving twice while your retry job is still running.",
                    },
                    {
                        "label": "Option 2",
                        "angle": "Playful Provocation",
                        "text": "vibe coding feels very fast until you have to debug a race condition in code nobody actually read.",
                    },
                    {
                        "label": "Option 3",
                        "angle": "Gist & Banter",
                        "text": "nothing humbles a clean architecture diagram faster than bad network in lagos and users tapping submit three times.",
                    },
                ],
            }
        cleaned_topic = humanize_local_text(topic)
        return {
            "reasoning": "Shaped the prompt into 3 dynamic tones (Raw Field Notes, Dry / Deadpan Wit, Playful Provocation) with asymmetric phone-typed pacing.",
            "reply": "Drafted 3 dynamic tone options from your prompt. Click Load Draft on whichever one fits your mood.",
            "variants": [
                {
                    "label": "Option 1",
                    "angle": "Raw Field Notes",
                    "text": f"honestly the real headache with {cleaned_topic[:90].lower()} is the weird edge cases nobody thinks about until prod.",
                },
                {
                    "label": "Option 2",
                    "angle": "Dry / Deadpan Wit",
                    "text": f"every time {cleaned_topic[:80].lower()} trends, the actual fix still ends up being boring logging and proper retries.",
                },
                {
                    "label": "Option 3",
                    "angle": "Playful Provocation",
                    "text": f"people love overcomplicating {cleaned_topic[:85].lower()} when one boring queue would have let everyone sleep at night.",
                },
            ],
        }

    # Reply or Quote
    seed_excerpt = (target_text or user_prompt).strip()
    snippet = humanize_local_text(seed_excerpt)[:95].lower()
    is_naija_context = any(
        k in snippet for k in ("lagos", "naija", "nigeria", "naira", "omo", "wahala", "nepa", "mtn", "abeg", "paystack", "flutterwave")
    )
    if action_type == "quote":
        return {
            "reasoning": "Quotes sit on @surdma's own timeline, so I picked Raw Field Notes, Playful Provocation, and Dry / Deadpan Wit to stand on their own.",
            "reply": "Built 3 standalone quote takes across 3 dynamic tones. Keep it under 180 chars so the quoted card does the heavy lifting.",
            "variants": [
                {
                    "label": "Option 1",
                    "angle": "Raw Field Notes",
                    "text": "this is the exact part people skip until traffic hits and the database starts sweating.",
                },
                {
                    "label": "Option 2",
                    "angle": "Playful Provocation",
                    "text": "more teams need to see this before spinning up three extra services for something one worker handles.",
                },
                {
                    "label": "Option 3",
                    "angle": "Dry / Deadpan Wit",
                    "text": "shipping the boring version first really does save you six months of defending clever abstractions.",
                },
            ],
        }

    if is_naija_context:
        return {
            "reasoning": (
                "Detected Nigerian/Lagos thread context, so I picked Gist & Banter, Sharp Vernacular / Pidgin Touch, and Dry / Deadpan Wit."
            ),
            "reply": (
                "Drafted 3 dynamic Naija-aware replies. If the main post is crowded, check if a hot comment inside the thread is a sharper reply-to-reply target."
            ),
            "variants": [
                {
                    "label": "Option 1",
                    "angle": "Gist & Banter",
                    "text": "you can always tell who has actually tested this on lagos network and who only ran it on localhost.",
                },
                {
                    "label": "Option 2",
                    "angle": "Sharp Vernacular / Pidgin Touch",
                    "text": "omo once real users enter the app on bad network, all those clean assumptions go pack up immediately.",
                },
                {
                    "label": "Option 3",
                    "angle": "Dry / Deadpan Wit",
                    "text": "always works smoothly in the demo until somebody taps the button four times in traffic.",
                },
            ],
        }

    return {
        "reasoning": (
            f"Picked Raw Field Notes, Dry / Deadpan Wit, and Playful Provocation for this {action_type}"
            + (f" based on: '{snippet[:60]}'" if snippet else ".")
        ),
        "reply": (
            "Drafted 3 phone-typed replies across 3 dynamic tones with zero AI tells. Click Load Draft on whichever matches the thread's mood."
        ),
        "variants": [
            {
                "label": "Option 1",
                "angle": "Raw Field Notes",
                "text": "the first version is never the problem, it's keeping it sane six months later when all the weird edge cases pile up.",
            },
            {
                "label": "Option 2",
                "angle": "Dry / Deadpan Wit",
                "text": "you only really find out how much complexity you added when something breaks at 2am and you have to trace it half asleep.",
            },
            {
                "label": "Option 3",
                "angle": "Playful Provocation",
                "text": "half the bugs people blame on frameworks disappear the moment you keep the defaults boring.",
            },
        ],
    }


def _parse_llm_json(raw_text: str) -> dict[str, Any] | None:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(cleaned[start : end + 1])
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                return None
    return None


async def _call_live_llm(
    cfg: ProviderConfig,
    system_prompt: str,
    chat_messages: list[dict[str, str]],
) -> dict[str, Any] | None:
    """Call configured LLM provider and parse structured JSON response."""
    if not cfg.live or not cfg.api_key:
        return None

    try:
        async with httpx.AsyncClient(timeout=28.0) as client:
            if cfg.provider in ("openrouter", "openai"):
                headers = {
                    "Authorization": f"Bearer {cfg.api_key}",
                    "Content-Type": "application/json",
                }
                if cfg.provider == "openrouter":
                    headers["HTTP-Referer"] = "https://auravibe.local"
                    headers["X-Title"] = "AuraVibe Composer"
                body = {
                    "model": cfg.model,
                    "temperature": 0.7,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        *chat_messages[-8:],
                    ],
                }
                resp = await client.post(cfg.base_url, headers=headers, json=body)
                if resp.status_code != 200:
                    return None
                data = resp.json()
                content = (
                    ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                )
                return _parse_llm_json(content)

            if cfg.provider == "anthropic":
                headers = {
                    "x-api-key": cfg.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                }
                body = {
                    "model": cfg.model,
                    "max_tokens": 900,
                    "system": system_prompt,
                    "messages": chat_messages[-8:],
                }
                resp = await client.post(cfg.base_url, headers=headers, json=body)
                if resp.status_code != 200:
                    return None
                data = resp.json()
                blocks = data.get("content") or []
                text_parts = [
                    b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"
                ]
                return _parse_llm_json("\n".join(text_parts))
    except Exception:
        return None
    return None


def _sse(chunk: dict[str, Any]) -> str:
    return f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"


async def stream_composer_chat(
    *,
    session: Session,
    messages: list[dict[str, Any]],
    context: dict[str, Any],
) -> AsyncIterator[str]:
    """Stream Vercel AI SDK v1 UI Message chunks for the Composer Co-Pilot."""
    msg_id = f"msg_{uuid.uuid4().hex[:12]}"
    cfg = resolve_provider_config()

    action_type = str(context.get("actionType") or "reply")
    tid, handle, canonical_url = parse_tweet_reference(
        context.get("tweetId"), context.get("threadUrl")
    )

    yield _sse({"type": "start", "messageId": msg_id})
    yield _sse({"type": "start-step"})

    # Tool 1: Inspect target tweet if an ID or URL is provided
    target_info: dict[str, Any] | None = None
    if tid or canonical_url:
        tc_inspect = f"call_inspect_{uuid.uuid4().hex[:8]}"
        yield _sse(
            {
                "type": "tool-input-available",
                "toolCallId": tc_inspect,
                "toolName": "inspectTargetTweet",
                "input": {
                    "tweetId": tid,
                    "threadUrl": canonical_url,
                },
            }
        )
        target_info = await inspect_target_tweet(
            session, tweet_id=tid, thread_url=canonical_url
        )
        yield _sse(
            {
                "type": "tool-output-available",
                "toolCallId": tc_inspect,
                "output": target_info,
            }
        )

    # Convert UI messages to simple role/content turns
    chat_turns: list[dict[str, str]] = []
    for m in messages:
        role = m.get("role")
        if role not in ("user", "assistant"):
            continue
        txt = _extract_message_text(m)
        if txt:
            chat_turns.append({"role": role, "content": txt})

    last_user_prompt = next(
        (m["content"] for m in reversed(chat_turns) if m["role"] == "user"),
        "Draft 3 sharp options in @surdma voice.",
    )

    system_prompt = _build_system_prompt(context, target_info)
    llm_result = await _call_live_llm(cfg, system_prompt, chat_turns)
    used_engine = f"{cfg.provider}:{cfg.model}" if llm_result else "local:auravibe-voice-v1"
    payload = llm_result or _generate_local_response(last_user_prompt, context, target_info)

    # Reasoning part (collapsible trace in UI)
    reasoning_text = str(payload.get("reasoning") or "").strip()
    if reasoning_text:
        r_id = f"r_{uuid.uuid4().hex[:8]}"
        yield _sse({"type": "reasoning-start", "id": r_id})
        yield _sse({"type": "reasoning-delta", "id": r_id, "delta": reasoning_text})
        yield _sse({"type": "reasoning-end", "id": r_id})

    # Stream coaching text in small chunks for smooth UX
    reply_text = str(
        payload.get("reply")
        or "Here are voice-checked options ready to load into the Action Desk."
    ).strip()
    t_id = f"t_{uuid.uuid4().hex[:8]}"
    yield _sse({"type": "text-start", "id": t_id})
    words = reply_text.split(" ")
    for idx, word in enumerate(words):
        delta = word if idx == 0 else f" {word}"
        yield _sse({"type": "text-delta", "id": t_id, "delta": delta})
    yield _sse({"type": "text-end", "id": t_id})

    # Tool 2: Propose voice-audited draft variants with prebuilt X intent links
    raw_variants = payload.get("variants")
    if isinstance(raw_variants, list) and raw_variants:
        resolved_tid = tid or (target_info.get("tweet_id") if target_info else None)
        resolved_url = canonical_url or (target_info.get("thread_url") if target_info else None)
        final_variants = _finalize_variants(
            raw_variants,
            action_type=action_type,
            tweet_id=resolved_tid,
            thread_url=resolved_url,
        )
        if final_variants:
            tc_drafts = f"call_drafts_{uuid.uuid4().hex[:8]}"
            yield _sse(
                {
                    "type": "tool-input-available",
                    "toolCallId": tc_drafts,
                    "toolName": "proposeDrafts",
                    "input": {
                        "actionType": action_type,
                        "engine": used_engine,
                        "count": len(final_variants),
                    },
                }
            )
            yield _sse(
                {
                    "type": "tool-output-available",
                    "toolCallId": tc_drafts,
                    "output": {
                        "actionType": action_type,
                        "engine": used_engine,
                        "variants": final_variants,
                    },
                }
            )

    yield _sse({"type": "finish-step"})
    yield _sse({"type": "finish", "finishReason": "stop"})
    yield "data: [DONE]\n\n"
