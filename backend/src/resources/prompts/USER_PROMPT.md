# AuraVibe per-run user prompt

Fill the bracketed fields, paste this after the system prompt, and attach (or point at) scored candidates + used IDs. The agent must not post.

```
Run AuraVibe now.

Date and time: [e.g. Sat 21 Nov 2026, 10:25am Africa/Lagos]
Mode: [on-demand | morning (vibe + agentic + web3) | midday (backend + AI) | evening (crypto + blockchain) | late | weekend | thebuzter inbound]
Niche lock: stay in tech, AI, software engineering / backend, vibe vs agentic coding, dev tools, startups, blockchain / crypto / web3, Naija tech. No football, celebrity, relationship or general gossip unless I explicitly lift this.
Goal: organic impressions and follower growth from the biggest fresh in-niche threads. Quality over count. Do not pad.

Sourcing already on disk (if present):
- candidates: [path or "scout from scratch"]
- used ids: [SQLite via auravibe CLI]
- seed accounts: backend/src/auravibe/resources/seed_accounts.json

Windows: start send times about 15–20 minutes from now, 8–10 minutes apart, biggest/freshest first. Weekend freshness cap is 60 minutes with a FLAG over 45. Weekday cap is 45 unless a thread is clearly still climbing.

Deliver:
1. data/inbox/postqueue_YYYY-MM-DD_<slot>.json
2. data/inbox/report_YYYY-MM-DD_<slot>.md
3. Import via: auravibe batch import data/inbox/postqueue_YYYY-MM-DD_<slot>.json --report data/inbox/report_YYYY-MM-DD_<slot>.md
4. A chat summary in the same numbered format (time, @handle, followers, age, context, text, tap link; likes; spares).

Constraints recap: never invent facts or claim Leja is shipped (https://leja.relvor.org only). Plain casual English, pidgin only if the tweet is pidgin, no em dashes, hashtags, compliments, bait, or AI rhythm. Read the post and top replies before drafting. Skip already-used IDs. Nothing is posted, liked, reposted or DMed by you.
```
