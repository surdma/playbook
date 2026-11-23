# AuraVibe Restructure — Design

Date: 2026-11-23
Status: Approved for implementation planning
Owner: @surdma

## Problem

AuraVibe works, but the code is scattered:
- Two identical copies of the 70 KB playbook (root and `playbook/`).
- Two dashboards: `dashboard/index.html` (1589 lines, `/`) and `dashboard/index_v2.html` (1247 lines, `/v2/`).
- Three collectors (`collect_candidates_api.py`, `collect_candidates_playwright.py`, `scout_live_cdp.py`) plus `fetch_thread_replies.py`, each re-implementing CDP sessions, snowflake ages and metric parsing.
- Scoring and parsing duplicated between `playbook/score_candidates.py`, `playbook/sync_live_state.py` and `dashboard/server.py`.
- A 897-line `server.py` mixing config I/O, scoring, enrichment, HTTP routes and browser execution.
- Config, state and outputs at the repo root (`auravibe_config.json`, `used_ids.txt`, `auravibe/*.json`), reached via `sys.path` hacks.
- No package metadata, no tests, no single source of truth for paths/constants.
- The project is not its own git repository (git root is the entire home directory, zero commits).

## Goals

1. One installable Python package with one-way dependencies and testable services.
2. One source of truth for scoring, parsing, paths and config.
3. SQLite as the single state store; JSON only as the agent-to-app import format.
4. A typed React dashboard with feature-based structure, built by Vite.
5. A repo that can be reviewed, tested and committed in phases.
6. Runs locally on Windows now and on an Ubuntu VPS later without code forks.

## Non-goals

- Multi-account or multi-tenant support.
- Changing the Aura voice, niche lock, or drafting rules.
- Background workers or an event-sourced send pipeline (revisit only if unattended automation grows).
- Changing growth/quality scoring semantics; the formulas move, they do not change.

## Decisions (confirmed)

| Decision | Choice |
|---|---|
| Depth | Full product restructure |
| Runtime | Windows now, VPS-compatible later |
| Storage | SQLite for everything (queues, drafts, reports, state) |
| Agent handoff | Aura writes a draft JSON, imports via CLI; no folder watcher |
| Frontend | Vite + React + TypeScript |
| Parity | Phased; old dashboard remains until Phase 5; growth-scoring parity verified against 2026-11-23 batch before Phase 1 |
| Inbound mentions | `thebuzter/` (currently `.gitkeep` only) moves to gitignored `data/inbox/mentions/` |
| Architecture | Concern-based monorepo: `backend/` package + `frontend/` app + `data/` |
| Version control | `git init` in the project folder; baseline commit first |

## Architecture

```
auravibe_playbook/
├── AGENTS.md
├── README.md
├── .gitignore  .env.example
├── backend/
│   ├── pyproject.toml           # managed with uv (uv.lock)
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── src/
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── domain/        # schemas.py, constants.py, exceptions.py (pure)
│   │   ├── db/            # base.py, models.py
│   │   ├── repositories/  # all SQL
│   │   ├── services/      # scoring, enrichment, live_sync, drafting, execution, reporting
│   │   ├── collectors/    # base.py, cdp.py, api.py, playwright.py
│   │   ├── api/           # app.py, deps.py, routes/
│   │   ├── cli/           # Typer entrypoints
│   │   └── resources/     # prompts, seed accounts, batch-draft schema
│   └── tests/             # unit/, integration/, fixtures/
├── frontend/              # Vite + React + TS
├── data/                  # gitignored: auravibe.db, inbox/, archive/, logs/
├── docs/                  # architecture.md, agent-workflow.md, playbook.md, superpowers/specs/
└── scripts/               # dev.ps1, dev.sh
```

### Boundary rules

- Dependencies flow one way: `domain ← repositories ← services ← api/cli`.
- `services` and `domain` never import `api` or `cli`.
- `scoring.py` is the only place a score is computed; both CLI and API call it.
- All filesystem paths come from `config.py`.
- The dashboard never opens SQLite; it calls the API.
- Collectors share `base.py` for CDP sessions, snowflake math and metric parsing.
- Legacy files are deleted only after their logic and data are migrated (Phase 5).

## Existing file disposition

