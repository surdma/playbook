#!/usr/bin/env bash
# Collect + score only. Does not draft text and does not post.
set -euo pipefail
MODE="${1:-on-demand}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PLAY="$(cd "$(dirname "$0")" && pwd)"
cd "$PLAY"
DATE="$(TZ=Africa/Lagos date +%F)"
OUTDIR="${ROOT}"
mkdir -p "$OUTDIR"
python3 extract_used_ids.py "$OUTDIR" "${ROOT}/../thebuzter" -o /tmp/used_ids_${DATE}.txt || python3 extract_used_ids.py "$OUTDIR" -o /tmp/used_ids_${DATE}.txt
if [[ -n "${X_BEARER_TOKEN:-}" ]]; then
  python3 collect_candidates_api.py --section all --hours 1.5 --accounts seed_accounts.json --out /tmp/candidates_${DATE}.json
else
  python3 collect_candidates_playwright.py --home --out /tmp/candidates_${DATE}.json
fi
WEEKEND_FLAG=""
DOW="$(TZ=Africa/Lagos date +%u)"
if [[ "$DOW" -ge 6 ]]; then WEEKEND_FLAG="--weekend"; fi
python3 score_candidates.py /tmp/candidates_${DATE}.json --used-ids /tmp/used_ids_${DATE}.txt $WEEKEND_FLAG --out /tmp/scored_${DATE}.json
echo "Scored candidates: /tmp/scored_${DATE}.json"
echo "Mode: $MODE"
echo "Next: paste SYSTEM_PROMPT.md + USER_PROMPT.md into your coding agent along with the scored JSON and today's used IDs. Do not post."
