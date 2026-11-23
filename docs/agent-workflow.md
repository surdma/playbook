# AuraVibe Agent Workflow

1. **Scout:** Attach to `@surdma`'s live Chrome CDP session (`agent-browser --session auravibe-b225eeac6ef5 --auto-connect --pin-tab`) or run `uv run --directory backend auravibe collect --source cdp --out data/inbox/candidates.json`.
2. **Score:** Run `uv run --directory backend auravibe score data/inbox/candidates.json --out data/inbox/scored.json` (uses the unified Growth Priority engine and SQLite `used_ids`).
3. **Draft:** Read each kept thread and top replies, draft in `@surdma`'s voice using `backend/src/resources/prompts/SYSTEM_PROMPT.md` and `batch-draft.schema.json`. Save to:
   - `data/inbox/postqueue_YYYY-MM-DD_<slot>.json`
   - `data/inbox/report_YYYY-MM-DD_<slot>.md`
4. **Import into SQLite:**
   ```powershell
   uv run --directory backend auravibe batch import data/inbox/postqueue_YYYY-MM-DD_<slot>.json --report data/inbox/report_YYYY-MM-DD_<slot>.md
   ```
   Import validates all fields, upserts authors/items/variants/likes, records `used_ids` + an audit `events` row, and archives source files into `data/archive/`.
5. **Review & Execute:** Open the Editorial Signal Desk (`http://127.0.0.1:8000` or your deployed frontend) to review Growth Priority rankings, risk flags, and bot-safety spacing, then post manually or invoke `auravibe execute` explicitly. Importing a batch never triggers posting.
