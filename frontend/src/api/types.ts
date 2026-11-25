export type ItemKind =
  | "reply"
  | "quote"
  | "original"
  | "repost"
  | "spare_reply"
  | "spare_quote";

export type ItemStatus = "unsent" | "sent" | "skipped";
export type LikeStatus = "unsent" | "done";
export type GradeTone = "prime" | "strong" | "moderate" | "stale";

export interface DraftVariant {
  label: string;
  angle: string;
  text: string;
  tap_link: string;
}

export interface AuthorIntel {
  display_name: string;
  handle: string;
  cohort: string;
  feed_source: string | null;
  prior_engaged: boolean;
  followers: number | null;
}

export interface SourceTweet {
  text: string | null;
  posted_at_lagos: string | null;
  posted_at_utc: string | null;
  url: string | null;
}

export interface ThreadIntel {
  views: string;
  views_num: number | null;
  likes: string;
  likes_num: number | null;
  replies: string;
  replies_num: number | null;
  retweets: string;
  retweets_num: number | null;
  age_min: number | null;
  age_when_found_min: number | null;
  synced_at_utc: string | null;
  views_per_min: string;
  views_per_min_num: number | null;
  engagement_rate: string;
  saturation_label: string;
  freshness_label: string;
  quality_score: number;
  grade: string;
  grade_tone: GradeTone;
  freshness_score: number;
  openness_score: number;
  traction_score: number;
  verdict: string;
}

export interface GrowthComponents {
  reach: number;
  opportunity: number;
  freshness: number;
  momentum: number;
  fit: number;
}

export interface GrowthPriority {
  score: number;
  grade: string;
  tone: GradeTone;
  base: number;
  risk: number;
  risk_flags: string[];
  bot_safety: string;
  components: GrowthComponents;
  why: string;
}

export interface EnrichedItem {
  id: number;
  batch_id: number;
  n: number;
  kind: ItemKind;
  section: string | null;
  send_at: string | null;
  tweet_id: string | null;
  thread_url: string | null;
  author_handle: string;
  author_followers: number | null;
  posted_at_lagos: string | null;
  posted_at_utc: string | null;
  age_when_found_min: number | null;
  age_note: string | null;
  flag_over_45: boolean;
  context: string | null;
  text: string;
  item_status: ItemStatus;
  tap_link: string;
  verified_on_x: boolean;
  verified_url: string | null;
  author_intel: AuthorIntel;
  source_tweet: SourceTweet | null;
  thread_intel: ThreadIntel | null;
  draft_variants: DraftVariant[];
  growth: GrowthPriority | null;
}

export interface LikeTarget {
  id: number;
  batch_id: number;
  tweet_id: string;
  handle: string;
  why: string | null;
  tap_link: string;
  status: LikeStatus;
}

export interface BatchSummary {
  id: number;
  run: string;
  date: string;
  slot: string;
  window: string | null;
  account: string;
  user_id: string;
  status: string;
  note: string | null;
  goal: string | null;
  imported_from: string | null;
  created_at: string;
  expires_at?: string | null;
  queue_count: number;
  sent_count: number;
  skipped_count: number;
  spares_count: number;
  likes_count: number;
}

export interface BatchDetail extends BatchSummary {
  report_md: string | null;
  likes: LikeTarget[];
}

export interface BatchItemsResponse {
  batch_id: number;
  queue: EnrichedItem[];
  spares: EnrichedItem[];
}

export interface AppSettings {
  account: string;
  user_id: string;
  mode: string;
  niche_lock: boolean;
  browser: {
    tool: string;
    session: string;
    auto_connect: boolean;
    pin_tab: boolean;
    tab_hint: string;
    target_url: string;
    isolated_browser_allowed: boolean;
  };
  headless_mode: boolean;
  autonomous_mode: boolean;
  autonomous_controls: {
    auto_reply: boolean;
    auto_quote: boolean;
    auto_like: boolean;
    auto_original: boolean;
    stagger_minutes: number;
  };
}

export interface HealthResponse {
  status: string;
  version: string;
  used_ids_count: number;
  server_time_utc: string;
}

export interface ItemStatusUpdateResponse {
  ok: boolean;
  item: EnrichedItem;
  batch_status: string;
}

export interface BatchSyncResponse {
  batch_id: number;
  refreshed: number;
  cached_skipped: number;
  failed: number;
  synced_at_utc: string;
}

export interface BatchPullPayload {
  source?: "cdp" | "api" | "playwright";
  max_items?: number;
  weekend?: boolean;
}

export interface BatchPullResponse {
  batch: BatchSummary;
  purged_batches: number;
  collected_count: number;
  kept_count: number;
  dropped_count: number;
  spares_count: number;
  likes_count: number;
  draft_engine: string;
  pulled_at_utc: string;
  expires_at_utc: string;
}

export interface BatchVerifyResponse {
  batch_id: number;
  verified_count: number;
  verified_item_ids: number[];
  batch_status: string;
  verified_at_utc: string;
}

export interface BrowserCheckResponse {
  attached: boolean;
  session: string;
  mode: string;
  headless_mode: boolean;
  url: string | null;
  title: string | null;
  error: string | null;
}

export interface BrowserExecuteResponse {
  ok: boolean;
  opened: string;
  headless_mode: boolean;
  output: string;
}

export interface LikeStatusUpdateResponse {
  ok: boolean;
  like: LikeTarget;
}

export interface BatchReportResponse {
  batch_id: number;
  report_md: string;
  generated: boolean;
}

export type ComposerIntentType = "reply" | "quote" | "original" | "like" | "repost";

export interface IntentBuildPayload {
  type: ComposerIntentType;
  text?: string;
  tweet_id?: string | null;
  thread_url?: string | null;
}

export interface IntentBuildResponse {
  ok: boolean;
  tap_link: string;
}

export interface ComposerStatusResponse {
  provider: string;
  model: string;
  live: boolean;
}

export interface ComposerInspectPayload {
  tweet_id?: string | null;
  thread_url?: string | null;
}

export interface ComposerInspectResponse {
  found: boolean;
  source: string;
  tweet_id: string | null;
  handle: string | null;
  display_name?: string | null;
  thread_url: string | null;
  text: string | null;
  posted_at_lagos?: string | null;
  likes?: number | null;
  replies?: number | null;
  note?: string | null;
}

export interface ComposerDraftAudit {
  length: number;
  words: number;
  under280: boolean;
  noHashtag: boolean;
  noEmDash: boolean;
  noAiTells: boolean;
  issues: string[];
  passed: boolean;
}

export interface ComposerDraftVariant {
  label: string;
  angle: string;
  text: string;
  audit: ComposerDraftAudit;
  tap_link: string | null;
}

export interface ComposerToolDraftsOutput {
  actionType: ComposerIntentType;
  engine: string;
  variants: ComposerDraftVariant[];
}

export interface SettingsPatchPayload {
  mode?: string;
  niche_lock?: boolean;
  headless_mode?: boolean;
  autonomous_mode?: boolean;
  autonomous_controls?: Partial<AppSettings["autonomous_controls"]>;
}