| Current | New home |
|---|---|
| `dashboard/server.py` | `backend/src/auravibe/api/` + `services/` (split by concern) |
| `dashboard/index.html`, `index_v2.html` | Rebuilt under `frontend/features/`; old files removed in Phase 5 |
| `playbook/*.py` | `collectors/`, `services/`, `cli/` (shared helpers in `collectors/base.py`) |
| `AURAVIBE_PLAYBOOK.md` (both copies) | One `docs/playbook.md` |
| `playbook/SYSTEM_PROMPT.md`, `USER_PROMPT*.md` | `backend/src/auravibe/resources/prompts/` |
| `playbook/seed_accounts.json`, `postqueue.schema.json` | `backend/src/auravibe/resources/` |
| `playbook/auravibe.service`, `.timer`, `cron.example`, GitHub Action | `scripts/deploy/` (VPS-ready, unused locally) |
| `auravibe/*.json`, `used_ids.txt` | Imported into SQLite, then archived under `data/archive/legacy/` |
| `auravibe_config.json` | `app_settings` table (runtime toggles) + `.env` (secrets) |
| `thebuzter/` (inbound mentions) | `data/inbox/mentions/` (gitignored) |
| `.agents/agents/aura.md`, `AGENTS.md`, `opencode.json` | Stay at root, updated to point at the new layout |

## Data model (SQLite)

Database: `data/auravibe.db`, WAL mode, foreign keys enforced, timestamps in UTC.

| Table | Key fields | Purpose |
|---|---|---|
| `batches` | `id`, `run`, `date`, `slot`, `account`, `user_id`, `status`, `note`, `goal`, `report_md`, `imported_from`, `created_at` | One scouting batch. |
| `items` | `id`, `batch_id`, `n`, `kind` (`reply`/`quote`/`original`/`spare_reply`/`spare_quote`), `section`, `send_at`, `tweet_id`, `thread_url`, `author_handle`, `author_followers`, `posted_at_utc`, `age_when_found_min`, `context`, `text`, `item_status`, `tap_link`, `verified_on_x`, `verified_url`, `created_at`, `updated_at` | Drafted targets. Unique `(batch_id, kind, n)`; index on `tweet_id`. |
| `item_variants` | `item_id`, `idx`, `label`, `angle`, `text`, `tap_link` | The V1/V2/V3 drafts. |
| `authors` | `handle` PK, `display_name`, `followers`, `cohort`, `feed_source`, `prior_engaged`, `last_seen_at` | Author intel shared across batches. |
| `metric_snapshots` | `tweet_id`, `captured_at`, `views`, `likes`, `replies`, `retweets`, `source`; PK `(tweet_id, captured_at)` | Telemetry time series; velocity from deltas. |
| `like_targets` | `batch_id`, `tweet_id`, `handle`, `why`, `tap_link`, `status` | Likes (no drafts). |
| `used_ids` | `tweet_id` PK, `first_used_at`, `batch_id` | Dedupe list, written on import. |
| `events` | `id`, `batch_id`, `item_id`, `action`, `from_status`, `to_status`, `detail`, `created_at` | Audit trail. |
| `app_settings` | `key` PK, `value_json`, `updated_at` | Runtime toggles. |

**Derived, never stored:** growth priority and quality scores, computed on read from the latest snapshot + item + author. `metric_snapshots` is the only mutable telemetry.

**Legacy migration:** `auravibe db import-legacy` reads `auravibe/*.json`, reports and `used_ids.txt` into the schema, then moves the files to `data/archive/legacy/`. Nothing is deleted.

## Agent contract

Aura writes a draft JSON (existing `postqueue` shape, schema renamed `batch-draft.schema.json`) into `data/inbox/`, then:

```
auravibe batch import data/inbox/postqueue_<date>_<slot>.json --report data/inbox/report_<date>_<slot>.md
```

Import validates the schema, upserts authors, inserts the batch, items, variants and likes, writes `used_ids`, records an event, and archives the source files. Re-importing the same `(date, slot)` updates in place.

Autonomous sending remains an explicit `auravibe execute` call. Importing a batch never triggers posting.

## CLI

Single Typer entrypoint `auravibe`:

`serve` · `db init|migrate|import-legacy|backup` · `batch import|list|show|export` · `collect --source cdp|api|playwright` · `score` · `sync [--verify]` · `execute [--batch]` · `settings get|set`

## API

Prefix `/api/v1`, bound to localhost by default:

- `GET /batches`, `GET /batches/{id}`, `GET /batches/{id}/items`
- `POST /items/{id}/status`
- `POST /batches/{id}/sync`, `POST /batches/{id}/verify`
- `GET /settings`, `PUT /settings`
- `POST /browser/check`, `POST /browser/execute`
- `GET /health`, plus `/openapi.json` for generated TypeScript types.

Errors: domain exceptions map to structured HTTP responses and readable CLI exit codes; validation lists every offending field.

## Frontend (`ui-taste` + `ui-ux-pro-max` Contract)

```
src/
  app/         router, providers, shell/sidebar
  api/         client.ts (generated), queries.ts (TanStack Query)
  components/  Button, Badge, Card, Tabs, Toggle, Toast, Modal, Progress, Skeleton
  features/    queue/ likes/ spares/ report/ composer/ settings/
  lib/         format.ts, cn.ts, growth.ts
  styles/      Tailwind entry with locked tokens
```

