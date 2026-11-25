# AuraVibe Playbook

**Portable, end-to-end operating manual for @surdma's organic X growth workflow.**

Compiled 22 November 2026 from saved queues and reports (10–21 Nov 2026), the 10 Nov timing study, the 8 Nov and 20 Nov growth audits, TheBuzter packages and target map, the installed voice/growth skills (conversation-ng, humanizer-ng, social-post-ng, thebuzter, tweet-writer, x-api-mcp-guide, spaceagent), and the standing rules that were actually used in live runs. Times in this document are **Africa/Lagos (WAT, UTC+1)** unless a timestamp is marked otherwise. Nigeria has no daylight-saving time.

This is a workflow manual, not a vendor system prompt. It does not contain API keys, session cookies, Chat PINs, or passwords. Use environment variables and a local `x_storage_state.json` that never gets committed or pasted into chat.

---

## How to use this document

You can reproduce AuraVibe with any of:

- A TUI or CLI coding agent (Claude Code, Codex CLI, OpenCode, Aider, Gemini CLI, or similar), using the copy-paste prompts in `playbook/SYSTEM_PROMPT.md` and `playbook/USER_PROMPT.md`.
- A smaller open-weight model (Qwen, Llama, DeepSeek, via Ollama or OpenRouter), using `playbook/USER_PROMPT_SMALL_MODEL.md` and its step-by-step JSON checkpoints.
- The official X API v2, using `playbook/collect_candidates_api.py`.
- A logged-in browser driven by Playwright or another browser agent, using `playbook/collect_candidates_playwright.py`.

Typical path on a fresh machine:

1. Copy this folder (`AURAVIBE_PLAYBOOK.md` plus `playbook/`).
2. Collect already-used tweet IDs: `python playbook/extract_used_ids.py ./auravibe ./thebuzter -o used_ids.txt`.
3. Collect candidates with the API or the browser script.
4. Score them: `python playbook/score_candidates.py candidates.json --used-ids used_ids.txt --out scored.json`.
5. Paste the system prompt + per-run prompt into your agent, attach `scored.json` and `used_ids.txt`, and have it write the postqueue JSON and the markdown report.
6. You (Surdma) review the drafts and tap the intent links, or say which numbered items to send. The agent does not post by itself.

Companion files live in `/workspace/auravibe/playbook/` (this playbook is also copied there):

| File | Role |
|---|---|
| `SYSTEM_PROMPT.md` | Model-agnostic system prompt |
| `USER_PROMPT.md` | Per-run prompt |
| `USER_PROMPT_SMALL_MODEL.md` | Explicit step list for weaker models |
| `collect_candidates_api.py` | X API v2 collector (read-only) |
| `collect_candidates_playwright.py` | Browser collector (read-only) |
| `score_candidates.py` | Freshness / avoid-list / used-id filter |
| `encode_intent.py` | Builds tap links |
| `snowflake.py` | Tweet-id to Lagos time |
| `extract_used_ids.py` | Dedupe list from old queues |
| `seed_accounts.json` | Seed handles |
| `postqueue.schema.json` | Output schema |
| `run_batch.sh`, `cron.example`, `auravibe.service`, `auravibe.timer`, `github-actions-auravibe.yml` | Scheduling |

---

## 1. Purpose, goals, and account profile

### 1.1 What AuraVibe is

AuraVibe is @surdma's **outbound** organic growth engine for X. It scouts fresh, in-niche posts, drafts replies first, then a small number of quotes and originals, and hands him prefilled tap links (or, if he asks, posts one approved item at a time). The growth model, confirmed by his own numbers, is:

- **Replies are the discovery engine.** Other people's living threads are how a small account gets seen.
- **Originals build authority and start conversations in a small circle.** They do not travel the way a good reply does.
- **The profile converts.** A visitor who clicks through needs a clear bio and, ideally, a pinned post.

TheBuzter is the **inbound** counterpart: it drafts replies to people who already replied to, mentioned, or quoted him, plus likes. SpaceAgent is an optional scout for live or upcoming X Spaces. Neither of those replaces AuraVibe.

### 1.2 Goals (and what is not a promise)

The standing goal is growth of impressions, visibility, and followers, while staying recognisably a Lagos backend / AI / crypto builder. A short-term target used in mid-November 2026 was 100 followers by Sunday 22 Nov (he was at 83 on 20 Nov, a gap of 17). Treat targets as aims, not guarantees. Public metrics do not tell you which post caused a follow, so never attribute a follow to a specific reply unless you actually have attribution data.

### 1.3 Account

| Field | Value |
|---|---|
| Name | Sodiq Opeyemi Oladejo |
| Handle | @surdma (previously @iamBlizinKiss) |
| User id | `4143323021` |
| Account since | November 2015 |
| Location | Lagos, Nigeria (Festac Town, Amuwo-Odofin). Timezone Africa/Lagos, WAT, UTC+1 |
| Link | https://founder.relvor.org |
| Other public links | github.com/surdma, github.org relvorlabs, linkedin.com/in/surdma, t.me/surdma, linktr.ee/surdma |
| Work | Backend engineer: payments, ride-hailing, real-time systems. VP Engineering at MilliHub / Sabi Ride (also tied to SabiGo). Founder of Relvor Limited |
| Building | Leja — https://leja.relvor.org — Africa residential ecosystem OS for witnessed, consent-gated records (rent, agreements, service work, stays, property activity). **Not shipped.** |
| Stack | TypeScript, Node, NestJS (about 3 years). 3–4 years paid experience; never claim 5+. 0 years PHP/Laravel |
| Blue verified | Yes, as of the 20 Nov 2026 profile pull |
| Followers snapshots | 65 (earlier baseline) → 70 (8 Nov) → 74 (10 Nov) → 83 (20 Nov ~18:10 Lagos) |
| Bio as of 20 Nov 2026 | `Backend Engineer, real-time systems, chains that produce blocks. Chief Architecture Officer / VP Eng at MilliHub. Founder, Relvor Limited.` |
| Suggested clearer bio (proposed 20 Nov, only apply if he agrees) | `Backend engineer in Lagos. VP Eng at MilliHub (Sabi Ride). Founder, Relvor. Payments, ride-hailing, real-time systems.` |
| Pinned post as of 20 Nov | None. A short identity pin was drafted: `i write backend for payments and ride-hailing in lagos. vp eng at millihub, and i'm building relvor on the side.` |

The 20 Nov diagnosis still matters: "chains that produce blocks" is unclear to a visitor, and "Chief Architecture Officer / VP Eng at MilliHub" hides Sabi Ride. Replies should never brag those titles anyway.

### 1.4 Niche (what to join)

- Backend engineering, infrastructure, payments, ride-hailing, real-time systems, webhooks, retries, databases, system design.
- AI, coding tools, agents, "vibe coding" vs agentic coding vs actual engineering judgement.
- Startups and founders, when the angle is building, not celebrity.
- Blockchain, crypto, web3, especially the builder / payments / on-ramp / infrastructure side, and Naija-relevant regulation (CBN, naira stablecoins, VASP rules) when there is a real engineering or payments angle.
- Naija / African tech: jobs, tools, "what do you actually run in prod", local fintech.

From 21 Nov 2026, this lock is strict even when chasing growth: **no football, celebrity, relationship or general gossip** unless he explicitly asks for a crossover batch. Earlier batches (especially the 20 Nov late queue and the 21 Nov morning football queue) did use those rooms because they had historically produced big impressions; he then rejected that approach. The playbook follows the later rule.

### 1.5 What never to claim

- Leja has not shipped. URL is only https://leja.relvor.org. Never substitute a `.ng` domain. Do not drop a Leja link just because a thread is "about property" or "about Africa."
- Do not invent personal incidents, outages, customer names, revenue, user counts, or "we handled X transactions."
- Do not invent fixture venues, scorelines, or product claims when riding a news post. (A real failure: a 20 Nov Chelsea draft implied Elland Road; the match was at Stamford Bridge. Do not repeat that class of error.)
- Do not claim 5+ years of experience, PHP/Laravel, or a disability. Do not bluff titles that are already on the profile, and do not use them as a reply opener.
- Specificity must come from the thread itself, from a cited public figure in that post, or from general engineering knowledge (e.g. "retries can double-charge if the work is not idempotent"). If you lack a verified detail, stay general or skip.

---

## 2. Run modes and timing

AuraVibe's schedule has moved. Use the **current** mode unless he asks to restore a cadence.

### 2.1 Current default: on-demand (from 21 Nov 2026)

He paused the scheduled routine to save usage. A run starts when he asks (for example "start auravibe", "draft new auravibe"). Scout whatever is live *now*, in-niche, and still collecting replies. There is no obligation to fill every historic section in one pass.

### 2.2 Historic cadences (restore only if asked)

**Until 10 Nov 2026 (original plan):** roughly 07:00, 13:00 and 18:00 Lagos, with a poor section split (vibe + agentic + AI at 07:00; backend + blockchain at 13:00; crypto + web3 at 18:00). The 10 Nov timing study showed 07:00 is a trough for almost everything except raw web3 volume, and web3 does not belong at 18:00.

**10–20 Nov 2026, recommended 3x daily** after the timing study:

