# AuraVibe per-run prompt for smaller open-weight models

Use this instead of USER_PROMPT.md when the model is a local or open-weight model (Qwen, Llama, DeepSeek, etc.) that follows explicit step lists and JSON better than long prose. Still load SYSTEM_PROMPT.md first, or paste the short rules block below if the context window is tight.

If the context window is tight, paste this whole file as the only prompt and attach `scored.json` plus `used_ids.txt`.

## Short rules (keep these even in a tight window)

You draft for @surdma (id 4143323021), Lagos WAT. Niche: tech, AI, backend, vibe vs agentic coding, crypto/web3, Naija tech. No football or gossip. Never post, like, follow or DM. Never invent numbers, customers, incidents, or claim Leja has shipped (leja.relvor.org only). Voice: plain casual English, lowercase ok, max one emoji, pidgin only if the tweet is pidgin. No em dashes, hashtags, compliments, bait questions, "it's not X it's Y", broetry, or sounding super smart. Replies are 1–2 lines. Originals are at most 2 lines. Prefer a short honest batch over padding.

## Do the work in these numbered steps. Do not skip. After each step, write a short JSON status object before moving on.

### Step 1 — Inventory
Read used_ids.txt and list how many IDs you loaded.
Output: `{"step":1,"used_id_count":N,"status":"ok"}`

### Step 2 — Load candidates
Read scored.json (or candidates.json if unscored). If you must scout from scratch, only then use the X API or the Playwright collector, then stop and wait if tools fail.
Output: `{"step":2,"candidate_count":N,"status":"ok"}`

### Step 3 — Filter
Drop any row that matches: used id, politics, religion, tragedy, crime, follow-for-follow pods, airdrop/shill, football/celebrity (unless the user lifted the lock), age over the cap (45 weekday, 60 weekend), or a tiny account with a dead thread.
Keep a working list of at most 16 possible replies, sorted by score then freshness.
Output: `{"step":3,"kept":N,"dropped":N,"ids":["..."]}`

### Step 4 — Read each kept thread
For every kept id, read the post text and at least 5 top replies (from the thread payload, or by opening the tweet). Write one line: what the post says, what replies already said, whether you have a new angle. If you have no new angle, mark skip.
Output: `{"step":4,"reviews":[{"id":"...","angle":"...","skip":false}]}`

### Step 5 — Draft
For each non-skip review, write exactly one draft. Then run this self-check and rewrite until all answers are "no" (except pidgin, which is "no" unless the parent tweet is pidgin):

- has em dash or hashtag?
- compliment or bait question?
- "it's not X, it's Y"?
- invented number, incident, or product claim?
- mentions VP / CAO / "as a backend engineer at"?
- more than 2 lines or obviously over ~200 characters?
- starts the same way as another draft in this batch?
- pidgin on an English tweet?
- repeats a top reply?

Output: `{"step":5,"drafts":[{"id":"...","handle":"...","text":"...","checks_passed":true}]}`

### Step 6 — Originals
Write two original posts. Same self-check. Topics: real engineering vs sloppy AI-wrapper talk, or payments / retries / webhooks / real-time backend, without a fake war story and without a "vibe coding" punchline if the user said no hype.
Output: `{"step":6,"originals":["...","..."]}`

### Step 7 — Package
Assign send times 8–10 minutes apart starting ~15 minutes from now, Lagos time, biggest/freshest first. Build intent links:

- reply: `https://x.com/intent/post?in_reply_to=ID&text=URLENCODED`
- quote: `https://x.com/intent/post?text=URLENCODED_TEXT_SPACE_URL`
- original: `https://x.com/intent/post?text=URLENCODED`
- like: `https://x.com/intent/like?tweet_id=ID`

URL-encode with `urllib.parse.quote(text, safe='')`. No raw spaces in the URL.
Write postqueue JSON and the markdown report. Status field must say unsent.
Output: `{"step":7,"files":["...","..."],"reply_count":N,"quote_count":N,"original_count":2,"like_count":N,"spare_count":N}`

### Step 8 — Final self-check
Re-read every draft once. If any check fails, fix the file before you stop. Print the report in chat. Do not call any posting API.
Output: `{"step":8,"status":"unsent","ready_for_owner":true}`