### Visual System ("Editorial Signal Desk")
- **Grey family (Warm Obsidian only):** Canvas `#0C0C0E`, Inset `#101013`, Surface `#131316`, Elevated `#1A1A1F`, Input `#0E0E11`, Hairline borders `#232329` / `#2B2B33` / `#3A3A45`.
- **Single locked accent:** Signal Vermilion `#EA580C` (hover `#F97316`, pressed `#C2410C`) — reserved strictly for brand mark, active nav bar, progress fill, Autonomous toggle, and primary X action CTAs.
- **Semantic status only:** Live/Prime `#22C55E`, Warning/`>45m` `#EAB308`, Danger/Skipped `#EF4444`. Always paired with icon or text label (never color-only).
- **Typography:** `Inter` (UI sans) + `JetBrains Mono` (`tabular-nums` for scores, timestamps, tweet IDs, char counters).
- **Shape lock:** Cards `10px`, Controls/Buttons/Inputs `6px`, Tags `4px`, Status dots/Switches `999px`. Zero emojis in UI chrome (consistent 1.5px–1.8px stroke inline SVG icons only).
- **Tokens & primitives:** Warm Obsidian + Signal Vermilion tokens live in `tailwind.config.ts`; no CDN in production. Flowbite JS widgets are replaced by internal accessible primitives with the same ARIA/keyboard intent; `AGENTS.md` is amended in Phase 5.
- **State management:** TanStack Query owns server state; no duplicated fetch logic.

### Full State Cycles & Interaction (`ui-taste` + `ui-ux-pro-max`)
- **Required states on every view:** layout-matched skeleton loaders (`>300ms`), composed empty states with clear recovery action, inline specific error banners with retry, plus distinct hover/pressed/focus/disabled/selected/expanded states.
- **Accessibility (WCAG AA):** ≥4.5:1 normal text contrast (≥3:1 large text & UI glyphs), visible 2–4px focus rings on all interactive elements, logical tab order & Escape dismissal for modals/drawers, `aria-label` on icon-only controls, `aria-live="polite"` non-focus-stealing toasts (3–5s auto-dismiss), `role="alert"` for inline errors.
- **Touch & responsive:** persistent `248px` sidebar on desktop (`≥1024px`), collapsible drawer on mobile (`375px`) with zero horizontal scroll and ≥44×44px interactive touch targets.
- **Motion discipline:** 150–300ms ease-out micro-interactions on `transform`/`opacity` only; no routine page-load choreography; full `prefers-reduced-motion` compliance.
- **Mechanical anti-slop pre-flight (before Phase 1–4 sign-off):** distinct accent hues = `1`, all radii from the locked scale, chrome emojis = `0`, unmotivated gradients = `0`, one consistent label per action intent.
- **Visual verification gate:** compare rendered `/app` against the incumbent `dashboard/index.html` baseline at desktop (`1440×900`) and mobile (`375×812`) across Queue, Spares, Likes, Report, Composer, and Settings before removing legacy files in Phase 5.

## Testing and quality gates

- Unit: growth/quality scoring (golden fixtures from the 2026-11-23 batch), snowflake, metric parsing, intent encoding, draft validation, send-gap risk.
- Integration: import → DB → API round trip, status transitions, settings, legacy import.
- Contract: OpenAPI snapshot check so generated TS types cannot drift.
- Frontend: Vitest + Testing Library (including loading/empty/error states and a11y attributes); Playwright smoke + desktop/mobile visual verification on `/app`.
- Gates: `ruff`, `mypy` on `domain`/`services`, `pytest`, `tsc --noEmit`, `eslint`, `vitest`.

## Rollout phases

| Phase | Ships | Gate |
|---|---|---|
| 0 | Repo init, baseline commit, package skeleton, config, DB + Alembic, CLI import, unit tests on ported logic | `pytest` green |
| 1 | Read API + React shell: queue, filters, growth sort, intel panes | Queue view parity at `/app` |
| 2 | Item actions: status, copy, intent, Open in Chrome, sync/verify | Actions parity |
| 3 | Spares, Likes, Report views | Views parity |
| 4 | Composer, settings, autonomous controls | Full parity |
| 5 | Remove `dashboard/`, `playbook/`, duplicate playbook; docs and VPS runbook | Legacy code gone |

Each phase is one commit. The old UI stays at `/` until Phase 5.

## Risks and mitigations

- **Behavior drift during the port.** Golden fixtures from the current batch assert identical scores and intent links before the old code is removed.
- **Data loss during migration.** `db import-legacy` is additive and archives sources; a backup is taken before removing files.
- **Scope creep into automation.** Execution stays manual and explicit until Phase 4 parity is signed off.
- **SQLite locking on Windows.** WAL mode, short transactions, single-writer CLI; API reads use pooled sessions.
