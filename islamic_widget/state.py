"""
state.py — Shared state file between Python backend and GNOME extension.

Python writes to:  ~/.cache/islamic-widget/state.json
Extension reads:   same file, polling every 3 seconds

State file schema:
{
    "arabic":       "...",
    "english":      "...",
    "source":       "...",
    "category":     "quran|hadith|scholar",
    "position":     "1 / 40",
    "bg_color":     "rgb(20, 25, 30)",
    "text_color":   "rgb(245, 245, 240)",
    "accent_color": "rgb(29, 158, 117)",
    "updated_at":   1234567890
}
"""

import json
import time
from pathlib import Path

_STATE_DIR  = Path.home() / ".cache" / "islamic-widget"
_STATE_FILE = _STATE_DIR / "state.json"


def write(quote: dict, theme: dict, position: str) -> None:
    """
    Write current quote + theme to the state file.
    Called by main.py whenever the quote or theme changes.
    """
    _STATE_DIR.mkdir(parents=True, exist_ok=True)

    def rgb(color: tuple) -> str:
        return f"rgb({color[0]}, {color[1]}, {color[2]})"

    state = {
        "arabic":       quote.get("arabic", ""),
        "english":      quote.get("english", ""),
        "source":       quote.get("source", ""),
        "category":     quote.get("category", "").capitalize(),
        "position":     position,
        "bg_color":     rgb(theme.get("bg_color",     (20, 25, 30))),
        "text_color":   rgb(theme.get("text_color",   (245, 245, 240))),
        "accent_color": rgb(theme.get("accent_color", (29, 158, 117))),
        "text_muted":   rgb(theme.get("text_muted",   (160, 155, 145))),
        "bg_opacity":   theme.get("bg_opacity", 0.88),
        "updated_at":   int(time.time()),
    }

    with open(_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def read() -> dict | None:
    """Read and return the current state, or None if file doesn't exist."""
    if not _STATE_FILE.exists():
        return None
    try:
        with open(_STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def path() -> str:
    """Return the state file path as a string (used by the extension)."""
    return str(_STATE_FILE)
