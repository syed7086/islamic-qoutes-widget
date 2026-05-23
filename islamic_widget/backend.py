"""
backend.py — Headless Python backend for the Islamic Quotes Widget.

Runs without any GTK window. Handles:
  - Quote cycling (timer + signal file from extension click)
  - Wallpaper color sampling
  - Writing state.json for the GNOME extension to read

Run with:
    python3 -m islamic_widget.backend
"""

import os
import time
import signal
import threading
from pathlib import Path

from islamic_widget import config as cfg_mod
from islamic_widget.quotes import QuoteManager
from islamic_widget.colors import WallpaperSampler
from islamic_widget.theme  import derive_theme
from islamic_widget import state as state_mod

# Signal file written by extension on left-click
_SIGNAL_FILE = Path.home() / ".cache" / "islamic-widget" / "next.signal"


class Backend:

    def __init__(self):
        self._cfg     = cfg_mod.load()
        self._qm      = QuoteManager(shuffle=self._cfg["cycling"]["shuffle"])
        self._sampler = WallpaperSampler(n_colors=5)
        self._theme   = {}
        self._running = True
        self._signal_mtime = 0

        # Write initial state immediately
        self._write_state()

    # ── Public ────────────────────────────────────────────────────────

    def run(self):
        """Main loop — start sampler, timer thread, signal watcher."""
        print("[backend] Starting Islamic Quotes Widget backend...")
        print(f"[backend] State file: {state_mod.path()}")

        # Start wallpaper sampler
        self._sampler.on_change(self._on_palette)
        self._sampler.start()

        # Start quote cycling timer in a daemon thread
        timer = threading.Thread(target=self._cycle_loop, daemon=True)
        timer.start()

        # Signal watcher on main thread
        print("[backend] Running. Press Ctrl+C to stop.")
        try:
            while self._running:
                self._check_signal()
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n[backend] Stopped.")

    # ── Quote cycling ─────────────────────────────────────────────────

    def _cycle_loop(self):
        """Sleep for timer_seconds then advance quote, repeat."""
        interval = self._cfg["cycling"]["timer_seconds"]
        print(f"[backend] Auto-cycling every {interval}s")
        while self._running:
            time.sleep(interval)
            if self._running:
                self._qm.next()
                self._write_state()
                pos, total = self._qm.position()
                print(f"[backend] Auto-cycle → {pos} / {total}")

    def _check_signal(self):
        """Detect signal file written by extension (left-click)."""
        try:
            mtime = os.path.getmtime(_SIGNAL_FILE)
            if mtime != self._signal_mtime:
                self._signal_mtime = mtime
                self._qm.next()
                self._write_state()
                pos, total = self._qm.position()
                print(f"[backend] Click signal → {pos} / {total}")
        except (FileNotFoundError, OSError):
            pass

    # ── Wallpaper / theme ─────────────────────────────────────────────

    def _on_palette(self, palette: list):
        """Called by WallpaperSampler when wallpaper changes."""
        self._theme = derive_theme(palette)
        self._write_state()
        print(f"[backend] Theme updated: bg={self._theme['bg_color']}")

    # ── State ─────────────────────────────────────────────────────────

    def _write_state(self):
        q = self._qm.current()
        pos, total = self._qm.position()
        state_mod.write(q, self._theme, f"{pos} / {total}")


def main():
    # Handle SIGTERM gracefully (systemd / kill)
    backend = Backend()
    signal.signal(signal.SIGTERM, lambda *_: setattr(backend, '_running', False))
    backend.run()


if __name__ == "__main__":
    main()