| Run | Deliver drafts (Lagos) | Sections | Reply window (Lagos) |
|---|---|---|---|
| Morning | 08:30 | Vibe coding hype, agentic AI, web3 | 09:00–11:00 (web3 until 12:00) |
| Midday | 12:30 | Backend engineering, AI | 13:00–15:30 (AI can run to 16:30) |
| Evening | 18:00 | Crypto, blockchain (web3 only if something strong is still live) | 18:30–20:30 |

**20 Nov 2026:** temporarily 2x daily, about 12:30 and 18:00, to cut usage. Morning dropped.

**TheBuzter:** historically around 19:00 Lagos; from 20 Nov, weekdays only, inbound only. Do not let it generate another full outbound package.

**SpaceAgent:** historically sat at 17:00, just before the evening run. Optional.

### 2.3 Late and weekend variants

- **Late (evening hunt):** when a daytime batch was thin, or a Friday/Saturday night still has live conversational threads. Same rules, often a tighter 8-minute spacing, still no padding. The 20 Nov 21:00–22:36 late batch is the template — but that one mixed football and gossip, which is now off-limits unless he lifts the niche lock.
- **Weekend tech is slower.** Allow a still-active large thread up to ~60 minutes old, and flag anything over 45. Do not invent "connect / what are you building this weekend" replies from tiny engagement-pod accounts. The 21 Nov tech batch is the template: a short, honest set plus originals, and a note that a later US-morning hunt may be richer.
- **US morning in Lagos is mid-to-late afternoon, about 15:00–18:00** (roughly 3–5pm and a bit after). That is when global AI, crypto and backend volume actually peak. If he asks for a second Saturday tech pass, aim at that window, not 07:00.

### 2.4 When the rooms are actually alive (from the 10 Nov study)

Volume is 7-day English `-is:retweet` counts, converted to Lagos hours. These are volume patterns, not a promise that a given hour will have a viral thread.

| Section | Strongest Lagos hours | Stronger weekdays | Notes |
|---|---|---|---|
| Vibe coding | 16:00–19:00 globally; Naija already awake 09:00–11:00 | Tue–Fri | Morning run is for Naija / early conversations, not the global peak |
| Agentic AI | 15:00–18:00, plus some early threads 06:15–08:06 and a late wave ~19:00 | Mon–Thu | |
| AI | 15:00–18:00 | Tue–Thu | Do not put AI at 07:00 |
| Backend | 16:00–18:00 volume; high-engagement originals often 12:29–15:41 | Wed, then mid-week | His own best *median* reply block was 13:00–14:00 |
| Blockchain | 14:00–17:00, still high at 18:00 | Tue–Thu | Evening run in Lagos = US daytime |
| Crypto | 16:00–19:00 (US market hours) | Wed–Thu | Topic search is very spammy; prefer known accounts |
| Web3 | **Morning-heavy:** 07:00, then 10:00–12:00 | Weekdays | Do not leave this section for 18:00 |
| Naija tech | 10:00–12:00, then 09:00, 13:00, 15:00 | Tue, Wed, Mon, Fri | Late morning to mid-afternoon room. Sunday is the weakest |

Windows to avoid: **00:00–06:30 Lagos**; spraying 8–10 replies inside 5–20 minutes (7–8 Nov bursts had medians of 5–6 impressions); posting originals at 07:00 (his 07:00–07:14 originals did 15 and 19 impressions); chasing cashtag / airdrop trends.

Deliver drafts 15–30 minutes before the first send slot. He should send replies first, spaced out, while the parent is still fresh. Originals are optional and come after the first replies, not as a blast at the top of the hour.

### 2.5 TheBuzter inbound mode

Separate from AuraVibe outbound. When asked, or on the weekday 19:00 slot if that cadence is restored:

1. Collect replies, mentions and quotes of @surdma from the last 24 hours (`GET /2/users/4143323021/mentions`, plus `to:surdma` / `@surdma` search as backup — empty `to:surdma` is not proof of no replies).
2. Skip anything he already answered. Skip acknowledgements that close the exchange ("exactly", "lol", emoji-only).
3. Draft a real answer that addresses their point, in voice, with a tap link.
4. Like their inbound reply **and** their latest original post (reciprocity).
5. Do not use this mode to generate a fresh 8–10 cold-reply outbound package.

---

## 3. Sourcing pipeline

### 3.1 Shared principles (both API and browser)

Do this in order, every run:

1. **Load used IDs** from previous `postqueue_*.json`, `livebatch_*.json`, `report_*.md`, and `/workspace/thebuzter/links_*.txt`. Never reuse a parent tweet already drafted or sent.
2. **Home timeline first, then accounts he follows** (standing rule from 20 Nov 2026). Last 1–3 hours of originals. This is how you catch people already adjacent to him.
3. **Seed / watchlist walk.** For each section, pull the latest originals from the seed accounts in `seed_accounts.json` (and TheBuzter tiers A/B, plus a tight list of Tier C only if the post is fresh).
4. **Trends.** Nigeria WOEID `23424908`, Lagos `1398823`, optionally worldwide `1`. Only ride a trend that is credibly in-niche (a model launch, a BTC move, a CBN/VASP rule, a Naija tech story). Skip music pile-ons, election tags, meme cashtags.
5. **Topic search as fallback.** Prefer `from:handle` on large known accounts. Broad `min_likes` keyword search, especially in crypto/web3, fills with job posts, shill threads and engagement pods. Inspect the author before keeping a hit.
6. **Read the thread.** For every shortlist item, open the conversation and read the post plus a sample of top replies (at least five when they exist, more on a busy thread). Note what is already said.
7. **Refresh metrics** on the finalists just before you lock the queue, because a 3-minute-old Elon post can have 10 replies at discovery and 139 six minutes later.
8. **Do not pad.** If Saturday morning only produced three live large in-niche threads, deliver those plus originals and say so.

### 3.2 Mapping the tools used in historic AuraVibe runs to public X API v2

Historic runs used a sanctioned X read surface (hosted MCP / built-in public reads). Those tools are **not** required. This table is the portable equivalent. Prefer the official API. Do not scrape session tokens out of a browser to mint your own API access.

| Job | Tool name used in historic runs | Public X API v2 |
|---|---|---|
| Recent / topical search | `search_posts_all` with `start_time`, `sort` recency or relevancy, expansions and fields | `GET /2/tweets/search/recent` (last 7 days, all developers). Full archive is `GET /2/tweets/search/all` (pay-per-use / Enterprise). Query max 512 chars on self-serve recent search, 1,024 on full-archive |
| Volume by hour (timing study) | `get_posts_counts_recent` | `GET /2/tweets/counts/recent` |
| Lookup handles | `get_users_by_username` / `get_users_by_usernames` | `GET /2/users/by/username/:username` or `GET /2/users/by?usernames=` (up to 100). `search_users` was often unavailable; do not depend on it |
| A user's originals | `get_users_posts` (numeric id, exclude replies and retweets) | `GET /2/users/:id/tweets?exclude=retweets,replies` |
| Home timeline | `get_users_timeline` on the authenticated user | `GET /2/users/:id/timelines/reverse_chronological` (**user-context** OAuth, not app-only Bearer) |
| Mentions of him | `get_users_mentions` on `4143323021` | `GET /2/users/4143323021/mentions` (user-context recommended) |
| One or many posts | `get_posts_by_id` / `get_posts_by_ids` | `GET /2/tweets/:id` or `GET /2/tweets?ids=` |
| Conversation / top replies | search `conversation_id:<id>` | `GET /2/tweets/search/recent?query=conversation_id:ID` (optionally `is:reply`) |
| Trends | `get_trends_by_woeid` | `GET /2/trends/by/woeid/:woeid` with `1` / `23424908` / `1398823` |
| Post (only after exact approval) | `create_posts` | `POST /2/tweets` |
| Like / repost (only after approval, usually tap links instead) | like / retweet tools | `POST /2/users/:id/likes`, `POST /2/users/:id/retweets` |

Always request:

```
tweet.fields=created_at,public_metrics,author_id,lang,conversation_id,referenced_tweets,text
user.fields=created_at,description,public_metrics,verified,location,username,name
expansions=author_id,referenced_tweets.id,referenced_tweets.id.author_id
```

Page with `next_token` / `pagination_token` until it is absent or you have enough. Handle `200` responses that also contain `errors[]` by using `data` and skipping the listed ids. Usernames are 1–15 characters of `A–Z a–z 0–9 _`. Longer "handles" will 404.

### 3.3 X API v2 route

#### Auth

- **App-only Bearer** (`X_BEARER_TOKEN`) is enough for recent search, user lookup, user tweets, tweet lookup, and (if your project has them) counts and trends.
- **User-context access token** (`X_USER_ACCESS_TOKEN`, OAuth 2.0 PKCE or OAuth 1.0a) is required for the home timeline and is the reliable way to read mentions.
- Put tokens only in the environment or a `chmod 600` `.env` that is not committed. Never paste a token into chat, into the playbook, or into a GitHub Actions log.

A minimal call:

```bash
curl -sS "https://api.x.com/2/tweets/search/recent?query=$(python3 -c 'from urllib.parse import quote; print(quote("from:OpenAI -is:retweet -is:reply", safe=""))')&max_results=10&tweet.fields=created_at,public_metrics,author_id,conversation_id,text&expansions=author_id&user.fields=username,public_metrics" \
  -H "Authorization: Bearer ${X_BEARER_TOKEN}"
```

