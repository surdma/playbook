# AuraVibe Restructure — Implementation Plan (Phases 0–5)

**Spec:** `docs/superpowers/specs/2026-11-23-auravibe-restructure-design.md`  
**Owner:** `@surdma`  
**Date:** 2026-11-23  
**Constraint:** Legacy `dashboard/` remains live at `/` through Phase 4; new React dashboard ships incrementally at `/app`. Each phase ends with passing quality gates and a single clean commit.

---

## Phase 0 — Package Skeleton, SQLite Schema, Ported Scoring & Legacy Import

**Goal:** Establish `backend/` as an installable Python package with one-way layer boundaries (`domain ← repositories ← services ← api/cli`), SQLite + Alembic schema, ported growth/quality scoring verified by golden fixtures from `auravibe/postqueue_2026-11-23_ondemand.json`, and CLI batch/legacy import.

### Tasks

1. **Bootstrap `backend/` package & tooling**
   - Create `backend/pyproject.toml` (Python `>=3.12`, dependencies: `fastapi`, `uvicorn[standard]`, `sqlalchemy>=2.0`, `alembic`, `pydantic>=2.0`, `pydantic-settings`, `typer`, `jsonschema`; dev deps: `pytest`, `httpx`, `ruff`, `mypy`).
   - Add console script entrypoint `auravibe = "auravibe.cli.main:app"`.
   - Create `.env.example` at repo root with `AURAVIBE_DATA_DIR`, `AURAVIBE_HOST`, `AURAVIBE_PORT`, `AURAVIBE_BROWSER_SESSION`.
   - Install editable package (`pip install -e "./backend[dev]"`).

2. **Config, logging & domain layer (pure, zero I/O)**
   - `backend/src/auravibe/config.py`: `Settings(BaseSettings)` resolving all paths (`data_dir`, `db_path`, `inbox_dir`, `mentions_dir`, `archive_dir`, `logs_dir`) from env / `.env`.
   - `backend/src/auravibe/logging.py`: structured logger config.
   - `backend/src/auravibe/domain/constants.py`: avoid-list regexes, crossover regexes, cohort map, age caps, growth/quality thresholds.
   - `backend/src/auravibe/domain/exceptions.py`: `AuraVibeError`, `BatchValidationError` (collects *all* offending fields), `ItemNotFoundError`, `BatchNotFoundError`, `BrowserUnavailableError`.
   - `backend/src/auravibe/domain/schemas.py`: Pydantic v2 DTOs for `Batch`, `Item`, `ItemVariant`, `AuthorIntel`, `ThreadIntel`, `GrowthScore`, `LikeTarget`, `AppSettings`, `DraftBatchInput`.
   - Copy package resources into `backend/src/auravibe/resources/`:
     - `batch-draft.schema.json` (from `playbook/postqueue.schema.json`)
     - `seed_accounts.json` (from `playbook/seed_accounts.json`)
     - `prompts/` (`SYSTEM_PROMPT.md`, `USER_PROMPT.md`, `USER_PROMPT_SMALL_MODEL.md`, `ROUTINE_PROMPT_auravibe_2x_daily.md`)

3. **Database & Alembic migrations**
   - `backend/src/auravibe/db/base.py`: SQLAlchemy 2.0 engine with SQLite `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;` on connect, `SessionLocal`, `Base`.
   - `backend/src/auravibe/db/models.py`: ORM tables matching spec: `batches`, `items`, `item_variants`, `authors`, `metric_snapshots`, `like_targets`, `used_ids`, `events`, `app_settings`.
   - Initialize `backend/alembic.ini` + `backend/alembic/versions/0001_initial_schema.py`.

4. **Repositories (all SQL isolated here)**
   - `backend/src/auravibe/repositories/`: `batches.py`, `items.py`, `metrics.py`, `used_ids.py`, `authors.py`, `events.py`, `settings.py`.
   - Enforce upsert semantics on `(date, slot)` for batch re-imports and `(tweet_id, captured_at)` for metric snapshots.

