# Playwright Queue-Pull Automation Recording (Zero-LLM / Zero-Chat)

Recorded live from `@surdma`'s attached Chrome CDP session on **23 Nov 2026 (22:11–22:26 WAT)**.
- **Full machine-readable action trace (61 steps):** [`data/logs/playwright_scout_trace_2026-11-23.json`](../data/logs/playwright_scout_trace_2026-11-23.json)
- **Ready-to-run Playwright script (zero LLM / zero chat):** [`scripts/playwright_pull_queue.py`](../scripts/playwright_pull_queue.py)

---

## Critical DOM Discovery (Why Old Collectors Returned 0)

As of **23 Nov 2026**, X removed `data-testid="tweet"`, `data-testid="tweetText"`, `data-testid="User-Name"`, `data-testid="reply"`, `data-testid="like"`, and `<time datetime="...">` from timeline cards.

| Field | Old Selector (Broken) | Verified New Semantic Selector (Working) |
|---|---|---|
| Tweet card | `article[data-testid="tweet"]` | `article` |
| Tweet body | `[data-testid="tweetText"]` | `div[lang]` inside `article` |
| Status URL & ID | `time` -> `closest('a')` | `a[href*="/status/"]` matching `/^https:\/\/x\.com\/([^/]+)\/status\/(\d+)$/` |
| Exact timestamp | `time[datetime]` | **Snowflake math** on `tweet_id`: `Number((BigInt(id) >> 22n) + 1288834974657n)` |
| Likes count | `[data-testid="like"]` | `button[aria-label*="Like"]` -> parse `aria-label` (`"213 Likes. Like"`) |
| Reposts count | `[data-testid="retweet"]` | `button[aria-label*="Repost"]` -> parse `aria-label` (`"43 reposts. Repost"`) |
| Replies count | `[data-testid="reply"]` | `button[aria-label*="Repl"], a[aria-label*="Repl"]` (fallback: first button in `[role="group"]` before Repost) |
| Views / Impressions | `a[href$="/analytics"]` | `a[href$="/analytics"]` -> `innerText` (`"16.1K"`) |
| Repost filter | `[data-testid="socialContext"]` | First non-empty line of `article.innerText` ends with `reposted` |
| Promoted/Ad filter | — | First 4 lines of `article.innerText` contain `Ad` or `Promoted` |
| Home timeline tabs | `[role="tab"]` | `page.get_by_role("tab", name=re.compile("Following|Tech Founders|For you", re.I)).first.click()` |

---

## Exact Recorded Action Sequence (61 Steps)

1. **Navigate to Home & Wait for Hydration**
   - `page.goto("https://x.com/home", wait_until="domcontentloaded")`
   - `page.wait_for_selector("article", timeout=15000)` *(never use a blind 2.5s sleep — React hydration takes 4–6s)*
2. **Scout `Following` Tab (2 scroll rounds)**
   - Click `[role="tab"]` matching `/Following/i` -> wait 2.2s -> `wait_for_selector("article")`
   - Extract all `article` cards -> `page.mouse.wheel(0, 1600)` -> wait 1.6s -> repeat x2
3. **Scout `Tech Founders` List Tab (2 scroll rounds)**
   - Click `[role="tab"]` matching `/Tech Founders/i` -> wait 2.2s -> `wait_for_selector("article")`
   - Extract + scroll `1600px` x2
4. **Scout `For you` Tab (1 scroll round)**
   - Click `[role="tab"]` matching `/For you/i` -> wait 2.2s -> `wait_for_selector("article")`
   - Extract + scroll `1600px` x1
5. **Scout 4 Live Search Rooms (`f=live`, 1 scroll round each)**
   - `naija_tech`: `(Nigeria OR Lagos OR Naija) (tech OR developer OR backend OR fintech OR AI OR startup) -filter:replies -filter:retweets`
   - `ai_dev_seeds`: `(from:karpathy OR from:sama OR from:OpenAI OR from:AnthropicAI OR from:levelsio OR from:dhh OR from:ThePrimeagen OR from:theo OR from:rauchg OR from:swyx OR from:cursor_ai OR from:simonw OR from:googledevs OR from:github) -filter:replies -filter:retweets`
   - `backend_ai`: `(backend OR "system design" OR postgres OR webhook OR "coding agent" OR "vibe coding" OR "claude code") min_faves:10 lang:en -filter:replies -filter:retweets`
   - `crypto_web3`: `(from:Cointelegraph OR from:WatcherGuru OR from:CoinDesk OR from:vitalikbuterin OR from:brian_armstrong OR from:WuBlockchain) -filter:replies -filter:retweets`
6. **Deterministic Filter & Score (Zero LLM)**
   - Exclude `legacy/used_ids.txt`, avoid-list regexes (politics/religion/tragedy/pods/shill/football/celeb), age >60m, and dead threads (`age > 25m and replies == 0 and likes < 5`).
   - Rank by `freshness (0–40) + openness/convo (0–25) + reach (0–25)`.
7. **Read Full Parent + Top 7 Replies on Top Shortlisted Threads**
   - For each top candidate URL: `page.goto(url)` -> `wait_for_selector("article")` -> extract first 8 `article` cards (`handle`, `div[lang]` text, `like_aria`, `repost_aria`, `views`).
8. **Return Cleanly to `https://x.com/home`**

---

## Running It Without Chat or LLM Calls

```powershell
# Option A: Attach directly to your running Chrome CDP (no separate login needed)
.\backend\.venv\Scripts\python.exe scripts\playwright_pull_queue.py --cdp http://127.0.0.1:9222 --out data/inbox/candidates_pw.json

# Option B: Standalone headless Playwright (for VPS / scheduled cron)
.\backend\.venv\Scripts\python.exe scripts\playwright_pull_queue.py --login
.\backend\.venv\Scripts\python.exe scripts\playwright_pull_queue.py --storage-state x_storage_state.json --out data/inbox/candidates_pw.json
```
