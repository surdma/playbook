# AuraVibe per-run user prompt

Fill the bracketed fields, paste this after the system prompt, and attach (or point at) scored candidates + used IDs. The agent must not post.

```
Run AuraVibe now.

Date and time: [e.g. Sat 21 Nov 2026, 10:25am Africa/Lagos]
Mode: [on-demand | morning (vibe + agentic + web3) | midday (backend + AI) | evening (crypto + blockchain) | late | weekend | thebuzter inbound]
Niche lock: stay in tech, AI, software engineering / backend, vibe vs agentic coding, dev tools, startups, blockchain / crypto / web3, Naija tech. No football, celebrity, relationship or general gossip unless I explicitly lift this.
Goal: organic impressions and follower growth from the biggest fresh in-niche threads. Quality over count. Do not pad.

Sourcing already on disk (if present):
- candidates: [path or "scout from scratch via agent-browser CDP"]
- used ids: [SQLite via auravibe CLI]
- seed accounts: backend/src/resources/seed_accounts.json

Skills to invoke:
- Scout & read thread: agent-browser, twitter-reader
- Room reading & OP vs reply-to-reply decision: conversation-ng
- Dynamic 5-tone drafting (pick 3 of 5): x-nigerian-aura, social-post-ng (originals), tweet-writer / x-writer (hooks)
- Reach sanity check: x-algorithm, twitter-algorithm-optimizer
- Final anti-AI pass: humanizer-ng, communication-review-ng

Windows: start send times about 15–20 minutes from now, 8–10 minutes apart, biggest/freshest first. Weekend freshness cap is 60 minutes with a FLAG over 45. Weekday cap is 45 unless a thread is clearly still climbing.

Deliver:
1. data/inbox/postqueue_YYYY-MM-DD_<slot>.json (with 3 dynamically chosen tone variants per item)
2. data/inbox/report_YYYY-MM-DD_<slot>.md
3. Import via: uv run --directory backend auravibe batch import data/inbox/postqueue_YYYY-MM-DD_<slot>.json --report data/inbox/report_YYYY-MM-DD_<slot>.md
4. A chat summary in the same numbered format (time, target type op/reply-to-reply, @handle, followers, age, thread mood & context, 3 tone variants + tap links; likes; spares).

Constraints recap: never invent facts or claim Leja is shipped (https://leja.relvor.org only). Read the OP AND top replies/mood before drafting; target a high-signal reply inside the thread (reply-to-reply) when it beats replying to a saturated OP. Never use rigid Primary/Punchy/Builder labels — dynamically pick any 3 of the 5 tones (Gist & Banter, Dry / Deadpan Wit, Playful Provocation, Raw Field Notes, Sharp Vernacular / Pidgin Touch) per thread. Asymmetric pacing, earned vernacular only, zero em dashes, hashtags, compliments, contrast clichés ("It's not X, it's Y" / "Stop doing X. Start doing Y."), empty bait closers, or AI rhythm. Skip already-used IDs. Nothing is posted, liked, reposted or DMed by you.
```