5. **Core services & shared collector base**
   - `backend/src/auravibe/collectors/base.py`: single canonical `snowflake_to_utc`, `age_minutes`, `parse_metric_num`, `format_compact_num`, `extract_display_name`, and `run_agent_browser` wrapper (honoring `--auto-connect --pin-tab` and never spawning isolated Chrome).
   - `backend/src/auravibe/services/drafting.py`: canonical `build_intent_link` + `build_draft_variants` (replaces `encode_intent.py` and `server.py` copy).
   - `backend/src/auravibe/services/scoring.py`: single source of truth for:
     - `compute_quality_score` (freshness/openness/traction)
     - `compute_growth_priority` + `apply_growth_priority` (reach 30 + opportunity 25 + freshness 20 + momentum 15 + human fit 10 − risk penalties + bot-safety label)
     - `score_candidate_row` (pre-draft filtering + growth-aligned ranking)
   - `backend/src/auravibe/services/enrichment.py`: derives `author_intel`, `source_tweet`, `thread_intel`, `draft_variants`, and `growth` on read from DB rows + latest `metric_snapshots` (scores never persisted).
   - `backend/src/auravibe/services/ingestion.py`: validates draft JSON against `batch-draft.schema.json` (returning all field errors), upserts authors/batch/items/variants/likes, writes `used_ids`, records an `events` row, archives source files to `data/archive/`.
   - `backend/src/auravibe/services/legacy_import.py`: reads `auravibe/postqueue_*.json`, `report_*.md`, `live_metrics_cache.json`, `thread_replies_live.json`, `candidates_live.json`, `used_ids.txt`, and `auravibe_config.json` into SQLite, then copies/archives them to `data/archive/legacy/` (non-destructive).

6. **CLI (`auravibe`)**
   - `backend/src/auravibe/cli/main.py`: Typer commands for `db init|migrate|import-legacy|backup`, `batch import|list|show|export`, `score`, `settings get|set`.

7. **Phase 0 Tests (TDD + Golden Parity)**
   - Capture golden snapshot fixtures from `auravibe/postqueue_2026-11-23_ondemand.json` + current `dashboard/server.py` output.
   - `backend/tests/unit/test_scoring.py`: assert exact parity of `quality_score`, `growth.score`, `growth.grade`, `risk_flags`, `bot_safety`, and `components` against the 2026-11-23 golden fixture, plus edge cases (send gaps `<6m`, `6–9m`, `>=10m`, repeat author, crowded >50/>80, stale >45/>90, unknown views).
   - `backend/tests/unit/test_parsing_and_intents.py`: snowflake UTC, metric parsing (`16\n17`, `12.4K`, `1.2M`), intent link encoding.
   - `backend/tests/unit/test_draft_validation.py`: multi-field `BatchValidationError` reporting.
   - `backend/tests/integration/test_import_and_legacy.py`: SQLite round trip, idempotent re-import on `(date, slot)`, `import-legacy`.

### Phase 0 Gate
```powershell
ruff check backend/src backend/tests
mypy backend/src/auravibe/domain backend/src/auravibe/services
pytest backend/tests
```
Commit: `feat(backend): scaffold package, SQLite schema, scoring service, and CLI import (Phase 0)`

---

## Phase 1 — Read API (`/api/v1`) + React Shell & Queue View (`/app`)

**Goal:** Ship the typed `/api/v1` read endpoints and the Vite + React + TypeScript shell with full Queue View parity at `/app`, built strictly to the `ui-taste` + `ui-ux-pro-max` contract.

### Tasks

1. **Backend Read API & OpenAPI contract**
   - `backend/src/auravibe/api/app.py`, `deps.py`, `errors.py` (maps domain exceptions to structured JSON error envelopes).
   - Routes under `/api/v1`:
     - `GET /health`
     - `GET /batches`
     - `GET /batches/{id}` (includes batch metadata, summary counts, report markdown)
     - `GET /batches/{id}/items` (enriched with derived `thread_intel`, `author_intel`, `growth`, `draft_variants`)
     - `GET /settings`
   - Mount legacy routes at `/` (temporarily delegating or keeping `dashboard/server.py` untouched while `auravibe serve` serves `/app` static bundle + `/api/v1` and redirects or mounts legacy `/` so zero downtime).
   - Add OpenAPI contract snapshot test (`backend/tests/integration/test_openapi_contract.py`).

2. **Frontend scaffold (`frontend/`)**
   - Vite + React 19 + TypeScript + Tailwind CSS v3 (`tailwind.config.ts` with locked Warm Obsidian + Signal Vermilion tokens, `Inter` + `JetBrains Mono` fonts, locked radius scale `10px / 6px / 4px / 999px`).
   - Install `@tanstack/react-query`, `lucide-react` (1.5–1.8px stroke icons, zero chrome emojis), `openapi-typescript` (or typed client generator from `/openapi.json`), `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`, `eslint`.
   - `frontend/src/api/client.ts` (generated types + typed fetch wrapper) and `frontend/src/api/queries.ts` (TanStack Query hooks).

3. **Accessible internal UI primitives (`frontend/src/components/`)**
   - `Button`, `Badge`, `Card`, `Tabs`, `Toggle`, `Toast` (`aria-live="polite"`), `Modal` (Escape + focus trap), `Progress`, `Skeleton`.
   - Every primitive enforces WCAG AA contrast, visible 2–4px focus rings, `cursor-pointer`, `prefers-reduced-motion`, and locked radius/color tokens.

