# AuraVibe playbook helpers (Legacy Copy — Synced with 5-Tone Dynamic System)

The full manual is `AURAVIBE_PLAYBOOK.md` (synced with `docs/playbook.md`).

Quick start: read the playbook, then either

- API: set `X_BEARER_TOKEN` and run `./run_batch.sh on-demand`
- Browser: `python collect_candidates_playwright.py --login` once, then `./run_batch.sh on-demand`

Then paste `SYSTEM_PROMPT.md` plus `USER_PROMPT.md` (or `USER_PROMPT_SMALL_MODEL.md`) into your coding agent with `scored.json` and `used_ids.txt`.
Invoke skills: `agent-browser` / `twitter-reader` (scout & read replies) -> `conversation-ng` (room reading & OP vs reply-to-reply targeting) -> `x-nigerian-aura` (pick any 3 of the 5 human tones: `Gist & Banter`, `Dry / Deadpan Wit`, `Playful Provocation`, `Raw Field Notes`, `Sharp Vernacular / Pidgin Touch`) + `social-post-ng` / `tweet-writer` -> `x-algorithm` / `twitter-algorithm-optimizer` -> `humanizer-ng` + `communication-review-ng` (final anti-AI pass). Nothing in this folder posts to X.
