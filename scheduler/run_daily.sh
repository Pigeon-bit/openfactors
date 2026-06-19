#!/usr/bin/env bash
# Daily refresh wrapper. Resolves its own location so it works wherever the
# project lives. Called by launchd (macOS) or cron.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"

# Use a local virtualenv if one exists (recommended).
if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

# SEC requires a descriptive User-Agent. Override via your shell env if you like.
export WSF_SEC_UA="${WSF_SEC_UA:-WSF-Rankings research your-email@example.com}"

mkdir -p logs
echo "=== run $(date) ===" >> logs/cron.log
python3 run.py >> logs/cron.log 2>&1
echo "=== done $(date) ===" >> logs/cron.log
