# AuraVibe Agent Workflow

1. **Scout (`agent-browser`, `twitter-reader`):** Attach to `@surdma`'s live Chrome CDP session (`agent-browser --session auravibe-b225eeac6ef5 --auto-connect --pin-tab`) or run `uv run --directory backend auravibe collect --source cdp --out data/inbox/candidates.json`.
2. **Score (`x-algorithm`, `twitter-algorithm-optimizer`):** Run `uv run --directory backend auravibe score data/inbox/candidates.json --out data/inbox/scored.json` (uses the unified Growth Priority engine and SQLite `used_ids`).
3. **Read the Room & Target Dynamically (`conversation-ng`):** For each kept thread, read the OP **and** top 5–10 replies to capture the thread's mood, what people already said, and where the live heat is. Decide dynamically whether to target the **OP** (`reply_target_type: "op"`) or a **specific high-signal reply inside the thread** (`reply_target_type: "reply_to_reply"`).
4. **Draft 3 Dynamic Tones (`x-nigerian-aura`, `social-post-ng`, `tweet-writer` / `x-writer`):** Using `backend/src/resources/prompts/SYSTEM_PROMPT.md` and `batch-draft.schema.json`, pick **any 3 of the 5 human tones** that best match the thread, trend, mood, and context:
   - `Gist & Banter`
   - `Dry / Deadpan Wit`
   - `Playful Provocation`
   - `Raw Field Notes`
   - `Sharp Vernacular / Pidgin Touch`
   Run **`humanizer-ng`** (and **`communication-review-ng`** when auditing batch quality) as the final pass to strip all AI tells. Save to:
   - `data/inbox/postqueue_YYYY-MM-DD_<slot>.json`
   - `data/inbox/report_YYYY-MM-DD_<slot>.md`
5. **Import into SQLite:**
   ```powershell
   uv run --directory backend auravibe batch import data/inbox/postqueue_YYYY-MM-DD_<slot>.json --report data/inbox/report_YYYY-MM-DD_<slot>.md
   ```
   Import validates all fields, upserts authors/items/variants/likes, records `used_ids` + an audit `events` row, and archives source files into `data/archive/`.
6. **Review & Execute:** Open the Editorial Signal Desk (`http://127.0.0.1:8000` or your deployed frontend) to review Growth Priority rankings, risk flags, and bot-safety spacing, then post manually or invoke `auravibe execute` explicitly. Importing a batch never triggers posting.
