#!/usr/bin/env bash
# Islamic Quotes Widget — launcher
# Runs the widget as a background process, logging to ~/.cache/islamic-widget.log

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$HOME/.cache/islamic-widget.log"
PID_FILE="$HOME/.cache/islamic-widget.pid"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { echo -e "${GREEN}✔${NC}  $*"; }
warn() { echo -e "${YELLOW}⚠${NC}  $*"; }
err()  { echo -e "${RED}✘${NC}  $*"; }

# ── Stop command ──────────────────────────────────────────────────────────────
if [ "${1}" = "stop" ]; then
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if kill "$PID" 2>/dev/null; then
            ok "Widget stopped (PID $PID)"
            rm -f "$PID_FILE"
        else
            warn "Process $PID not found — already stopped?"
            rm -f "$PID_FILE"
        fi
    else
        warn "No PID file found — widget may not be running."
    fi
    exit 0
fi

# ── Status command ─────────────────────────────────────────────────────────────
if [ "${1}" = "status" ]; then
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        ok "Widget is running (PID $(cat "$PID_FILE"))"
    else
        warn "Widget is not running."
    fi
    exit 0
fi

# ── Already running? ──────────────────────────────────────────────────────────
if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    warn "Widget is already running (PID $(cat "$PID_FILE"))."
    warn "Run 'bash run.sh stop' to stop it first."
    exit 0
fi

# ── Dependency checks ─────────────────────────────────────────────────────────
if ! python3 -c "import gi; gi.require_version('Gtk','4.0'); from gi.repository import Gtk" 2>/dev/null; then
    err "GTK4 Python bindings not found."
    err "Ubuntu: sudo apt install python3-gi gir1.2-gtk-4.0"
    exit 1
fi

# ── Launch in background ──────────────────────────────────────────────────────
mkdir -p "$(dirname "$LOG_FILE")"

nohup env PYTHONPATH="$SCRIPT_DIR" python3 -m islamic_widget.main \
    > "$LOG_FILE" 2>&1 &

echo $! > "$PID_FILE"

ok "Widget started in background (PID $(cat "$PID_FILE"))"
ok "Log: $LOG_FILE"
echo ""
echo "  Commands:"
echo "    bash run.sh stop     — stop the widget"
echo "    bash run.sh status   — check if running"
echo "    tail -f $LOG_FILE    — watch live logs"
echo ""
