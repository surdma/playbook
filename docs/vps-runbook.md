# AuraVibe Ubuntu VPS Runbook

## 1. Install `uv` & Sync Backend
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
cd /opt/auravibe_playbook/backend
uv sync --frozen
```

## 2. Configure `.env`
Copy `.env.example` to `.env` at the repo root:
```env
AURAVIBE_DATA_DIR=/var/lib/auravibe
AURAVIBE_HOST=127.0.0.1
AURAVIBE_PORT=8000
AURAVIBE_CORS_ORIGINS=https://auravibe.yourdomain.com
```

## 3. Migrate SQLite & Run Service
```bash
uv run --directory /opt/auravibe_playbook/backend auravibe db migrate
uv run --directory /opt/auravibe_playbook/backend uvicorn src.main:app --host 127.0.0.1 --port 8000
```
Put Caddy or Nginx in front with TLS, and deploy `frontend/` separately on Vercel / Cloudflare Pages with `VITE_API_BASE_URL=https://api.yourdomain.com`.

Systemd unit and cron templates live in `scripts/deploy/`.
