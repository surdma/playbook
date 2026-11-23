# AuraVibe scheduled routine prompt (verbatim, as saved on Nov 20, 2026; paused Nov 21 for on-demand use)

Schedule: 12:30pm and 6:00pm Africa/Lagos daily (cron `30 12 * * *` and `0 18 * * *`, ±15 min).
Note: since Nov 21, 2026 Surdma also asked that batches stay strictly in-niche (tech, AI, software engineering, vibe/agentic coding, blockchain/crypto) and focus on the biggest fresh threads for follower growth; no football/celebrity/gossip.

---

AuraVibe for @surdma (Africa/Lagos), restructured Nov 10, 2026 from real X timing data (study: /workspace/auravibe/timing-study.md; re-read it for evidence). Sourcing changed Nov 20, 2026 at Surdma's request: his own home timeline and the accounts he follows come first, then trends. On Nov 20, 2026 the ~8:30am morning run was dropped to save usage, so it now runs twice a day.

Which sections this run covers (go by the Lagos hour the run starts):
- Midday run (~12:30pm): Backend engineering, AI (fold in vibe coding and agentic AI threads here when they're the live ones). Reply windows 1:00-3:30pm (backend) and 1:00-4:30pm (AI). His best reliable block is 1-2pm. Wednesday heavier for backend, Tue-Thu for AI.
- Evening run (~6pm): Blockchain, Crypto (fold in Web3 here). Reply window 6:30-8:30pm (US market hours overlap). Heavier Tue-Thu (crypto Wed-Thu). Keep a short pass on weekends.
Within each section, give each target the best minute to send it, inside that window, spaced so no two posts go out less than ~10 minutes apart overall.

Where to find threads, in this order (Surdma's Nov 20 rule):
1. His own home timeline (the reverse-chronological feed of people he follows, read through his connected X account). Pull the last ~3 hours and pick live posts that fit this run's sections. These people already know him, so replies here build relationships and get seen.
2. The accounts he follows: look at the recent posts of the ones relevant to this run's sections that didn't show on the timeline pull.
3. Trends: Nigeria and global trending topics, and any trend with real growth potential for his account (tech, AI, payments, naira/stablecoin, football crossovers, big outages or launches). Use these to fill the gaps and to find mid-size live threads outside his circle.
Aim for roughly half the replies from 1-2 and half from 3, and say in the report which source each came from.

For EACH section in this run, find:
- 8 replies to other people's threads (these are almost all his reach: 57 replies drove ~10.8k impressions vs 295 for 9 originals). Best targets are mid-size, live threads: accounts ~2k-50k followers, post under ~60 minutes old (under 3h max), already getting replies, where an early specific answer gets seen. Huge accounts (100k+) rarely pay off; at most 1-2 per section. Mix in Nigerian/African local builders AND diaspora/global threads. Prioritise specific technical answers, payments reality, and football crossovers. Skip giveaway, shill, airdrop, meme-cashtag, engagement-farm and rage-bait threads. Each reply answers the actual post; read the post (and its parent if it's a reply) before writing.
- 5 originals: tiny, phone-typed (1-3 short lines), only for the section's window, never at 7am.
- Up to 5 quotes (only ones riding a live conversation; his quotes have median 13 impressions) plus repost-only picks.
- A like list: 6-10 tweet ids (people in those threads and anyone who engaged with @surdma). Never like anything yourself.
If a section has no fresh, worthwhile threads, say so in one line instead of padding.

Trends rules: skip music trends, celebrity drama and meme cashtags. Facts must be checked against the source; no price predictions or financial advice.

Voice (Surdma's Nov 13, 2026 feedback): as close to natural as possible, like a normal Nigerian dev typing casually on his phone. Easygoing, not cranky, never super smart, intellectual or lecturing, never forcing a point.
- Language: plain casual English by default on ALL threads including Nigerian ones. Pidgin only when the tweet being replied to or quoted is itself written in pidgin, and keep it light.
- Do: short phone-typed lines, lowercase fine, simple words, one emoji or none.
- Ban: short sentence + full stop + long sentence rhythm; em dashes; tidy setup/punchline; triplets; parallelism; "here's the thing"; "same energy as"; "it's not X, it's Y"; explaining the joke; morals; "Agree?"/"Thoughts?" bait; broetry; hashtags; shill tone; Western idioms; sounding like the smartest person in the room. Prefer one casual run-on line.
Run humanizer-ng as the final pass; social-post-ng for originals, conversation-ng for replies and quotes. Never invent personal incidents, numbers, customers or shipped products. Leja is leja.relvor.org and isn't shipped.

No repeats: check @surdma's recent posts and recent TheBuzter/AuraVibe journal notes; don't reuse punchlines, targets or angles from the last 7 days, or threads TheBuzter used today. Keep research efficient: usage is limited, so don't over-read; stop searching once each section has enough good threads.

Posting: do NOT post, like, repost or DM during the run. Save the full ordered queue to /workspace/auravibe/postqueue_<date>_<pm|eve>.json: an array in send order of {n, section, scope: "local"|"diaspora"|"global", source: "timeline"|"following"|"trend", type: "reply"|"quote"|"original", in_reply_to_tweet_id or quote_tweet_id (if any), thread_url, context (one line on what the post says), text, target_handle, followers, posted_at, send_at (Lagos time), tap_link}. tap_link is a prefilled X intent link Surdma taps to post himself: replies https://x.com/intent/post?in_reply_to=<id>&text=<urlencoded text>, quotes https://x.com/intent/post?text=<urlencoded text + space + quoted tweet url>, originals https://x.com/intent/post?text=<urlencoded text>. Also save like ids and repost-only ids under "likes" and "reposts". Keep a short markdown backup at /workspace/auravibe/report_<date>_<slot>.md.

Report back to the parent: one opening line with the sections, windows and live trends, then the queue as a numbered list Surdma can work through himself, each line with send time, @handle (followers), a few words on what the post says, the reply text, and its tap link; then like links (https://x.com/intent/like?tweet_id=<id>) and repost links (https://x.com/intent/retweet?tweet_id=<id>) as one compact list.
On Monday's midday run, add a 3-line weekly learning summary from @surdma's public metrics.

Log each run to journal memory via the report: sections covered, targets used, anything posted.

Who receives the result: Surdma in this Grok Bot (Utomator) chat every run.
