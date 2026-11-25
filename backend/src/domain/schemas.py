"""Pure Pydantic v2 domain schemas shared across services, API, and CLI."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ItemKind = Literal["reply", "quote", "original", "repost", "spare_reply", "spare_quote"]
ItemStatus = Literal["unsent", "sent", "skipped"]
LikeStatus = Literal["unsent", "done"]
GradeTone = Literal["prime", "strong", "moderate", "stale"]


class DraftVariantDTO(BaseModel):
    label: str
    angle: str
    text: str
    tap_link: str


class AuthorIntelDTO(BaseModel):
    display_name: str
    handle: str
    cohort: str
    feed_source: str | None = None
    prior_engaged: bool = False
    followers: int | None = None


class SourceTweetDTO(BaseModel):
    text: str | None = None
    posted_at_lagos: str | None = None
    posted_at_utc: str | None = None
    url: str | None = None


class ThreadIntelDTO(BaseModel):
    views: str
    views_num: int | None = None
    likes: str
    likes_num: int | None = None
    replies: str
    replies_num: int | None = None
    retweets: str
    retweets_num: int | None = None
    age_min: int | None = None
    age_when_found_min: int | None = None
    synced_at_utc: str | None = None
    views_per_min: str
    views_per_min_num: int | None = None
    engagement_rate: str
    saturation_label: str
    freshness_label: str
    quality_score: int
    grade: str
    grade_tone: GradeTone
    freshness_score: int
    openness_score: int
    traction_score: int
    verdict: str


class GrowthComponentsDTO(BaseModel):
    reach: int
    opportunity: int
    freshness: int
    momentum: int
    fit: int


class GrowthPriorityDTO(BaseModel):
    score: int
    grade: str
    tone: GradeTone
    base: int
    risk: int
    risk_flags: list[str]
    bot_safety: str
    components: GrowthComponentsDTO
    why: str


class EnrichedItemDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    n: int
    kind: ItemKind
    section: str | None = None
    send_at: str | None = None
    tweet_id: str | None = None
    thread_url: str | None = None
    author_handle: str
    author_followers: int | None = None
    posted_at_lagos: str | None = None
    posted_at_utc: str | None = None
    age_when_found_min: int | None = None
    age_note: str | None = None
    flag_over_45: bool = False
    context: str | None = None
    text: str
    item_status: ItemStatus = "unsent"
    tap_link: str
    verified_on_x: bool = False
    verified_url: str | None = None
    author_intel: AuthorIntelDTO
    source_tweet: SourceTweetDTO | None = None
    thread_intel: ThreadIntelDTO | None = None
    draft_variants: list[DraftVariantDTO] = Field(default_factory=list)
    growth: GrowthPriorityDTO | None = None


class LikeTargetDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    tweet_id: str
    handle: str
    why: str | None = None
    tap_link: str
    status: LikeStatus = "unsent"


class BatchSummaryDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run: str
    date: str
    slot: str
    window: str | None = None
    account: str
    user_id: str
    status: str
    note: str | None = None
    goal: str | None = None
    imported_from: str | None = None
    created_at: datetime
    expires_at: datetime | None = None
    queue_count: int = 0
    sent_count: int = 0
    skipped_count: int = 0
    spares_count: int = 0
    likes_count: int = 0


class BatchDetailDTO(BatchSummaryDTO):
    report_md: str | None = None
    likes: list[LikeTargetDTO] = Field(default_factory=list)


class AutonomousControlsDTO(BaseModel):
    auto_reply: bool = True
    auto_quote: bool = False
    auto_like: bool = True
    auto_original: bool = False
    stagger_minutes: int = Field(default=12, ge=5, le=60)


class BrowserConfigDTO(BaseModel):
    tool: str = "agent-browser"
    session: str = "auravibe-b225eeac6ef5"
    auto_connect: bool = True
    pin_tab: bool = True
    tab_hint: str = "t4"
    target_url: str = "https://x.com/home"
    isolated_browser_allowed: bool = False


class AppSettingsDTO(BaseModel):
    account: str = "surdma"
    user_id: str = "4143323021"
    mode: str = "on-demand"
    niche_lock: bool = True
    browser: BrowserConfigDTO = Field(default_factory=BrowserConfigDTO)
    headless_mode: bool = True
    autonomous_mode: bool = False
    autonomous_controls: AutonomousControlsDTO = Field(default_factory=AutonomousControlsDTO)
