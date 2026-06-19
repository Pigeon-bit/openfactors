#!/usr/bin/env bash
# Install the daily refresh as a macOS launchd agent (weekdays 17:30 local).
#   bash scheduler/install_macos.sh          # install + load
#   bash scheduler/install_macos.sh remove   # unload + delete
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LABEL="com.wsf.rankings"
DEST="$HOME/Library/LaunchAgents/$LABEL.plist"

if [ "${1:-}" = "remove" ]; then
  launchctl unload "$DEST" 2>/dev/null || true
  rm -f "$DEST"
  echo "Removed $LABEL"
  exit 0
fi

mkdir -p "$HOME/Library/LaunchAgents" "$DIR/logs"
sed "s|__DIR__|$DIR|g" "$DIR/scheduler/com.wsf.rankings.plist" > "$DEST"
chmod +x "$DIR/scheduler/run_daily.sh"

launchctl unload "$DEST" 2>/dev/null || true
launchctl load "$DEST"
echo "Installed and loaded $LABEL"
echo "  plist:  $DEST"
echo "  schedule: weekdays 17:30 local time"
echo "  run now to test:  launchctl start $LABEL"
echo "  logs:   $DIR/logs/"
