#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Starting AuraVibe backend on http://127.0.0.1:8000 ..."
(cd "$ROOT_DIR/backend" && uv run fastapi dev) &
BACKEND_PID=$!

trap 'kill "$BACKEND_PID" 2>/dev/null || true' EXIT

echo "Starting AuraVibe frontend on http://127.0.0.1:5173 ..."
cd "$ROOT_DIR/frontend"
npm run dev
