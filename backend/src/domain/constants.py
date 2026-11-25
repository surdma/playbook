"""Domain constants: avoid patterns, cohorts, age caps, and epoch."""

from __future__ import annotations

from datetime import timedelta, timezone

TWITTER_EPOCH_MS = 1288834974657
LAGOS_TZ = timezone(timedelta(hours=1))

WEEKDAY_AGE_CAP_MIN = 45
WEEKEND_AGE_CAP_MIN = 60
QUEUE_MAX_AGE_MINUTES = 60
DEFAULT_MIN_FOLLOWERS = 800

AVOID_PATTERNS: tuple[str, ...] = (
    r"\b(tinubu|obi|soludo|atiku|anambra election|pdp|apc)\b",
    r"\b(church|pastor|imam|sharia|bible verse)\b",
    r"\b(rip\b|condolence|passed away|boat mishap|killed|murder|rape|child.?abuse)\b",
    r"\b(follow\s*for\s*follow|follow\s*back|let'?s connect\s*[!.]|drop your (handle|project))\b",
    r"\b(airdrop|giveaway|whitelist|mint now|100x|gm web3 fam)\b",
)

CROSSOVER_PATTERNS: tuple[str, ...] = (
    r"\b(premier league|epl|kick.?off|hat-?trick|goalkeeper)\b",
    r"\b(davido|burna|wizkid|rema|celeb)\b",
)

COHORT_MAP: tuple[tuple[str, str], ...] = (
    ("ai_dev_large", "AI / Dev Leader"),
    ("crypto_web3_large", "Crypto / Web3 Media"),
    ("naija_tech", "Naija Tech"),
    ("thebuzter_tier_a", "Tier A Mutual"),
    ("thebuzter_tier_b", "Tier B Network"),
    ("thebuzter_tier_c", "Tier C Reach"),
)

SOURCE_LABELS: dict[str, str] = {
    "following": "Following Feed",
    "naija_tech": "Naija Tech",
    "crypto_web3": "Crypto / Web3",
    "for_you": "For You Discovery",
}

AURAVIBE_TONES: tuple[dict[str, str], ...] = (
    {
        "id": "gist_banter",
        "label": "Gist & Banter",
        "vibe": "Casual, conversational, slightly cheeky — like sharing gist with people who get the joke.",
        "best_for": "Everyday observations, relatable tech/work pain, lighthearted hot takes.",
    },
    {
        "id": "dry_wit",
        "label": "Dry / Deadpan Wit",
        "vibe": "Straight-faced understatement when something absurd or frustrating happens.",
        "best_for": "Bugs, client requests, market swings, overhyped tools, outages.",
    },
    {
        "id": "playful_provocation",
        "label": "Playful Provocation",
        "vibe": "Teasing an industry habit or common assumption without sounding bitter or preachy.",
        "best_for": "Architecture choices, productivity myths, workflow habits, AI hype.",
    },
    {
        "id": "raw_field_notes",
        "label": "Raw Field Notes",
        "vibe": "Honest, unpolished behind-the-scenes reflection right after something breaks or clicks.",
        "best_for": "Shipping features, hard lessons, debugging sessions, payment/backend trade-offs.",
    },
    {
        "id": "sharp_vernacular",
        "label": "Sharp Vernacular / Pidgin Touch",
        "vibe": "Natural Nigerian English with light, well-placed Pidgin or Lagos cadence where it fits.",
        "best_for": "Cultural commentary, hustle/work realities, community threads, Naija tech banter.",
    },
)

DEFAULT_TONE_LABELS: tuple[str, str, str] = (
    "Raw Field Notes",
    "Dry / Deadpan Wit",
    "Gist & Banter",
)
