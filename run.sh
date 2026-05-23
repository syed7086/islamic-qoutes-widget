#!/usr/bin/env bash
# Islamic Quotes Widget — launcher
# Python runs headless (no GTK window), GNOME extension handles display.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$HOME/.cache/islamic-widget/widget.log"
PID_FILE="$HOME/.cache/islamic-widget/widget.pid"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { echo -e "${GREEN}✔${NC}  $*"; }
warn() { echo -e "${YELLOW}⚠${NC}  $*"; }
err()  { echo -e "${RED}✘${NC}  $*"; }

case "${1}" in
    stop)
        if [ -f "$PID_FILE" ] && kill "$(cat "$PID_FILE")" 2>/dev/null; then
            ok "Widget stopped (PID $(cat "$PID_FILE"))"; rm -f "$PID_FILE"
        else
            warn "Widget not running."; rm -f "$PID_FILE"
        fi
        exit 0 ;;
    status)
        if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
            ok "Running (PID $(cat "$PID_FILE"))"
        else
            warn "Not running."
        fi
        exit 0 ;;
esac

if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    warn "Already running (PID $(cat "$PID_FILE")). Run 'bash run.sh stop' first."
    exit 0
fi

mkdir -p "$HOME/.cache/islamic-widget"

nohup env PYTHONPATH="$SCRIPT_DIR" python3 -m islamic_widget.backend \
    > "$LOG_FILE" 2>&1 &

echo $! > "$PID_FILE"
ok "Python backend started (PID $(cat "$PID_FILE"))"
ok "Log: $LOG_FILE"
echo ""
echo "  bash run.sh stop    — stop backend"
echo "  bash run.sh status  — check status"
echo "  tail -f $LOG_FILE   — live logs"
echo ""
echo "  Ensure extension is enabled:"
echo "    gnome-extensions enable islamic-widget@local"
echo ""
