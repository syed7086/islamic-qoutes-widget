"""
main.py — GTK4 application entry point and widget window.

Chunk 3: cycling logic
  - QuoteManager connected to the window
  - GLib timer auto-cycles every N seconds (from config)
  - Click advances to next quote immediately
  - Counter label shows position e.g. "3 / 40"
  - Smooth label update (no flicker)
"""

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib

from pathlib import Path
from islamic_widget import config as cfg_mod
from islamic_widget.quotes import QuoteManager
from islamic_widget.theme import ThemeEngine
from islamic_widget.position import WidgetContextMenu

# Paths
_ASSETS_DIR = Path(__file__).parent.parent / "assets"
_CSS_FILE   = _ASSETS_DIR / "widget.css"


# ---------------------------------------------------------------------------
# Main widget window
# ---------------------------------------------------------------------------

class IslamicWidget(Gtk.ApplicationWindow):

    def __init__(self, app, cfg: dict):
        super().__init__(application=app)
        self._cfg     = cfg
        self._timer   = None

        width  = cfg["appearance"]["width"]
        margin = cfg["position"]["margin_right"]

        # ── Quote manager ─────────────────────────────────────────────
        self._qm = QuoteManager(shuffle=cfg["cycling"]["shuffle"])

        # ── Window chrome ─────────────────────────────────────────────
        self.set_title("Islamic Quotes")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(width, -1)

        # ── Load CSS ──────────────────────────────────────────────────
        self._load_css()

        # ── Build UI ──────────────────────────────────────────────────
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.add_css_class("card")
        self.set_child(root)

        # Accent bar
        accent = Gtk.Box()
        accent.add_css_class("accent-bar")
        accent.set_size_request(-1, 4)
        root.append(accent)

        # Content
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.add_css_class("content")
        root.append(content)

        # Arabic
        self._arabic = Gtk.Label()
        self._arabic.add_css_class("arabic")
        self._arabic.set_wrap(True)
        self._arabic.set_justify(Gtk.Justification.CENTER)
        self._arabic.set_direction(Gtk.TextDirection.RTL)
        content.append(self._arabic)

        # Divider
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.add_css_class("divider")
        content.append(sep)

        # English
        self._english = Gtk.Label()
        self._english.add_css_class("english")
        self._english.set_wrap(True)
        self._english.set_justify(Gtk.Justification.CENTER)
        content.append(self._english)

        # Source
        self._source = Gtk.Label()
        self._source.add_css_class("source")
        self._source.set_halign(Gtk.Align.CENTER)
        content.append(self._source)

        # Footer row: category badge + counter
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        footer.add_css_class("footer")
        content.append(footer)

        self._badge = Gtk.Label()
        self._badge.add_css_class("badge")
        self._badge.set_halign(Gtk.Align.START)
        self._badge.set_hexpand(True)
        footer.append(self._badge)

        self._counter = Gtk.Label()
        self._counter.add_css_class("counter")
        self._counter.set_halign(Gtk.Align.END)
        footer.append(self._counter)

        # ── Show first quote ──────────────────────────────────────────
        self._show_current()

        # ── Click to next ─────────────────────────────────────────────
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_click)
        self.add_controller(click)

        # ── Position + timer after realize ────────────────────────────
        self._margin = margin
        self._width  = width
        self.connect("realize", self._on_realize)

    # ── Quote display ─────────────────────────────────────────────────

    def _show_current(self):
        """Push the current quote from QuoteManager into the labels."""
        q = self._qm.current()
        self._arabic.set_label(q["arabic"])
        self._english.set_label(q["english"])
        self._source.set_label(q["source"])

        # Badge: capitalise category name
        self._badge.set_label(q["category"].capitalize())

        # Counter: "3 / 40"
        pos, total = self._qm.position()
        self._counter.set_label(f"{pos} / {total}")

    def set_quote(self, arabic: str, english: str, source: str) -> None:
        """Public API — direct label update (used by ThemeEngine tests)."""
        self._arabic.set_label(arabic)
        self._english.set_label(english)
        self._source.set_label(source)

    def update_theme(self, bg_rgba: str, text_rgba: str) -> None:
        """Stub — implemented in Chunk 5."""
        pass

    # ── Cycling ───────────────────────────────────────────────────────

    def _start_timer(self):
        interval_ms = self._cfg["cycling"]["timer_seconds"] * 1000
        self._timer = GLib.timeout_add(interval_ms, self._on_timer)
        print(f"[widget] Timer started — cycling every {self._cfg['cycling']['timer_seconds']}s")

    def _reset_timer(self):
        """Restart the timer from zero (called on manual click)."""
        if self._timer is not None:
            GLib.source_remove(self._timer)
        self._start_timer()

    def _on_timer(self) -> bool:
        """Called by GLib every N seconds. Returns True to keep repeating."""
        self._qm.next()
        self._show_current()
        print(f"[widget] Auto-cycle → {self._qm.position()[0]} / {self._qm.total()}")
        return GLib.SOURCE_CONTINUE

    def _on_click(self, gesture, n_press, x, y):
        """Manual skip — advance quote and reset the timer."""
        self._qm.next()
        self._show_current()
        self._reset_timer()
        print(f"[widget] Click → {self._qm.position()[0]} / {self._qm.total()}")

    # ── Positioning ───────────────────────────────────────────────────

    def _on_realize(self, *_):
        GLib.idle_add(self._position_window)
        GLib.idle_add(self._start_timer)

    def _position_window(self):
        anchor = self._cfg["position"]["anchor"]

        if self._try_layer_shell(anchor):
            return GLib.SOURCE_REMOVE

        display  = Gdk.Display.get_default()
        monitors = display.get_monitors()
        if not monitors:
            return GLib.SOURCE_REMOVE

        geo = monitors[0].get_geometry()
        x, y = self._anchor_to_coords(anchor, geo, self._width, self._margin)

        native  = self.get_native()
        surface = native.get_surface() if native else None
        if surface and hasattr(surface, "move"):
            surface.move(x, y)

        return GLib.SOURCE_REMOVE

    def _anchor_to_coords(self, anchor, geo, width, margin):
        positions = {
            "top-left":      (geo.x + margin,                       geo.y + margin),
            "top-center":    (geo.x + (geo.width - width) // 2,     geo.y + margin),
            "top-right":     (geo.x + geo.width - width - margin,   geo.y + margin),
            "middle-left":   (geo.x + margin,                       geo.y + (geo.height - 160) // 2),
            "middle-right":  (geo.x + geo.width - width - margin,   geo.y + (geo.height - 160) // 2),
            "bottom-left":   (geo.x + margin,                       geo.y + geo.height - 160 - margin),
            "bottom-center": (geo.x + (geo.width - width) // 2,     geo.y + geo.height - 160 - margin),
            "bottom-right":  (geo.x + geo.width - width - margin,   geo.y + geo.height - 160 - margin),
        }
        return positions.get(anchor, positions["top-right"])

    def _try_layer_shell(self, anchor: str) -> bool:
        try:
            import ctypes
            lib = ctypes.CDLL("libgtk4-layer-shell.so.0")

            ANCHOR_TOP, ANCHOR_BOT, ANCHOR_LEFT, ANCHOR_RIGHT = 1, 2, 4, 8

            edge_map = {
                "top-left":      (ANCHOR_TOP | ANCHOR_LEFT,  self._margin, self._margin, 0, 0),
                "top-center":    (ANCHOR_TOP,                 0,            self._margin, 0, 0),
                "top-right":     (ANCHOR_TOP | ANCHOR_RIGHT, 0,            self._margin, self._margin, 0),
                "middle-left":   (ANCHOR_LEFT,                self._margin, 0,            0, 0),
                "middle-right":  (ANCHOR_RIGHT,               0,            0,            self._margin, 0),
                "bottom-left":   (ANCHOR_BOT | ANCHOR_LEFT,  self._margin, 0,            0, self._margin),
                "bottom-center": (ANCHOR_BOT,                 0,            0,            0, self._margin),
                "bottom-right":  (ANCHOR_BOT | ANCHOR_RIGHT, 0,            0,            self._margin, self._margin),
            }

            anchors, ml, mt, mr, mb = edge_map.get(anchor, edge_map["top-right"])
            win_ptr = hash(self)

            lib.gtk_layer_init_for_window(win_ptr)
            lib.gtk_layer_set_layer(win_ptr, 2)
            lib.gtk_layer_set_namespace(win_ptr, b"islamic-widget")

            for edge_bit in [ANCHOR_TOP, ANCHOR_BOT, ANCHOR_LEFT, ANCHOR_RIGHT]:
                lib.gtk_layer_set_anchor(win_ptr, edge_bit, bool(anchors & edge_bit))

            lib.gtk_layer_set_margin(win_ptr, ANCHOR_TOP,   mt)
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_RIGHT, mr)
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_BOT,   mb)
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_LEFT,  ml)
            lib.gtk_layer_set_keyboard_mode(win_ptr, 0)

            print(f"[widget] gtk4-layer-shell: anchor={anchor}")
            return True

        except OSError:
            print(
                "[widget] gtk4-layer-shell not found — falling back to surface.move().\n"
                "         Ubuntu/Debian: sudo apt install libgtk4-layer-shell\n"
                "         Fedora:        sudo dnf install gtk4-layer-shell"
            )
            return False

    # ── CSS ───────────────────────────────────────────────────────────

    def _load_css(self):
        provider = Gtk.CssProvider()
        if _CSS_FILE.exists():
            provider.load_from_path(str(_CSS_FILE))
        else:
            provider.load_from_data(self._fallback_css().encode())
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _fallback_css(self) -> str:
        return (
            ".card{background-color:rgba(15,15,20,0.82);border-radius:12px;"
            "border:1px solid rgba(255,255,255,0.10);}"
            ".accent-bar{background-color:#1D9E75;border-radius:12px 12px 0 0;}"
            ".content{padding:14px 18px 16px 18px;}"
            ".arabic{font-size:22px;color:rgba(255,255,255,0.95);"
            "font-family:'Noto Naskh Arabic','Amiri',serif;}"
            ".divider{margin:4px 0;background-color:rgba(255,255,255,0.12);}"
            ".english{font-size:13px;color:rgba(255,255,255,0.88);font-style:italic;}"
            ".source{font-size:11px;color:rgba(255,255,255,0.50);}"
            ".footer{margin-top:6px;}"
            ".badge{font-size:10px;color:rgba(255,255,255,0.40);}"
            ".counter{font-size:10px;color:rgba(255,255,255,0.30);}"
        )


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

class WidgetApp(Gtk.Application):

    def __init__(self):
        super().__init__(application_id="io.github.islamic-widget")
        self._cfg = cfg_mod.load()

    def do_activate(self):
        win = IslamicWidget(self, self._cfg)
        self._engine = ThemeEngine(win, self._cfg)
        self._engine.start()
        self._menu = WidgetContextMenu(win, self._cfg)
        win.present()


def main():
    app = WidgetApp()
    app.run(None)


if __name__ == "__main__":
    main()