4. **App Shell & Queue Feature (`frontend/src/app/`, `frontend/src/features/queue/`)**
   - Persistent `248px` desktop sidebar (`≥1024px`) + collapsible mobile drawer (`<1024px`, ≥44×44px touch targets) with Brand mark, Batch Selector, Navigation (`Queue`, `Spares`, `Likes`, `Report`, `Composer`, `Settings`), Batch Signal summary, and Runtime status badge.
   - Queue workspace:
     - 3-way sort cycle: **Growth Priority** (default) → **Schedule** → **Top Quality**.
     - Status & type filters (`All`, `Unsent`, `Sent`, `Skipped`, `Reply`, `Quote`, `Original`).
     - Split-Body Editorial Decision Dossier cards: source post verbatim, author intel, tabular-nums metrics/velocity/saturation, Growth Score + Grade pill (icon + label, never color-only), risk chips, bot-safety indicator, draft variant selector (`V1/V2/V3`).
     - Full state cycle: layout-matched skeleton cards while loading, composed empty state with CLI import hint when no batches exist, inline error alert with Retry button.

5. **Phase 1 Tests & Pre-flight**
   - Integration tests for `/api/v1/batches*` and `/api/v1/health`.
   - Vitest tests for Queue sorting, filtering, skeleton/empty/error states, and a11y roles/labels.
   - `ui-taste` mechanical slop pre-flight check.

### Phase 1 Gate
```powershell
pytest backend/tests
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
```
Commit: `feat(ui,api): add v1 read API and React queue view at /app (Phase 1)`

---

## Phase 2 — Item Actions, Live Sync & Chrome Execution

**Goal:** Wire all interactive queue actions in `/api/v1` and `/app` with optimistic/safe UI feedback and audit logging in `events`.

### Tasks

1. **Backend Services & Write API**
   - `backend/src/auravibe/services/live_sync.py`: port `playbook/sync_live_state.py` to write new `metric_snapshots` rows (time-series deltas instead of overwriting a JSON cache) and optional CDP reply verification.
   - `backend/src/auravibe/services/execution.py`: safe `https://x.com/` link execution via attached `@surdma` Chrome CDP (`collectors/base.py`), honoring `headless_mode` and stagger checks.
   - Routes:
     - `POST /api/v1/items/{id}/status` (updates status + optional edited text + regenerates `tap_link`, updates batch status, logs `events` row)
     - `POST /api/v1/batches/{id}/sync`
     - `POST /api/v1/batches/{id}/verify`
     - `POST /api/v1/browser/check`
     - `POST /api/v1/browser/execute`
   - CLI commands: `auravibe sync [--verify]`, `auravibe execute [--batch]`.

2. **Frontend Queue Actions**
   - Inline draft text editor with live char counter (`tabular-nums`) and regenerated intent link.
   - One-click **Reply / Quote / Post Original** (opens intent link), **Open in Chrome** (CDP execute), **Open Thread**, **Copy**, **Mark Sent**, **Skip**.
   - Header **Sync Live Metrics** and **Verify on X** buttons with loading spinners, disabled states during flight, and `aria-live="polite"` toast feedback.
   - Sidebar live Chrome DevTools (`@surdma`) connection indicator + one-click re-check.

3. **Phase 2 Tests**
   - Backend integration tests for status transitions, event audit trail, invalid URL rejection on `/browser/execute`, sync snapshot insertion.
   - Frontend Vitest tests for optimistic/async action buttons, copy/toast feedback, and error recovery.

### Phase 2 Gate
```powershell
ruff check backend/src backend/tests
mypy backend/src/auravibe/domain backend/src/auravibe/services
pytest backend/tests
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
```
Commit: `feat(actions): add item status, live sync, and Chrome CDP execution (Phase 2)`

---

## Phase 3 — Spares, Likes & Report Views

**Goal:** Reach view parity for Spares, Likes, and Markdown Reports in `/app`.

### Tasks

1. **Backend**
   - `POST /api/v1/likes/{id}/status` (mark like target `done` / `unsent`, write `events` row).
   - `backend/src/auravibe/services/reporting.py`: export/render batch report markdown from SQLite.

2. **Frontend Features**
   - `frontend/src/features/spares/`: growth-sorted spare replies & quotes with variant selector, copy, intent link, and Open in Chrome.
   - `frontend/src/features/likes/`: compact like targets list with handle, reason, Open Like Intent, and Done toggle.
   - `frontend/src/features/report/`: clean readable Markdown report view (65–75ch measure, tabular tables, copy markdown button, empty state if batch has no report).

