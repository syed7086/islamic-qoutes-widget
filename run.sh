#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Islamic Quotes Widget — setup & run helper
# ─────────────────────────────────────────────────────────────────────────────
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ── Colour output ─────────────────────────────────────────────────────────────
GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { echo -e "${GREEN}✔${NC}  $*"; }
warn() { echo -e "${YELLOW}⚠${NC}  $*"; }
err()  { echo -e "${RED}✘${NC}  $*"; }

echo ""
echo "  Islamic Quotes Widget — Chunk 1 setup"
echo "  ──────────────────────────────────────"
echo ""

# ── 1. Python ─────────────────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    err "python3 not found. Install it first."
    exit 1
fi
ok "Python 3 found: $(python3 --version)"

# ── 2. PyGObject / GTK4 ───────────────────────────────────────────────────────
if python3 -c "import gi; gi.require_version('Gtk','4.0'); from gi.repository import Gtk" 2>/dev/null; then
    ok "GTK4 Python bindings found"
else
    warn "GTK4 Python bindings not found. Attempting install..."
    if command -v apt &>/dev/null; then
        sudo apt install -y python3-gi python3-gi-cairo gir1.2-gtk-4.0
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3-gobject gtk4
    elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm python-gobject gtk4
    else
        err "Could not detect package manager. Install python3-gi and gtk4 manually."
        exit 1
    fi
fi

# ── 3. Optional: Arabic font ──────────────────────────────────────────────────
if fc-list 2>/dev/null | grep -qi "noto naskh arabic\|amiri"; then
    ok "Arabic font found"
else
    warn "Arabic font not found — text will fall back to system serif."
    warn "For best rendering, install: sudo apt install fonts-noto-core"
fi

# ── 4. Optional: gtk4-layer-shell (Wayland precise positioning) ───────────────
if ldconfig -p 2>/dev/null | grep -q libgtk4-layer-shell; then
    ok "gtk4-layer-shell found (Wayland precise positioning enabled)"
else
    warn "gtk4-layer-shell not found."
    warn "Widget will still appear in top-right but via compositor heuristics."
    warn "To install:  sudo apt install libgtk4-layer-shell   (Ubuntu/Debian)"
    warn "             sudo dnf install gtk4-layer-shell       (Fedora)"
fi

echo ""
echo "  Starting widget..."
echo ""

python3 main.py