#### Search operators (API vs web — do not mix them)

On the **API**, spaces are AND. Group with parentheses. Quote phrases. Typical core operators (confirm against https://docs.x.com/x-api/posts/search/integrate/operators, because access and names have changed more than once):

| Operator | Meaning | Notes |
|---|---|---|
| `from:handle` | Posted by | Best high-precision query |
| `to:handle` | Replies to | Can return 0 even when mentions exist; use the mentions endpoint |
| `@handle` | Mentions |
| `"phrase"` | Exact phrase |
| `lang:en` | Language |
| `-is:retweet` `-is:reply` | Exclude retweets / replies | Use on almost every scout query so you draft against originals |
| `is:verified` `has:images` `has:links` `url:` | Filters |
| `conversation_id:ID` | Whole thread |
| `min_likes:N` `min_replies:N` `min_reposts:N` | Engagement floors | API spelling. These were deprecated in Jan 2026 and later restored; if you get a 400, drop them and filter in software |
| `since:` `until:` or `start_time` / `end_time` query params | Time window | Prefer the endpoint's `start_time` ISO-8601 param (`2026-11-21T09:00:00Z`) |

**Web search / advanced search uses different names.** `min_faves:` and `min_retweets:` work on x.com and **will 400 on the API**. On the API you must write `min_likes:` and `min_reposts:`.

In live AuraVibe work, `min_likes` / `min_faves` was often ignored or returned junk. Treat it as a weak hint, then filter on `public_metrics` yourself. For crypto especially, `from:Cointelegraph OR from:whale_alert OR from:WatcherGuru` beats a generic `bitcoin min_likes:20` search.

#### Example queries by section

Tighten with `start_time` of 60–90 minutes ago (180 minutes on a slow weekend, then filter hard).

```
# Backend
("backend" OR "system design" OR nestjs OR idempotent OR webhook OR postgres OR "rate limit") lang:en -is:retweet -is:reply

# AI / tools / vibe vs agents
("vibe coding" OR agentic OR "coding agent" OR "claude code" OR cursor OR "gpt") lang:en -is:retweet -is:reply

# Seed-first alternative (preferred for large voices)
from:karpathy OR from:sama OR from:gdb OR from:OpenAI OR from:AnthropicAI OR from:levelsio OR from:dhh OR from:ThePrimeagen OR from:theo OR from:rauchg OR from:swyx OR from:cursor_ai

# Crypto / markets
from:Cointelegraph OR from:WatcherGuru OR from:whale_alert OR from:CoinDesk OR from:BitcoinMagazine OR from:unusual_whales

# Web3 / builders
(web3 OR "smart contract" OR solana OR ethereum OR "on-chain") lang:en -is:retweet -is:reply

# Naija tech
(Nigeria OR Nigerian OR Lagos OR Naija) (tech OR developer OR fintech OR backend OR AI OR crypto) lang:en -is:retweet -is:reply
from:TechCabal OR from:techpointafrica OR from:Nairametrics OR from:unicodeveloper OR from:markessien

# Inbound
to:surdma OR @surdma
```

#### Rate limits

Official numbers change with product packaging (older "Basic / Pro / Academic" names have been reshuffled). As of an October 2026 third-party recap of X's own docs: recent search was documented around **450/15 min app-only** in one table and **60/15 min** in a migration table — do not hard-code a number you have not checked. Practical rules that have not changed:

- On **429**, read `x-rate-limit-reset` (unix seconds), wait, retry **once**. Do not retry a 400 unchanged.
- On **401**, the token is missing or stale. Re-auth. Do not start dumping cookies into curl.
- On **5xx**, back off and check https://developer.x.com/status.
- Historic hosted-read runs also hit a **daily read cap** (in one 21 Nov run, a 1000-read day that reset at 00:00 UTC). If your agent or project has a daily cap, spend reads on seed timelines and finalist lookups, not on endless keyword pages.
- Pace even when you are under the cap: 300–500 ms between user-timeline calls is plenty.

Use `playbook/collect_candidates_api.py` rather than reinventing the client. It is read-only.

### 3.4 Browser / Playwright route

Use this when you have no API key, or when you specifically need the **home / Following** feed that app-only auth cannot see.

#### Login once, persist the session

```bash
pip install playwright
playwright install chromium
python playbook/collect_candidates_playwright.py --login
# A window opens. You log in yourself. Press Enter in the terminal.
# Session is written to $X_STORAGE_STATE or ./x_storage_state.json.
```

The storage state is a cookie bundle. Keep it `chmod 600`, out of git, out of chat, out of screenshots. To reuse:

```python
context = browser.new_context(storage_state="x_storage_state.json")
```

Alternatively, `launch_persistent_context(user_data_dir="~/x-profile")` so Chromium keeps the profile the way a normal desktop would.

You log in. The agent does not ask for, accept, or type your password, 2FA code, or backup codes in chat.

#### Exact x.com URLs

| Need | URL |
|---|---|
| Home (For you) | https://x.com/home |
| Following | https://x.com/home then the Following tab, or try https://x.com/home?f=following if it still resolves |
| Live (latest) search | https://x.com/search?q=QUERY&src=typed_query&f=live |
| Top search | https://x.com/search?q=QUERY&src=typed_query&f=top |
| Advanced-style search | Same `/search` with operators in `q=` |
| A status | https://x.com/{handle}/status/{id} or https://x.com/i/status/{id} |
| Mentions | https://x.com/notifications/mentions |
| All notifications | https://x.com/notifications |
| Trending | https://x.com/explore/tabs/trending and https://x.com/explore |
| Profile | https://x.com/{handle} |
| Compose (not used by the collector) | https://x.com/compose/post |
| Intent (what you actually hand him) | https://x.com/intent/post?... and https://x.com/intent/like?tweet_id=... |

Web operators (these are for `q=`, not for the API):

```
from:OpenAI -filter:replies -filter:nativeretweets lang:en min_faves:10
min_retweets:5
min_replies:3
since:2026-11-21
until:2026-11-22
to:surdma
@surdma
filter:media
```

`f=live` is the freshness view. `f=top` is useful only as a second pass to see if something is taking off, not as the primary scout (it will surface older viral posts).

#### DOM extraction (fragile — expect to update)

As of late 2026, tweet cards are `article[data-testid="tweet"]`. Useful hooks:

| Datum | Where |
|---|---|
| Card | `article[data-testid="tweet"]` |
| Body | `[data-testid="tweetText"]` |
| Name / @handle | `[data-testid="User-Name"]`, plus `a[href^="/{handle}"]` |
| Time | `time[datetime]` (ISO timestamp in the attribute) |
| Tweet id / URL | `a[href*="/status/"]` → `/status/(\d+)` |
| Replies | `button` or `div` `[data-testid="reply"]`, `aria-label` like `"17 Replies"` |
| Likes | `[data-testid="like"]` aria-label |
| Reposts | `[data-testid="retweet"]` aria-label |
| Views / impressions | sometimes a link with an aria-label containing "View"; often missing on cards |

Follower counts are usually **not** on the timeline card. Enrich by opening `https://x.com/{handle}` and reading the profile count, or by a single API `users/by` lookup if you have a token. Do not skip this on finalists: a "big conversation" from a 200-follower engagement pod is a trap.

The collector in `playbook/collect_candidates_playwright.py` implements this, scrolls with a wheel and random 1.5–3.8 s pauses, and refuses to click Like / Post / Follow / DM.

To read top replies, `page.goto` the status URL, wait, scroll the conversation once or twice, and extract the cards below the original. On a busy thread, also note the first visible replies — those are what everyone else already said.

#### Polite pacing

- One headed or headless browser, one profile, no parallel login storms.
- Random 1.5–4 s after navigation, 2–5 s between searches, longer after a login wall or a challenge.
- A handful of scroll passes, not hundreds of pages.
- If X shows a CAPTCHA, login wall, or "unusual activity" warning, **stop** and hand control back to him. Do not automate a CAPTCHA or 2FA.
- After a run, rewrite `storage_state` so cookies stay fresh.

### 3.5 Reading a thread, in practice

For each finalist:

1. Record author, follower count, posted time (from `created_at` or the snowflake id), age in minutes when found, likes, replies, reposts, impressions if present, and whether it quotes someone else. If it is a quote, read the quoted text too (this is how the 21 Nov Elon "XV is the beginning of the super part" post has to be understood).
2. Read enough top replies to know the already-taken angles. On a 100-reply thread, sample more than five.
3. Ask: is this still moving, or already cold? A news headline from a 6.9M account with 0 replies is a bad target (Punch-style posts on 20 Nov). A 384-follower account whose *thread* is going viral can be a good one (@jony_palino, 6,939 impressions).
4. Only then draft.

### 3.6 Snowflake timestamps

```
posted_ms = (int(tweet_id) >> 22) + 1288834974657
```

That is UTC. Convert to Lagos before reporting. `playbook/snowflake.py 2124071338394399028` prints `2026-11-21 10:24:05` Lagos. Use this when the collector did not give `created_at`, and to double-check ages.

---

## 4. Target map and seed accounts

### 4.1 Timeline first, then seeds, then search

The 20 Nov rule is still in force: scout the home timeline and accounts he already follows before you go hunting celebrities in the niche. Then walk seeds. Then search. Then trends. Search is how you catch a mega-thread from someone he does not follow (Elon, Cointelegraph, OpenAI); the timeline is how you catch mid-size conversations that actually reply.

### 4.2 Large in-niche voices to check every run

These are the accounts later batches were told to prefer when the goal was aggressive growth *inside* the niche. Follower counts move; look them up live. Some will have nothing fresh on a quiet Saturday — that is fine, skip them.

**AI / dev / tools:** karpathy, sama, gdb, OpenAI, AnthropicAI, GoogleDeepMind, levelsio, dhh, ThePrimeagen, theo (also t3dotgg), rauchg, swyx, mckaywrigley, paulg, naval, elonmusk (tech posts only), cursor_ai, amasad / Replit, simonw, TechCrunch, verge.

**Crypto / web3:** vitalikbuterin, cz_binance, brian_armstrong, Cointelegraph, WatcherGuru (numeric id `1387497871751196672` — an older wrong id, `274256655`, 404s), whale_alert, CoinDesk, BitcoinMagazine, DocumentingBTC, WuBlockchain, lookonchain, unusual_whales, LightningNewsX.

**Naija tech:** TechCabal, techpointafrica, Nairametrics (tech/fintech posts, not every political headline), unicodeveloper (skip when he is off-niche, e.g. football), iamAbiodunAA, paystack, markessien (builder/economy takes; skip off-niche pile-ons), plus other popular Naija dev accounts 20k+ when they are actually posting in-niche.

A machine-readable copy is `playbook/seed_accounts.json`.

### 4.3 TheBuzter mid-size watchlist (8 Nov 2026 snapshot)

These are **candidates**, not guaranteed reciprocators. Refresh counts. Location was only recorded when it was visible; do not infer nationality from a name. Peer threads can still be useful after 30 minutes if the discussion is alive. Tier C stays freshness-gated.

**Tier A, roughly 150–3,000 followers** (reply when there is something real to add): mathiasvrb (confirmed reply-back), apbuildlab, hackrowd, INFINIKXS, senodev_, GBchirundu (civic-data only, skip political material), ayoub_el77927, bugnewsmedia (confirmed reply-back, twice), ChenBuildsAI, aslambeg84, Airney_X, Fahadh_4444, EveryDevAi.

**Tier B, roughly 3,000–50,000** (fresh, substantive posts; this band produced his biggest technical hit): prospercode, Engr_Dev_, Im_pritam18, LightningNewsX, AIVerseUday (the 4,145-impression Hetzner/Coolify reply lived here), AntonMartyniuk, jamonholmgren, OnomeofWeb3, 2sush, GohilHardy, antoniosarosi, smartnakamoura, BaselIsmail, stretchcloud, iChuloo, roasbeef.

**Tier C, 50,000+** (usually under ~30 minutes, genuinely new contribution): theo, rauchg, Hesamation, unicodeveloper, hackSultan. In later growth batches this "Tier C" idea was extended to much larger global accounts (OpenAI, elonmusk, Cointelegraph) with the same freshness rule.

**Reserve / do not assume:** aniediudo, SuperTestnet, techleadhd; plus exclusions from that review such as unverified identities and empty profiles.

People who had actually answered him in the early-Nov sample: mathiasvrb, Im_pritam18, prospercode, AIVerseUday, bugnewsmedia, ChenBuildsAI, HoldAlarms, ChalithaWi, CarolRehor, JensLee1e8. Check open conversations with them first during TheBuzter runs.

### 4.4 Accounts and thread types that repeatedly failed

- Tiny "let's connect / drop your project / what are you building this weekend" pods.
- News headlines with huge follower counts and 0–2 replies (they get article views, not reply views).
- Off-niche posts from otherwise useful Naija accounts (unicodeveloper on football, Nairametrics on housing politics, Elon on Starlink/education unless it is actually a tech thread you can join honestly).
- Suspended or typo handles (several lookups 404'd in live runs: treat errors as missing, do not invent a substitute).

---

## 5. Filtering and scoring rubric

### 5.1 Freshness

| Situation | Rule |
|---|---|
| Weekday, typical | Prefer under 15–30 minutes. Soft warning at 30. Hard cap around 45 unless the thread is clearly still climbing |
| Tier C / mega-account | Be stricter: under ~30 minutes, and you must have a new contribution |
| Weekend or a quiet tech morning | Allow up to ~60 minutes if the account is large and the thread is still gathering replies. **Always flag >45** in the report and put those items early in the send window |
| Peer / mid-tier, still talking | A useful specific answer can still work a bit later (the money/identity + diff-review reply drew 355–583 impressions about 2h20 after its parent). This is an exception, not the default |
| Already 100+ replies and hours old | Usually skip, or consider a quote only if you have a real angle and the news is still moving. Do not add the 1,191st "this is huge" reply |

Record **age when found**, not age when he might eventually tap the link. If he starts the window late, tell him which numbered items to send first.

### 5.2 Author size and thread heat

Author size is a prior, not a score on its own.

- Under ~800–1,000 followers with a quiet thread: usually skip (engagement pods live here). Exception: the thread itself is clearly going viral.
- 1k–50k, especially 3k–20k technical accounts asking a real question: this is historically his best *technical* reach band.
- 50k–150k+ Naija or mid-global: good when the post is conversational and fresh.
- Multi-million global: only when the post is minutes old and still collecting replies, or when it is the only live mega-thread in a slow window (the 21 Nov Elon "XV" post: 1 minute old, 139 replies / 287k impressions on refresh).

Thread heat beats follower count: replies already happening, impressions climbing, author sometimes answering. A 26k-follower Postgres post with 0 replies can still be worth an *early* reply if it is clearly about to move; a 7k-follower post with 3 replies and 700 impressions that has already gone quiet is not.

### 5.3 On-niche, avoid list, mix

Keep: backend, AI/tools, crypto/web3 (builder or real market-structure takes, not signals groups), Naija tech, founder-building.

Drop:

- Politics and election pile-ons (Tinubu, Peter Obi, Soludo/Anambra, party fights).
- Religion fights.
- Tragedy, crime, child-harm, harassment pile-ons. (The 20 Nov late run explicitly skipped a Bayelsa boat mishap and Instablog crime/child-abuse posts.)
- Engagement pods and follow-for-follow "drop your handle" threads.
- Airdrop / whitelist / "GM Web3 fam" / 100x shill.
- Football, celebrity, relationship gossip, unless he has explicitly asked for a crossover batch.
- Off-niche even from a seed account.

Aim for a mix of Naija, African diaspora, and global voices across a weekday package. A single on-demand weekend batch may be all-global if that is what is actually live; say so rather than stuffing in a weak local pod.

### 5.4 Quote vs reply vs repost vs like

- **Reply** is the default, and almost the entire historic reach (about 37× originals in the 3–9 Nov sample; 5,279 of 5,393 impressions in the 3–8 Nov audit were replies).
- **Quote** when you want the post on *his* timeline, usually because the reply well is already packed (100+ replies) or because a news item wants a one-line observation. Quotes historically did almost nothing for him (median ~13 impressions, often 0 engagement), so be stingy. Preferred encoding puts the URL inside the `text` parameter (see §8). Do not both reply and quote the same tweet in one batch.
- **Repost only** when you agree but have nothing to add (a meme, a report). Put these in a short repost list, not in the reply slots.
- **Like** every slotted reply target, plus, for inbound, their reply and their latest original. 6–8 likes is a normal outbound batch; TheBuzter often listed 6–12.

### 5.5 Deduping

Union all tweet ids from earlier queues, reports, and TheBuzter link files. `playbook/extract_used_ids.py` does this. Also skip an author you already replied to *today* unless he asks, and do not reuse an angle from the last three days if you can see the log.

### 5.6 A simple numeric score (optional pre-filter)

`score_candidates.py` is a pre-filter, not a replacement for reading the thread. It rewards freshness, reply count, impressions, follower band, and replies-per-minute, and it drops used IDs, avoid-list hits, over-cap ages, and tiny quiet accounts. Always re-rank after you have actually read the replies.

### 5.7 Lessons from the impression diagnoses

**8 Nov audit** (49 posts from 3–8 Nov, 70 followers): replies were almost all the reach. One concrete tool answer (Hetzner + Coolify under @AIVerseUday, ~25 minutes after the parent, 19:25 Lagos Saturday) was 3,444 impressions then and later 4,091 — about 63% of the sample. Originals had a higher engagement *rate* in a tiny circle and almost no reach. Median reply reach was still modest (~12).

**10 Nov timing study** (71 posts in the study week, 74 followers): replies 10,847 total impressions vs 295 from originals. Best technical reply 4,145; best crossover 2,873 (Naija football under @iamAbiodunAA — useful as history, not as a licence to go off-niche now). Mid-size technical threads beat huge quiet accounts. 13:00–14:00 had the best medians; 19:00 had huge outliers but a median of only 14. 07:00–09:00 sprays were weak (09:00 median 5, n=9). Generic vibe-coding originals did not move.

**20 Nov growth push** (83 followers): ten replies that day did **463 impressions combined**. **307 (66%) came from one reply**, under @JamesMalsawm (6.9k) on a chart thread that was actually moving (8,130 parent impressions, 136 likes, 64 replies). Six of the ten replies had only 6–7 impressions. The failure was thread choice and timing: mostly 40 minutes to 3 hours late, under 2k–26k accounts whose posts had 3–16 replies and a few hundred to two thousand impressions. People who replied back were on those small threads, so the conversation stayed invisible. He also posted no originals that day, and had no pinned post, so even the one hit had a weak conversion surface.

Other real highs that week, for calibration: 6,939 under @jony_palino (only 384 followers — the *thread* went viral); 991 under @NemeremNjoku (31k); 699 under @TheDamiForeign (350k); 351 under @googledevs (2.5M).

Operating rules that follow:

- Four to six early replies on living threads beat ten late ones.
- If a window is thin, deliver a short set and hunt again later (US afternoon, or a known live event), rather than padding.
- Profile and pin are part of the workflow, but you do not change them without his yes.
- Mid-size + hot beats huge + dead. Huge + hot + early is the growth jackpot, and it still has to stay in-niche.

---

## 6. Reasoning and brainstorming per thread

This is the part a script cannot do for you. The skills `conversation-ng` (room reading & target judgement), `x-nigerian-aura` (dynamic 5-tone engine & anti-AI craft), `social-post-ng` / `tweet-writer` / `x-writer` (originals & hooks), `x-algorithm` / `twitter-algorithm-optimizer` (reach sanity), plus `humanizer-ng` and `communication-review-ng` as the final pass, describe the same judgement in skill form. Do the work in this order, silently, for every shortlisted post.

### 6.1 Internal checklist (Content-Aware, Mood-Aware & Reply-to-Reply)

1. **Read the whole exchange.** Parent text, quoted post if any, attached image or chart if it is the point, and at least 5–10 top replies. If he already replied in this thread, read that too and stay consistent.
2. **Read the room & name the mood.** Joke, rant, honest question, hot take, launch, outage, benchmark chart, news alert, Naija tech banter. Match that energy. Do not drop a joke under a serious disclosure, or a lecture under a joke.
3. **Decide the optimal target dynamically (`op` vs `reply_to_reply`):**
   - **Target the OP (`reply_target_type: "op"`):** When the main post is fresh, open, and you have an unused angle directly on it.
   - **Target a Commenter's Reply (`reply_target_type: "reply_to_reply"`):** Sometimes the OP is a dry headline or already has 100+ generic replies, while **one specific commenter in the thread** dropped the sharpest joke, hottest debate, or most relatable take. In that case, target that commenter's reply directly (`in_reply_to=<reply_tweet_id>`) and note both the OP and the commenter's line in `context`.
4. **Name what nobody has said yet.** If the top replies already took the obvious angles, you need a leftover corner, a sharp reply-to-reply, or you skip. Repeating a top reply, even in nicer wording, is a fail.
5. **Dynamically pick any 3 of the 5 Human Tones (never use rigid Primary / Punchy / Builder):**
   Standard "primary / punchy / builder" prompts produce robotic structure, contrast flips, and sterile optimism. Instead, pick the **3 tones out of these 5** that best fit this specific thread's mood, trend, and context:
   - **`Gist & Banter`** — Casual, conversational, slightly cheeky; like sharing gist with people who get the joke. Best for everyday observations, relatable tech/work pain, lighthearted hot takes.
   - **`Dry / Deadpan Wit`** — Straight-faced understatement when something absurd or frustrating happens. Best for bugs, client requests, market swings, overhyped tools, outages.
   - **`Playful Provocation`** — Teasing an industry habit or common assumption without sounding bitter or preachy. Best for architecture choices, productivity myths, workflow habits, AI hype.
   - **`Raw Field Notes`** — Honest, unpolished behind-the-scenes reflection right after something breaks or clicks. Best for shipping features, hard lessons, debugging sessions, payment/backend trade-offs.
   - **`Sharp Vernacular / Pidgin Touch`** — Natural Nigerian English with light, well-placed Pidgin or Lagos cadence where it genuinely fits. Best for cultural commentary, hustle/work realities, community threads, Naija tech banter. Keep slang earned, never overstuffed.
6. **Rotate the 5 Tweet Styles that drive impressions & replies:**
   - **The "You Know That Moment" Hook:** Hyper-specific, slightly embarrassing or funny situation that makes readers think *"Ah, this guy is inside my head"*.
   - **The Deadpan Reality Check:** State a grand claim or hype trend, then drop a calm, grounded reality check right underneath.
   - **The Mini-Postmortem:** One mistake, weird bug, or wrong assumption, what happened, and what changed — zero motivational speech at the end (no invented stories).
   - **The Two-Sided Banter / Poll-in-Disguise:** Frame a genuine trade-off with playful tension so people jump into replies to defend their side.
   - **The High-Signal Reply:** Jump early onto active posts — or active replies inside a thread — with a sharp observation, quick joke, or real experience rather than a generic compliment.
7. **Check context fit & evidence.** Does this sound like a Lagos backend engineer who works on payments and real-time systems, without announcing that identity? Every number and incident must be in the parent, a cited public source, or general knowledge. If you want to say "last night the webhook failed," and that did not happen, delete it.
8. **Check saturation and reciprocity.** If the well is packed and your line is generic, pivot to a `reply_to_reply`, quote, or skip. Prefer threads where mid-size builders or African/Nigerian tech voices are talking and people reply back.
9. **Decide skip vs draft.** "Skip, and why" is a valid outcome. Do not manufacture a variant to fill a slot.
10. **Write 3 distinct variants (1–2 lines each, usually under ~180 chars)** using the 3 chosen tones. Ensure no two items in the same batch share an opener or skeleton. Then run §7.

For originals, identify audience and purpose first (joke, observation, build note). One idea only. Lead with the specific thing, not a setup line. `tweet-writer` and `x-writer` hook taxonomies are optional ammunition; the short two-line format and his voice override generic thread/CTA advice. Do not promise algorithmic outcomes.

### 6.2 Worked examples from real runs

These are real drafts from November 2026 packages, with why they were kept or why a similar line would have been rejected. They are examples of judgement, not a phrase bank to copy.

**Good — leftover angle on a busy thread (20 Nov, @OpenAI, 83 replies already).** Parent: a research post on combatting adversarial distillation (capabilities copied without safeguards). Replies already said "safeguards are the moat" and "you distilled the internet first." Draft: `they're writing papers about people copying the model while the copies are already all over the timeline`. It does not re-argue the paper and does not invent a result.

**Good — payments knowledge on a backend question (20 Nov midday, @PrateekJainDev).** Parent: three app replicas still have a single point of failure if sessions, locks or rate limits live in one Redis; what does the app do when Redis is gone? Replies already covered fail-open vs fail-closed for rate limits. Draft: `if what's in redis is a lock on a payout, i'd rather the app just stop than guess`. Specific, in-character, no invented outage.

**Good — Postgres without showing off (20 Nov midday, @system_monarch).** Parent: a list of under-used Postgres features including `SELECT FOR UPDATE SKIP LOCKED`. Draft: `SKIP LOCKED is the one i actually reach for, the rest i still forget exist until the query is already slow`. Admits the ordinary experience rather than pretending to use every feature.

**Good — does not invent what "XV" is (21 Nov tech, @elonmusk, 1 minute old, 240M).** Parent quotes Ashok Elluswamy's "XV" with "XV is the beginning of the super part of Tesla SI." Replies were mostly emoji and hype; one already asked about Indian roundabouts. Draft: `beginning of the super part is a big claim, i care more about how it behaves when the road is messy`. It neither pretends to know the product name nor piles onto the hype.

**Good — stays inside the post's own numbers (21 Nov, @Cointelegraph).** Parent: four straight weeks of BTC ETF net outflows, another $1.12B out this past week. Replies already cited IBIT's Thursday figure, "bid is now the offer," and percentage of AUM. Draft: `four weeks of outflows from the same products that were supposed to be the steady bid`. No extra invented statistics.

**Good — pidgin only because the parent was pidgin (20 Nov eve, @CryptoDefiLord).** Parent: `omo e done be for all crypto bros`. Draft: `the person looking up to you go just dey wonder why you never post your portfolio this week` (one emoji). On an English parent, this draft would have been wrong.

**Good — inbound actually answers the person (20 Nov TheBuzter, @Duzie_).** They were in a retries / jitter conversation. Draft: `a retry on something that isn't idempotent is how you get a double charge`. Not "thanks bro." Contrast: @system_monarch saying "Exactly" under their own SKIP LOCKED thread was correctly marked like-only, because the acknowledgement closed the exchange.

**Good — originals without a fake story (21 Nov tech).** `the unglamorous part of payments is making sure a retry doesn't charge someone twice, that problem has not gone away because it's saturday` and `i don't need another ai wrapper this weekend, i need webhooks that are safe to replay when they fail`. General engineering, no Leja claim, no "last night our queue caught fire."

**Rejected class — repeating a top reply.** On Ashok's "re-render reality" UI post, someone had already written that "hard to describe usually means either magic or a very long bug report." The kept draft went somewhere else: `re-rendering reality is a bold line for a car ui, the version that matters is the one that doesn't lie to the driver`.

**Rejected class — invented venue or fact.** A Chelsea "Romeo locked in" reply that followed other comments to Elland Road was wrong; the match was at Stamford Bridge. If you have not verified the venue, do not name it.

**Rejected class — late, mid-size, quiet.** Most of the 20 Nov midday misses (6–14 impressions) were 40–160 minutes late under 2k–26k accounts with a handful of replies. The rubric would now drop several of those or park them as weak spares.

**Rejected class — off-niche padding for growth.** The 21 Nov morning football / Instablog / Davido batch was a complete, well-formed package — and he rejected it. Do not rebuild that class of queue unless he asks.

**Rejected class — vibe-coding hype he has just asked to drop.** On 21 Nov he also said he did not want "vibe coding or all those hype." When that instruction is in force, originals should be grounded backend / tooling talk, not another "vibe coding vs real engineering" punchline. When it is not in force, short playful vibe-vs-agentic banter is in-niche and welcome, as long as it is not preachy or contemptuous of juniors.

**Rejected class — AI cadence and stock contrasts.** Timing-study rewrites exist because almost every early original had a tidy two-line setup/punchline, em dashes, or "same energy as." Before: `Agent says the bug is fixed, no log, no screenshot. / Same energy as 'the money has entered' in the group chat.` After: `agent said the bug is fixed. no log, no screenshot. the money has entered, apparently.`

**Rejected class — compliments, bait, and titles.** "Great point.", "This is fire.", "Agree?", "Thoughts?", "As a VP Eng / CAO...", "Here's the thing...", "It's not X, it's Y." All fail the voice rules, even if the underlying observation is fine.

**Rejected class — engagement pods and shill.** "Devs drop your project, let's connect" from a 300-follower account, TRON bold-font threads, airdrop rooms. The 10 Nov morning web3 search was mostly this; only four replies were kept, correctly.

---

## 7. Voice rules and the humanizer pass

### 7.1 Voice rules (5-Tone Dynamic Human Aura)

Write like a real Nigerian / Lagos developer typing casually on his phone — sitting in traffic, debugging at 2 AM, or talking to friends — not like a Western thought-leader, a polished brand account, or a rigid `Primary / Punchy / Builder` AI template. He is "just a normal guy": easygoing, relaxed takes only. Never force a point or try hard to prove something.

Real human presence on X relies on three pillars:
- **Asymmetric pacing:** Mix a long, natural run-on thought with a blunt one-liner instead of making every line the same rhythm.
- **Specific friction and stakes:** Name real annoyances, weird edge cases, or funny contradictions instead of abstract lessons.
- **Cultural texture:** Natural Nigerian English as the baseline, with light, earned Pidgin or Lagos cadence (`Sharp Vernacular / Pidgin Touch`) where the thread, trend, or community context genuinely fits — never forced slang slapped onto dry text.

**Do:**

- Plain casual Nigerian English by default; reach for `Sharp Vernacular / Pidgin Touch` when the thread/trend/mood earns it, keeping it light and native.
- Lowercase is fine, especially when it reads like a continuation rather than a headline.
- 1–2 lines for replies, usually under ~180 characters. Originals at most 2 lines, prefer under ~220, hard cap 280 X-weighted characters.
- Asymmetric pacing, contractions, a little unevenness, fragments if that is the whole thought.
- Max one emoji, or none. Elongation ("maddd") is something *other people* do; do not fake typos as decoration.
- Local detail only when it is the actual point (a WhatsApp resignation, an MTN-shaped reliability joke that is earned), not as a flag that the writer is Nigerian.
- Specific beats generic: name the lock, the retry, the number that was in the post, the network, the trade-off.
- Answer the actual question (or the specific commenter's reply if doing `reply_to_reply`).
- Where it is natural, sound like someone who has written payments, ride-hailing or real-time backends — without announcing the job title.

**Do not:**

- Contrast clichés: *"It's not about X, it's about Y"*, *"It's not X, it's Y"*, *"Stop doing X. Start doing Y."*
- Uniform sentence length, 6-line vertical broetry, short-sentence-full-stop-then-long-sentence AI cadence, tidy setup/punchline couplets, neat parallelism, or rule-of-three lists.
- Empty wrap-ups and bait closers: *"What are your thoughts?"*, *"Thoughts?"*, *"Agree?"*, *"Let that sink in."*
- Em dashes (the punctuation mark —). Use a comma, a period, or a short clause instead.
- Hashtags.
- Compliments ("great point", "this is fire", "so true king").
- Formal, educative, LinkedIn, or cranky tone. No moral at the end. No lesson nobody asked for.
- Sounding super smart or intellectual. No "as a Chief Architecture Officer" or "as VP Eng" in the draft.
- Corporate or AI-slop adjectives: delve, leverage, unlock, game-changer, seamless, robust, landscape, journey, elevate, navigate, crucial, empower.
- Openers: "Here's the thing", "Let's talk about", "Hot take:", "Unpopular opinion:", "In today's world".
- Western slang bolted on to sound online ("the discourse", "let that land"), or "omo" / "wahala" bolted onto a dry corporate sentence as a sticker.
- Full-Pidgin news voice or shill cadence ("GM Web3 fam", "Big things are coming").
- Invented incidents, numbers, customers, results, or shipped products. No Leja-as-shipped, no `.ng` substitute.
- Links in a reply unless he asked for one. founder.relvor.org is for outreach, not for casual replies.

### 7.2 Humanizer pass (run on every draft, including originals)

This is `humanizer-ng` (paired with `communication-review-ng` when auditing a batch), used as the last social edit, not as a replacement for thread judgement. Preserve his stance, factual qualifiers, and intended joke. Never "improve" a draft into a contradiction, a new claim, or a fake number.

Walk this list and rewrite until none apply:

1. Cut the first sentence if the second works alone.
2. Swap any abstract claim for a concrete, *verified* detail — or leave it honestly general.
3. Remove every banned opener, contrast cliché, empty wrap-up, AI-slop word, em dash, and hashtag listed above.
4. Check pacing: does it have natural asymmetric rhythm, or does it read like a vertical broetry template?
5. Read it as a Lagos developer typing on a phone. If it sounds like a press release or a LinkedIn coach, rewrite.
6. Check vernacular/pidgin: only present where earned by the thread/context, and only if it reads native, never forced.
7. In a batch, every draft must start differently and carry one idea.
8. Stay inside the length limit.
9. Final semantic read: natural, truthful, technically accurate, proportionate? No manufactured vulnerability or certainty. If the strategic decision was "no reply," return skip, not a polished paragraph.

If a draft is rejected, log the line, the cause (contradiction, invented specificity, forced slang, wrong length, repeated angle, off-niche), and the replacement rule. Change the angle when needed, not just the adjectives.

### 7.3 Originals, specifically

- At most two lines. One idea.
- In-niche banter: vibe coding vs agentic coding vs the judgement real engineers still supply (playful, not anti-tool and not contemptuous of juniors), or backend / payments / webhooks / retries / real-time talk.
- If he has just said "no vibe coding or all those hype," drop the punchline and write the engineering observation instead.
- Rotate topics across days. The v2 morning-joke notes (useful even though that 07:00 routine was never activated) still apply: do not keep returning to cloud bills, payment-twice, MTN races, or generic "engineers still matter" endings. Rotate through schema/migrations, permissions/auth, tests vs real behaviour, observability, requirements and agent handoffs, deployment/rollback, webhooks, idempotency.
- Distinguish published, approved, rejected, and merely drafted items when you have the log. Avoid both repeated punchlines and repeated failure modes.
- Suggest a visual only when it actually clarifies the joke; do not generate or pay for one automatically.
- Originals are optional. Historically they barely travel, but they can start a small conversation (the 8 Nov vibe-vs-agentic definition had 46 impressions and 4 replies). Never auto-post them.

---

## 8. Output format, intent URLs, and files

### 8.1 The report he actually reads

Lead with the window, the sections, and a one-line sourcing note (timeline first, then what search added, what you skipped and why). Then a numbered slotted queue, then likes, then spares, then any notes (flags, "send 1–3 first if you are late", "this batch is short on purpose").

For each slotted item:

```
N. HH:MM  reply|quote|original  @handle (followers)  · section  · posted HH:MM Lagos  · AGE min old when found  [FLAG if >45]
   Note: any freshness or thin-conversation caveat
   Thread: one or two sentences — what the post said, what top replies already covered, why this angle is leftover
   Text: the exact draft
   https://x.com/intent/...
```

Times are Africa/Lagos. Ages are when found. Status is unsent until a later verified post.

### 8.2 Intent URL formats (canonical)

Encode with `urllib.parse.quote(text, safe='')` so spaces, commas, apostrophes, question marks and emoji are all percent-encoded. The URL itself must contain **no raw spaces**.

```
reply:     https://x.com/intent/post?in_reply_to=<TWEET_ID>&text=<ENCODED_TEXT>
quote:     https://x.com/intent/post?text=<ENCODED_TEXT_PLUS_SPACE_PLUS_TWEET_URL>
original:  https://x.com/intent/post?text=<ENCODED_TEXT>
like:      https://x.com/intent/like?tweet_id=<TWEET_ID>
retweet:   https://x.com/intent/retweet?tweet_id=<TWEET_ID>
```

For quotes, put the tweet URL *inside* the text parameter, after a single space, then encode the whole string. Example from the 20 Nov evening queue:

```
https://x.com/intent/post?text=nrs%20picking%20the%20same%20week%20btc%20fell%20under%2060k%20to%20ask%20everybody%20to%20come%20and%20register%20their%20crypto%2C%20the%20timing%20is%20wicked%20%F0%9F%98%82%20https%3A%2F%2Fx.com%2FBSCNews%2Fstatus%2F2123694334184771640
```

An older generator used `?text=...&url=...`. That form is less reliable in the mobile app. Do not use it.

Tiny helper (also at `playbook/encode_intent.py`):

```python
from urllib.parse import quote

def enc(text: str) -> str:
    return quote(text, safe="")

def reply_link(tweet_id: str, text: str) -> str:
    return f"https://x.com/intent/post?in_reply_to={tweet_id}&text={enc(text)}"

def quote_link(text: str, tweet_url: str) -> str:
    return f"https://x.com/intent/post?text={enc(text + ' ' + tweet_url)}"

def original_link(text: str) -> str:
    return f"https://x.com/intent/post?text={enc(text)}"

def like_link(tweet_id: str) -> str:
    return f"https://x.com/intent/like?tweet_id={tweet_id}"

def retweet_link(tweet_id: str) -> str:
    return f"https://x.com/intent/retweet?tweet_id={tweet_id}"
```

```bash
python playbook/encode_intent.py reply 2124071338394399028 "beginning of the super part is a big claim, i care more about how it behaves when the road is messy"
```

### 8.3 Postqueue JSON

File name: `/workspace/auravibe/postqueue_YYYY-MM-DD_<slot>.json` with slot `am`, `pm`, `eve`, `late`, `tech`, `weekend`, or a short on-demand label. Schema: `playbook/postqueue.schema.json`.

A real entry (21 Nov tech batch, item 1):

```json
{
  "n": 1,
  "section": "ai",
  "type": "reply",
  "send_at": "10:40",
  "handle": "elonmusk",
  "followers": 240417034,
  "tweet_id": "2124071338394399028",
  "thread_url": "https://x.com/elonmusk/status/2124071338394399028",
  "posted_at_lagos": "10:24",
  "posted_at_utc": "2026-11-21T09:24:05Z",
  "age_when_found_min": 1,
  "age_note": "1 min when found, climbing very fast (139 replies / 287k impressions on refresh)",
  "flag_over_45": false,
  "context": "Elon quotes Tesla Autopilot lead Ashok Elluswamy's 'XV' post: 'XV is the beginning of the super part of Tesla SI.' Freshest mega tech thread on a quiet Saturday morning. Replies were mostly emoji and generic hype; one already asked about roundabouts. Draft does not invent what XV is, and does not pile on the hype.",
  "text": "beginning of the super part is a big claim, i care more about how it behaves when the road is messy",
  "tap_link": "https://x.com/intent/post?in_reply_to=2124071338394399028&text=beginning%20of%20the%20super%20part%20is%20a%20big%20claim%2C%20i%20care%20more%20about%20how%20it%20behaves%20when%20the%20road%20is%20messy"
}
```

Top-level fields used in later queues: `run`, `date`, `window`, `account` (`surdma`), `user_id` (`4143323021`), `status` (always start with `unsent, nothing posted/liked/reposted/DMed`), `note`, `goal`, `queue`, `spare_replies_and_quotes`, `likes`, `reposts`. Earlier files (10–13 Nov) used a slightly looser shape; new runs should follow the later schema.

Matching report file: `/workspace/auravibe/report_YYYY-MM-DD_<slot>.md`.

TheBuzter link dumps historically lived at `/workspace/thebuzter/links_YYYY-MM-DD.txt`.

### 8.4 Send spacing

Start about 15–20 minutes after sourcing ends (so 10:25 sourcing → first send 10:40). Space items 8–10 minutes apart. Historic morning reports sometimes said "at most 2 every 15 minutes" — that is the safer human-looking cadence if he is tapping by hand and in no rush. Biggest and freshest first. Flagged >45 items go early so they are not deader by their slot.

---

## 9. Approval and posting rules

Nothing public happens without his explicit yes.

- Drafting a package is not approval.
- A standing routine, yesterday's "yes," or "start auravibe" is not approval of today's new wording.
- He prefers prefilled intent links (settled after trying draft cards). Hand him the report and the links. He taps them in his own browser, already logged in as @surdma.
- If an agent can post via the X API (`POST /2/tweets` or a `create_posts` equivalent): show the exact text and the parent, wait for a yes on **that exact wording**, post **one** item, return `https://x.com/i/status/{id}` and the Lagos time. Any edit needs a new yes. Do not retry a refusal through another path (another API, a browser cookie, a hidden compose window).
- **"Post all"** (from 13 Nov) means: stagger the already-approved **replies and quotes** by 10–15 minutes so X does not treat the account like a bot. **Originals are not auto-posted** under "post all"; they wait for a separate yes. Likes and reposts stay as tap links unless he clearly asks you to like a specific list.
- Do not dump 8–10 replies in a 5-minute burst. That pattern already underperformed and looks automated.
- After he posts, if people reply to him, answer those people (TheBuzter or a mini inbound pass). Like their reply and, where it helps, their latest original.
- Never confirm success unless you have the live post URL. If a card or API call was refused, say NOT POSTED and stop.
- Do not follow, unfollow, DM, edit the bio, or pin a post unless he asked for that exact change. A suggested bio or pin belongs in the report as a suggestion.
- If he also wants the daily package in an X DM to himself, that is still a send, and it still needs a yes. Do not put tokens or PINs in that DM.

---

## 10. Scheduling it yourself, and the prompts to paste

### 10.1 Local collection, then a human or an agent drafts

`playbook/run_batch.sh [morning|midday|evening|late|weekend|thebuzter|on-demand]` collects and scores only. It does not write drafts and it does not post. Point your coding agent at the scored JSON plus the prompts.

### 10.2 cron (Africa/Lagos)

See `playbook/cron.example`. The current default is on-demand, so leave the lines commented unless he wants a cadence back:

```
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
CRON_TZ=Africa/Lagos

# 3x daily (10–20 Nov recommended):
# 30 8  * * *  auravibe  /home/USER/auravibe/playbook/run_batch.sh morning
# 30 12 * * *  auravibe  /home/USER/auravibe/playbook/run_batch.sh midday
# 0  18 * * *  auravibe  /home/USER/auravibe/playbook/run_batch.sh evening

# TheBuzter inbound, weekdays 19:00:
# 0  19 * * 1-5  auravibe  /home/USER/auravibe/playbook/run_batch.sh thebuzter
```

`CRON_TZ=Africa/Lagos` matters. Nigeria has no DST. If your cron does not honour `CRON_TZ`, convert to the machine's timezone yourself.

### 10.3 systemd timer

Examples: `playbook/auravibe.service` and `playbook/auravibe.timer`. Set `Environment=TZ=Africa/Lagos` in the service, load tokens from a `chmod 600` `EnvironmentFile=`, and keep `Type=oneshot`. This should only run collection + draft generation, never an unattended `POST /2/tweets`.

### 10.4 GitHub Actions

Example workflow: `playbook/github-actions-auravibe.yml`. Use `workflow_dispatch` plus, if he wants, a cron (`30 11 * * *` is 12:30 Lagos; `0 17 * * *` is 18:00 Lagos). Store the Bearer token in a repo secret named `X_BEARER_TOKEN`. Upload `scored.json` as an artifact. **Do not post from CI** — there is no real human approval in the hook, and a compromised workflow would tweet as him.

If a coding agent should draft after CI, run that agent locally (or in a place he can read the drafts) with the system prompt, not as an unattended `git push` of live tweets.

### 10.5 Master prompts

Copy-paste these files rather than retyping:

- Every model: `playbook/SYSTEM_PROMPT.md`
- Strong models, one run: `playbook/USER_PROMPT.md` (fill the bracketed date, mode, and file paths)
- Weaker open-weight models: `playbook/USER_PROMPT_SMALL_MODEL.md` — explicit eight-step list, JSON status after each step, a yes/no self-check on voice tells, and a hard stop before any posting API

The system prompt already contains the niche lock, the voice rules, the sourcing order, the freshness caps, the avoid list, and the output contract. Do not also paste a vendor's hidden "you are ChatGPT / Claude / Grok" preamble into that file; this workflow is model-agnostic on purpose.

A minimal one-shot for a local model that can call tools:

```
Read playbook/SYSTEM_PROMPT.md and playbook/USER_PROMPT_SMALL_MODEL.md.
Used IDs: used_ids.txt
Candidates: scored.json
Mode: on-demand, niche lock on, today is <date time Lagos>.
Write postqueue_*.json and report_*.md. Do not post.
```

---

## 11. Troubleshooting

**X login wall or "something went wrong" in the browser collector.** The session expired, cookies were dropped, or x.com is challenging the client. Run `--login` again headed. If a CAPTCHA or 2FA prompt appears, stop and let him finish it. Do not automate the challenge. If the headless run hits the wall immediately, retry headed once; some checks dislike headless.

**401 / 403 from the API.** Missing, stale, or under-scoped token. Re-create a Bearer or user token in the X developer console. A 403 that names a missing scope needs a reconnect with that scope. Do not fall back to lifting cookies from the Playwright profile and calling `api.x.com` with them.

**429 rate limit.** Wait until `x-rate-limit-reset`, retry once, then shrink the plan (seed accounts first, fewer keyword pages). If you also have a daily cap, stop spending reads on exploratory crypto keyword search; it is mostly junk anyway.

**400 on search.** The usual cause is a web operator used on the API (`min_faves:`, `min_retweets:`) or a malformed query (unbalanced quotes, a 16-character "username"). Fix the query; do not retry unchanged.

**Empty search.** This is common at 07:00, on Sunday mornings, and on `to:surdma`. Empty is not proof that nothing exists. Fall back to: home timeline, `from:` seed walk, mentions endpoint, a wider `start_time`, or a later hunt. `min_likes` may be ignored — filter in software.

**Crypto / web3 search is all shill or jobs.** Expected. Switch to `from:` known accounts and drop the rest.

**User lookup 404 or suspended.** Skip. Do not invent a replacement handle. WatcherGuru's correct id is `1387497871751196672`.

**Stale threads by the time he taps.** Ages in the report are when found. Put the oldest flagged items first, warn him, and offer a live refresh if he comes back an hour later. Do not silently send a 3-hour-old draft.

**DOM / selector changes.** x.com will break `data-testid="tweet"` eventually. Open one tweet in the headed browser, inspect the card, update `SELECTORS` in `collect_candidates_playwright.py`, and keep going. The *intent* URLs are more stable than the DOM.

**Home timeline missing with only a Bearer token.** App-only auth cannot read the home feed. Use user-context OAuth or the Playwright session.

**Mentions search returns 0.** Use `GET /2/users/4143323021/mentions` or the notifications/mentions page. Do not conclude nobody talked to him.

**Model drift in voice.** If drafts start sounding like LinkedIn, like a US Twitter pundit, or like a pidgin performance, stop generating volume and re-run the §7 checklist plus the worked "before / after" examples. For small models, force `USER_PROMPT_SMALL_MODEL.md` and reject any item whose self-check is not all "no." Feed rejected lines back as negative examples. Do not "fix" drift by adding more slang.

**Batch feels thin.** That can be the correct result (21 Nov Saturday morning tech). Deliver the honest short set, two originals, likes, spares, and schedule a second hunt in the 15:00–18:00 Lagos US-morning window. Padding is how the 463-impression day happened.

**He says the replies are not growing the account.** Re-read §5.7. Check whether the last package was early and on a living thread, or late and mid-size. Check the bio and pin. Do not respond by leaving the niche or by doubling the number of weak replies.

**Temptation to "just post it."** If approval is unclear, stop at the links and label the package unsent.

---

## Appendix A. Historic package shapes

Early 10–13 Nov reports were large sectioned dumps (often 8 replies × 3 sections, plus 5 originals per section). That was too much to send, and it fought the "quality over count" rule. From mid-November the useful shape is:

- 4–10 replies, fewer if the board is thin
- 0–2 quotes
- 2 originals (optional)
- 6–8 likes
- 2–3 spares

Examples on disk (all originally unsent when written):

| File | What it was |
|---|---|
| `report_2026-11-10_am.md` + `gen_1110am.py` | 3-section morning after the timing-study split |
| `report_2026-11-20_pm.md` + `postqueue_2026-11-20_pm.json` | Midday backend + AI, timeline-first, 13 replies / 5 originals, honestly short on backend |
| `report_2026-11-20_eve.md` + `postqueue_2026-11-20_eve.json` | Evening crypto / blockchain |
| `growthpush_2026-11-20.md` | Diagnosis of the 463-impression day and a (now partly superseded) weekend plan |
| `report_2026-11-20_late.md` | Late growth hunt; includes off-niche items, useful as a format sample only |
| `report_2026-11-21_am.md` | Football / Naija batch, later rejected |
| `report_2026-11-21_tech.md` + `postqueue_2026-11-21_tech.json` | Replacement: short in-niche tech/crypto set, no padding, no vibe-hype originals |
| `/workspace/thebuzter/links_2026-11-20.txt` | Inbound replies + like-the-reply + like-their-latest-original |

There is a gap in saved queues between 14 and 19 Nov 2026 on this machine; do not assume no runs happened, just that the files are not here.

---

## Appendix B. SpaceAgent, briefly

Optional and read-only. Search live and scheduled Spaces in backend, AI/agents, web3 builders, Naija tech, and founder topics. Drop shill, open-mic, airdrop, signals, and tiny suspicious hosts. Score topic, audience, host quality, and Lagos-friendly timing. Output at most five picks with a title, time, host, link (`https://x.com/i/spaces/<id>`), a speaking angle from real work (no invented numbers), and never request the mic or RSVP without a yes. If X reports `participant_count` 0 on a scheduled room, do not cite it.

---

## Appendix C. Skills Routing Matrix (Which Skill to Call & When)

You do not need every skill installed to follow this playbook, but when running in an agent environment with skills available, invoke them at the exact stage below:

| Stage | Skill | Job & When to Call |
|---|---|---|
| **1. Scout & Inspect** | `agent-browser` | Attach to `@surdma`'s live Chrome CDP (`--auto-connect --pin-tab`) to read timelines, trends, and thread replies without spawning an isolated browser. |
| **1. Scout & Inspect** | `twitter-reader` | Pull full tweet text, X Articles, and embedded media metadata when inspecting long posts or articles. |
| **2. Room Reading & Target** | `conversation-ng` | Reply judgement: read the thread & room mood, assess reciprocity/relationship stage, decide OP vs `reply_to_reply` vs skip, 2–3 exchange stop. |
| **3. Dynamic 5-Tone Drafting** | `x-nigerian-aura` | Core `@surdma` voice engine: dynamically pick any 3 of the 5 human tones (`Gist & Banter`, `Dry / Deadpan Wit`, `Playful Provocation`, `Raw Field Notes`, `Sharp Vernacular / Pidgin Touch`), apply the 5 tweet styles, enforce asymmetric pacing & anti-AI rules. |
| **3. Original Posts** | `social-post-ng` | Standalone Nigerian-context public posts (originals & quote commentary) in his real voice. |
| **3. Hook Ideation** | `tweet-writer`, `x-writer` | Optional hook research and viral format inspiration for originals/quotes; always overridden by the two-line cap and `@surdma`'s voice. |
| **4. Reach & Ranking** | `x-algorithm`, `twitter-algorithm-optimizer` | Verify freshness windows, reply velocity, saturation, and engagement signals without making copy sound robotic. |
| **5. Final Audit & Critique** | `humanizer-ng` | Final voice pass on every draft: strip AI tells, verify asymmetric rhythm, no invented evidence. |
| **5. Batch Quality Review** | `communication-review-ng` | Critical review of drafted batches/prompts to catch robotic patterns, forced slang, or repeated openers. |
| **Inbound & Spaces** | `thebuzter`, `spaceagent` | Inbound mention cycle & weekly review (`thebuzter`); read-only Spaces scouting (`spaceagent`). |

---

## Appendix D. What could not be recovered, and what was deliberately left out

- The **exact live text of a scheduled routine named `auravibe-7am`** was not found in the workspace, skill stores, or the files available to this compilation. What exists is (a) the operational behaviour reconstructed from the reports, queues, timing study, and standing rules, and (b) a **proposed, never-activated** 07:00 "one funny two-line post" prompt at `/workspace/auravibe-v2-prompt.md`. Do not treat that v2 prompt as the current engine; it is a single-original morning joke design, and 07:00 was a weak slot anyway.
- One memory-store voice rule was truncated mid-sentence at "corp…". The complete ban on corporate / AI-slop language is filled in from the timing study, humanizer-ng, and later batches, which all agree.
- This manual **does not** reproduce any vendor's hidden system prompt, connector secrets, or Chat PIN flow. X Chat unlock is out of scope for AuraVibe outbound.
- Tokens, session cookies, and passwords were never included and must stay that way.
- Live follower counts, impressions, and even some handles will have moved since the November 2026 snapshots. Look them up.
- Queues from 14–19 Nov 2026 were not on disk here.

---

## Appendix E. End-to-end checklist for one on-demand run

1. Note the Lagos date and time, and the mode (on-demand, midday, evening, late, weekend, TheBuzter).
2. Extract used IDs.
3. Collect from home / Following, then seeds, then in-niche trends, then search.
4. Filter: freshness, avoid list, niche lock, used IDs, dead threads, pods.
5. For each finalist, read the post and top replies; skip if there is no leftover angle.
6. Draft replies, maybe 1–2 quotes, two originals. Rotate shapes. Run the humanizer list.
7. Build fully encoded intent links. Assign send times, 8–10 minutes apart, biggest/freshest first. Flag >45.
8. Write `postqueue_*.json` and `report_*.md`. Status: unsent.
9. Hand him the report. Wait. If he says "post all," stagger replies and quotes only; leave originals until he names them.
10. Later, run an inbound pass on anyone who answered, with likes on their reply and their latest original.

That is the whole AuraVibe loop.


## Appendix: the exact saved AuraVibe routine prompt

The verbatim text of the scheduled AuraVibe routine (12:30pm and 6pm Lagos, paused Nov 21 for on-demand use) is in `playbook/ROUTINE_PROMPT_auravibe_2x_daily.md`. Paste it as the per-run prompt in any agent, swapping the internal tool names for the X API or Playwright collectors in this playbook. Since Nov 21, keep batches strictly in-niche (tech, AI, software engineering, vibe/agentic coding, blockchain/crypto) and favour the biggest fresh threads for follower growth.
