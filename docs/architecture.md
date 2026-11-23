# AuraVibe Architecture

## Layered Backend (`backend/src/`)

Dependencies flow strictly one way: `domain ← repositories ← services ← api / cli`.

- `src/config.py`: single source of truth for all paths (`data/auravibe.db`, `data/inbox/`, `data/archive/`, `data/backups/`) and environment variables (`AURAVIBE_*`).
- `src/domain/`: pure Pydantic DTOs (`schemas.py`), constants (`constants.py`), and domain exceptions (`exceptions.py`). Zero database, HTTP, or CLI imports.
- `src/db/`: SQLAlchemy 2.0 engine (SQLite WAL mode + foreign keys enforced) and ORM tables (`batches`, `items`, `item_variants`, `authors`, `metric_snapshots`, `like_targets`, `used_ids`, `events`, `app_settings`).
- `src/repositories/`: all SQL queries isolated here.
- `src/services/`:
  - `scoring.py`: single source of truth for Growth Priority (Reach 30 + Opportunity 25 + Freshness 20 + Momentum 15 + Human Fit 10 − anti-bot/staleness risk penalties), Quality Score, and pre-draft candidate filtering.
  - `enrichment.py`: derives `author_intel`, `thread_intel`, and `growth` on read from latest `metric_snapshots` (scores are never persisted so they can never go stale).
  - `drafting.py`: canonical URL-encoded X intent link builder + draft variant normalizer.
  - `ingestion.py`: JSON Schema Draft 2020-12 validator (reports all offending fields), idempotent upsert on `(date, slot)`, `used_ids` tracking, and inbox archiving.
  - `live_sync.py`: zero-token X syndication metric refresh into `metric_snapshots` + attached Chrome CDP `@surdma/with_replies` verification.
  - `execution.py`: item & like status transitions, inline draft edits, `events` audit trail, and strict `https://x.com/` attached Chrome execution.
  - `reporting.py`: returns stored report markdown or synthesizes a Growth-Priority-ranked Markdown report from SQLite.
- `src/collectors/`: `base.py` (snowflake UTC, metric parsing, text cleanup, `agent-browser` wrapper), `cdp.py`, `api.py`, `playwright.py`.
- `src/api/`: FastAPI `/api/v1` routes + structured domain error envelopes + static SPA mount for `frontend/dist`.
- `src/cli/`: unified Typer CLI (`auravibe`).

## Frontend (`frontend/src/`)

- **Stack:** Vite + React 19 + TypeScript + Tailwind CSS v3 + TanStack Query + Lucide icons.
- **Design System ("Editorial Signal Desk"):** Warm Obsidian neutrals, single Signal Vermilion accent (`#EA580C`), semantic status colors paired with icons/labels, locked radii (`10px / 6px / 4px / 999px`), `Inter` + `JetBrains Mono` (`tabular-nums`), WCAG AA focus/contrast, `aria-live="polite"` toasts, and `prefers-reduced-motion`.
- **Deployment flexibility:** Works both served by FastAPI at `/` (local convenience) and deployed independently via `VITE_API_BASE_URL` + `AURAVIBE_CORS_ORIGINS`.
