"""
main.py — GTK4 application entry point and widget window.

Chunk 1: skeleton window
  - Borderless, always-on-top overlay
  - Top-right corner positioning (X11 + Wayland via gtk4-layer-shell)
  - Placeholder quote displayed
  - Click handler stub (wired to QuoteManager in Chunk 3)
  - CSS loaded from assets/widget.css
"""

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib

from pathlib import Path
from islamic_widget import config as cfg_mod

# Paths
_ASSETS_DIR = Path(__file__).parent.parent / "assets"
_CSS_FILE   = _ASSETS_DIR / "widget.css"

# Placeholder — replaced by QuoteManager in Chunk 3
_PLACEHOLDER = {
    "arabic":  "إِنَّ مَعَ الْعُسْرِ يُسْرًا",
    "english": "Indeed, with hardship comes ease.",
    "source":  "Quran 94:6",
}


# ---------------------------------------------------------------------------
# Main widget window
# ---------------------------------------------------------------------------

class IslamicWidget(Gtk.ApplicationWindow):

    def __init__(self, app, cfg: dict):
        super().__init__(application=app)
        self._cfg = cfg

        width   = cfg["appearance"]["width"]
        margin  = cfg["position"]["margin_right"]  # reused for all edges in ch.1

        # ── Window chrome ─────────────────────────────────────────────
        self.set_title("Islamic Quotes")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(width, -1)
        # keep_above handled via layer-shell

        # ── Load CSS from file ────────────────────────────────────────
        self._load_css()

        # ── Build UI ──────────────────────────────────────────────────
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.add_css_class("card")
        self.set_child(root)

        accent = Gtk.Box()
        accent.add_css_class("accent-bar")
        accent.set_size_request(-1, 4)
        root.append(accent)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.add_css_class("content")
        root.append(content)

        self.arabic_label = Gtk.Label(label=_PLACEHOLDER["arabic"])
        self.arabic_label.add_css_class("arabic")
        self.arabic_label.set_wrap(True)
        self.arabic_label.set_justify(Gtk.Justification.CENTER)
        self.arabic_label.set_direction(Gtk.TextDirection.RTL)
        content.append(self.arabic_label)

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.add_css_class("divider")
        content.append(sep)

        self.english_label = Gtk.Label(label=_PLACEHOLDER["english"])
        self.english_label.add_css_class("english")
        self.english_label.set_wrap(True)
        self.english_label.set_justify(Gtk.Justification.CENTER)
        content.append(self.english_label)

        self.source_label = Gtk.Label(label=_PLACEHOLDER["source"])
        self.source_label.add_css_class("source")
        self.source_label.set_halign(Gtk.Align.CENTER)
        content.append(self.source_label)

        # ── Click to next ─────────────────────────────────────────────
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_click)
        self.add_controller(click)

        # ── Position after realize ────────────────────────────────────
        self._margin = margin
        self._width  = width
        self.connect("realize", self._on_realize)

    # ── Public API (used by QuoteManager in Chunk 3) ──────────────────

    def set_quote(self, arabic: str, english: str, source: str) -> None:
        """Update displayed quote. Called by QuoteManager."""
        self.arabic_label.set_label(arabic)
        self.english_label.set_label(english)
        self.source_label.set_label(source)

    def update_theme(self, bg_rgba: str, text_rgba: str) -> None:
        """Apply wallpaper-derived colors. Called by ThemeEngine in Chunk 5."""
        # Re-generates CSS with new colors; implemented fully in Chunk 5.
        pass

    # ── Positioning ───────────────────────────────────────────────────

    def _on_realize(self, *_):
        GLib.idle_add(self._position_window)

    def _position_window(self):
        anchor = self._cfg["position"]["anchor"]

        # Try Wayland layer-shell first (precise, flicker-free)
        if self._try_layer_shell(anchor):
            return GLib.SOURCE_REMOVE

        # X11 / Wayland fallback via surface.move()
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

    def _anchor_to_coords(self, anchor: str, geo, width: int, margin: int):
        """Convert anchor string to (x, y) pixel coordinates."""
        positions = {
            "top-left":      (geo.x + margin,
                              geo.y + margin),
            "top-center":    (geo.x + (geo.width - width) // 2,
                              geo.y + margin),
            "top-right":     (geo.x + geo.width - width - margin,
                              geo.y + margin),
            "middle-left":   (geo.x + margin,
                              geo.y + (geo.height - 160) // 2),
            "middle-right":  (geo.x + geo.width - width - margin,
                              geo.y + (geo.height - 160) // 2),
            "bottom-left":   (geo.x + margin,
                              geo.y + geo.height - 160 - margin),
            "bottom-center": (geo.x + (geo.width - width) // 2,
                              geo.y + geo.height - 160 - margin),
            "bottom-right":  (geo.x + geo.width - width - margin,
                              geo.y + geo.height - 160 - margin),
        }
        return positions.get(anchor, positions["top-right"])

    def _try_layer_shell(self, anchor: str) -> bool:
        """
        Use gtk4-layer-shell for exact Wayland positioning.
        Returns True if successful, False if library not available.
        """
        try:
            import ctypes
            lib = ctypes.CDLL("libgtk4-layer-shell.so.0")

            # Layer constants: 0=background, 1=bottom, 2=top, 3=overlay
            LAYER_TOP = 2

            # Anchor edge flags (bitfield): 1=top, 2=bottom, 4=left, 8=right
            ANCHOR_TOP   = 1
            ANCHOR_RIGHT = 8
            ANCHOR_BOT   = 2
            ANCHOR_LEFT  = 4

            edge_map = {
                "top-left":      (ANCHOR_TOP | ANCHOR_LEFT,  self._margin, self._margin, 0, 0),
                "top-center":    (ANCHOR_TOP,                 0,           self._margin, 0, 0),
                "top-right":     (ANCHOR_TOP | ANCHOR_RIGHT, 0,           self._margin, self._margin, 0),
                "middle-left":   (ANCHOR_LEFT,                self._margin, 0,          0, 0),
                "middle-right":  (ANCHOR_RIGHT,               0,           0,           self._margin, 0),
                "bottom-left":   (ANCHOR_BOT | ANCHOR_LEFT,  self._margin, 0,           0, self._margin),
                "bottom-center": (ANCHOR_BOT,                 0,           0,           0, self._margin),
                "bottom-right":  (ANCHOR_BOT | ANCHOR_RIGHT, 0,           0,           self._margin, self._margin),
            }

            anchors, ml, mt, mr, mb = edge_map.get(anchor, edge_map["top-right"])

            win_ptr = hash(self)

            lib.gtk_layer_init_for_window(win_ptr)
            lib.gtk_layer_set_layer(win_ptr, LAYER_TOP)
            lib.gtk_layer_set_namespace(win_ptr, b"islamic-widget")

            # Set anchors
            for edge_bit in [ANCHOR_TOP, ANCHOR_BOT, ANCHOR_LEFT, ANCHOR_RIGHT]:
                lib.gtk_layer_set_anchor(win_ptr, edge_bit, bool(anchors & edge_bit))

            # Set margins: top, right, bottom, left
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_TOP,   mt)
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_RIGHT, mr)
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_BOT,   mb)
            lib.gtk_layer_set_margin(win_ptr, ANCHOR_LEFT,  ml)

            lib.gtk_layer_set_keyboard_mode(win_ptr, 0)  # NONE

            print(f"[widget] gtk4-layer-shell: anchor={anchor}")
            return True

        except OSError:
            print(
                "[widget] gtk4-layer-shell not found — falling back to surface.move().\n"
                "         For precise Wayland positioning:\n"
                "           Ubuntu/Debian: sudo apt install libgtk4-layer-shell\n"
                "           Fedora:        sudo dnf install gtk4-layer-shell"
            )
            return False

    # ── Interaction ───────────────────────────────────────────────────

    def _on_click(self, gesture, n_press, x, y):
        """Stub — QuoteManager.next_quote() connected here in Chunk 3."""
        print("[widget] click — next quote (Chunk 3)")

    # ── CSS ───────────────────────────────────────────────────────────

    def _load_css(self):
        provider = Gtk.CssProvider()
        if _CSS_FILE.exists():
            provider.load_from_path(str(_CSS_FILE))
        else:
            # Fallback inline CSS so the app doesn't crash without assets/
            provider.load_from_data(self._fallback_css().encode())

        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _fallback_css(self) -> str:
        return (
            ".card { background-color: rgba(15,15,20,0.82);"
            "        border-radius: 12px;"
            "        border: 1px solid rgba(255,255,255,0.10); }"
            ".accent-bar { background-color: #1D9E75;"
            "              border-radius: 12px 12px 0 0; }"
            ".content { padding: 14px 18px 16px 18px; }"
            ".arabic  { font-size: 22px; color: rgba(255,255,255,0.95);"
            "           font-family: 'Noto Naskh Arabic','Amiri',serif;"
            "           direction: rtl; }"
            ".divider { margin: 4px 0; background-color: rgba(255,255,255,0.12); }"
            ".english { font-size: 13px; color: rgba(255,255,255,0.88);"
            "           font-style: italic; }"
            ".source  { font-size: 11px; color: rgba(255,255,255,0.50); }"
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
        win.present()


def main():
    app = WidgetApp()
    app.run(None)


if __name__ == "__main__":
    main()
