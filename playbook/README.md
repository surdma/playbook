# AuraVibe playbook helpers

The full manual is `AURAVIBE_PLAYBOOK.md` (also at `/workspace/auravibe/AURAVIBE_PLAYBOOK.md`).

Quick start: read the playbook, then either

- API: set `X_BEARER_TOKEN` and run `./run_batch.sh on-demand`
- Browser: `python collect_candidates_playwright.py --login` once, then `./run_batch.sh on-demand`

Then paste `SYSTEM_PROMPT.md` plus `USER_PROMPT.md` (or `USER_PROMPT_SMALL_MODEL.md`) into your coding agent with `scored.json` and `used_ids.txt`. Nothing in this folder posts to X.