3. **Phase 3 Tests**
   - Backend integration test for like status transition + report export.
   - Frontend Vitest tests for Spares, Likes, and Report views (including empty states).

### Phase 3 Gate
```powershell
pytest backend/tests
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
```
Commit: `feat(views): add Spares, Likes, and Report views (Phase 3)`

---

## Phase 4 — Composer, Settings, Collectors & Autonomous Controls

**Goal:** Complete full feature parity in `/app` and consolidate the 3 legacy collectors under `backend/src/auravibe/collectors/`.

### Tasks

1. **Backend Settings, Intent Builder & Collectors**
   - `PUT /api/v1/settings` (updates `app_settings` for `mode`, `niche_lock`, `headless_mode`, `autonomous_mode`, `autonomous_controls` including `stagger_minutes` 5–60).
   - `POST /api/v1/intent/build` (live composer intent URL builder).
   - Port collectors to share `collectors/base.py`:
     - `collectors/cdp.py` (from `scout_live_cdp.py` + `fetch_thread_replies.py`)
     - `collectors/api.py` (from `collect_candidates_api.py`)
     - `collectors/playwright.py` (from `collect_candidates_playwright.py`)
   - Wire `auravibe collect --source cdp|api|playwright`.

2. **Frontend Features**
   - `frontend/src/features/composer/`: ad-hoc Reply / Quote / Original / Like / Repost intent link composer with char counter, live encoded link preview, copy, and Open in Chrome.
   - `frontend/src/features/settings/`: live toggles for **Autonomous Growth Mode** (with explicit confirmation modal before enabling), per-action controls (`auto_reply`, `auto_quote`, `auto_like`, `auto_original`), **Stagger Minutes** slider/input (5–60m), **Headless / Token-Saver Mode**, and **Niche Lock**.

3. **Playwright E2E & `ui-taste` Visual Verification**
   - Add Playwright smoke test covering `/app` queue render, sort cycle, filter, spares/likes/report/composer/settings navigation, and keyboard focus.
   - Visually inspect rendered `/app` vs incumbent `dashboard/index.html` at desktop (`1440×900`) and mobile (`375×812`); fix any visual/contrast/layout discrepancies.

### Phase 4 Gate
```powershell
ruff check backend/src backend/tests
mypy backend/src/auravibe/domain backend/src/auravibe/services
pytest backend/tests
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
```
Commit: `feat(parity): add Composer, Settings, unified collectors, and E2E checks (Phase 4)`

---

## Phase 5 — Cutover, Legacy Cleanup & Documentation

**Goal:** Promote `/app` to `/`, archive legacy data via `auravibe db import-legacy`, remove obsolete scattered files, and finalize docs + VPS runbook.

### Tasks

1. **Data migration & backup**
   - Run `auravibe db backup` + `auravibe db import-legacy` to ingest all `auravibe/` JSON/MD/cache files and `used_ids.txt` into `data/auravibe.db`, archiving originals under `data/archive/legacy/`.
   - Move `thebuzter/` inbound mentions convention to `data/inbox/mentions/`.

2. **Serve React build at `/` & remove legacy code**
   - Update `backend/src/auravibe/api/app.py` to serve `frontend/dist` at `/` (SPA fallback).
   - Move `AURAVIBE_PLAYBOOK.md` → `docs/playbook.md` (delete duplicate copy).
   - Move `playbook/auravibe.service`, `auravibe.timer`, `cron.example`, `github-actions-auravibe.yml`, `run_batch.sh` → `scripts/deploy/`.
   - Add `scripts/dev.ps1` and `scripts/dev.sh` for one-command local dev (backend + Vite).
   - Delete legacy `dashboard/` (`server.py`, `index.html`, `index_v2.html`), `playbook/`, root `requirements.txt`, `auravibe_config.json`, `used_ids.txt`, `thebuzter/`.

3. **Update Docs & Agent Contracts**
   - Trim & update `AGENTS.md` (amend §6 and §7 for Vite/React/Tailwind + internal accessible primitives, new `auravibe` CLI commands, `data/inbox/` handoff).
   - Update `.agents/agents/aura.md` and `opencode.json` paths/permissions for the new layout.
   - Write `README.md`, `docs/architecture.md`, `docs/agent-workflow.md`, and `docs/vps-runbook.md`.

### Phase 5 Gate
```powershell
ruff check backend/src backend/tests
mypy backend/src/auravibe/domain backend/src/auravibe/services
pytest backend/tests
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
auravibe db migrate && auravibe batch list
```
Commit: `chore(cutover): promote React app to /, remove legacy files, and update docs (Phase 5)`
