# AuraVibe (`@surdma`)

Organic X growth engine, scoring core, SQLite state store, FastAPI API, Typer CLI, and React Editorial Signal Desk.

## Repository Layout

```text
auravibe_playbook/
├── backend/          # uv-managed Python 3.12+ package (src/, alembic/, tests/, main.py)
├── frontend/         # Vite + React + TypeScript + Tailwind v3 dashboard
├── data/             # gitignored runtime state (auravibe.db, inbox/, archive/, backups/, logs/)
├── docs/             # playbook.md, architecture.md, agent-workflow.md, vps-runbook.md
├── scripts/          # dev.ps1, dev.sh, deploy/ (systemd/cron/GH Actions)
├── legacy/           # archived pre-restructure dashboard/, playbook/, auravibe/, thebuzter/
├── AGENTS.md         # standing agent rules & live Chrome CDP contract
└── .env.example      # environment configuration template
```

## Quick Start

### 1. Backend (`uv`)
```powershell
cd backend
uv sync
uv run auravibe db migrate
uv run fastapi dev
```
Open `http://127.0.0.1:8000` (serves the built React dashboard at `/` and OpenAPI docs at `/docs`).

### 2. Frontend (separate dev server with HMR, managed by `pnpm`)
```powershell
cd frontend
pnpm install
pnpm run dev
```
Open `http://127.0.0.1:5173` (proxies `/api` to `http://127.0.0.1:8000`).

For separate production deployment (e.g. Vercel / Cloudflare Pages frontend + VPS backend), set `VITE_API_BASE_URL` in `frontend/.env` and add your frontend origin to `AURAVIBE_CORS_ORIGINS` in `.env`.

### 3. CLI (`auravibe`)
```powershell
uv run --directory backend auravibe batch import data/inbox/postqueue_YYYY-MM-DD_slot.json --report data/inbox/report_YYYY-MM-DD_slot.md
uv run --directory backend auravibe batch list
uv run --directory backend auravibe batch show 1
uv run --directory backend auravibe sync 1
uv run --directory backend auravibe collect --source cdp --out data/inbox/candidates.json
```

## Quality Gates
```powershell
# Backend
uv run --directory backend ruff check src tests main.py
uv run --directory backend mypy src/domain src/services
uv run --directory backend pytest tests -v

# Frontend (pnpm + Base UI shadcn/ui)
pnpm --dir frontend run typecheck
pnpm --dir frontend run lint
pnpm --dir frontend run test
pnpm --dir frontend run build
```
