"""
position.py — Position picker UI.

Chunk 6:
  - 9-point grid UI (3x3) showing all anchor positions
  - Current position highlighted
  - Clicking a cell updates config and repositions the widget live
  - Settings saved to ~/.config/islamic-widget/config.json on change
  - Opened via right-click context menu on the widget
"""

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from islamic_widget.main import IslamicWidget

from islamic_widget import config as cfg_mod


# Ordered list matching the 3x3 grid left→right, top→bottom
# (defined before any GTK import so tests can import without a display)
_ANCHORS = [
    "top-left",    "top-center",    "top-right",
    "middle-left", "middle-center", "middle-right",
    "bottom-left", "bottom-center", "bottom-right",
]

_LABELS = {
    "top-left":      "↖", "top-center":    "↑", "top-right":    "↗",
    "middle-left":   "←", "middle-center": "·", "middle-right": "→",
    "bottom-left":   "↙", "bottom-center": "↓", "bottom-right": "↘",
}


# ---------------------------------------------------------------------------
# Position picker dialog
# ---------------------------------------------------------------------------

def _ensure_gtk():
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    from gi.repository import Gtk, Gdk, GLib
    return Gtk, Gdk, GLib


# Import GTK at module level only when a display is available
try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    from gi.repository import Gtk, Gdk, GLib
    _GTK_AVAILABLE = True
except (ValueError, ImportError):
    _GTK_AVAILABLE = False
    # Create dummy base class so the class definition doesn't fail
    class _DummyWindow:
        pass
    class Gtk:
        Window = _DummyWindow
    class Gdk:
        pass
    class GLib:
        pass


class PositionPicker(Gtk.Window):
    """
    Small floating window with a 3x3 grid of position buttons.
    The currently active anchor is highlighted in teal.
    """

    def __init__(self, widget: "IslamicWidget", cfg: dict):
        super().__init__()
        self._widget = widget
        self._cfg    = cfg

        self.set_title("Widget Position")
        self.set_decorated(True)
        self.set_resizable(False)
        self.set_default_size(200, 200)

        # ── CSS ───────────────────────────────────────────────────────
        css = Gtk.CssProvider()
        css.load_from_data(self._css().encode())
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2,
        )

        # ── Layout ────────────────────────────────────────────────────
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer.add_css_class("picker-outer")
        self.set_child(outer)

        title = Gtk.Label(label="Choose position")
        title.add_css_class("picker-title")
        title.set_margin_top(12)
        title.set_margin_bottom(8)
        outer.append(title)

        grid = Gtk.Grid()
        grid.add_css_class("picker-grid")
        grid.set_row_spacing(6)
        grid.set_column_spacing(6)
        grid.set_margin_start(16)
        grid.set_margin_end(16)
        grid.set_margin_bottom(16)
        outer.append(grid)

        current = cfg["position"]["anchor"]
        self._buttons = {}

        for i, anchor in enumerate(_ANCHORS):
            row = i // 3
            col = i  % 3

            btn = Gtk.Button(label=_LABELS[anchor])
            btn.add_css_class("picker-btn")
            if anchor == current:
                btn.add_css_class("picker-btn-active")
            btn.set_size_request(52, 52)
            btn.connect("clicked", self._on_pick, anchor)
            grid.attach(btn, col, row, 1, 1)
            self._buttons[anchor] = btn

        # Close button
        close_btn = Gtk.Button(label="Close")
        close_btn.add_css_class("picker-close")
        close_btn.set_margin_start(16)
        close_btn.set_margin_end(16)
        close_btn.set_margin_bottom(12)
        close_btn.connect("clicked", lambda _: self.close())
        outer.append(close_btn)

    # ── Interaction ───────────────────────────────────────────────────

    def _on_pick(self, btn, anchor: str) -> None:
        """User clicked a position cell — update config and reposition."""
        old_anchor = self._cfg["position"]["anchor"]

        if anchor == old_anchor:
            return   # nothing to do

        # Update active button styling
        self._buttons[old_anchor].remove_css_class("picker-btn-active")
        self._buttons[anchor].add_css_class("picker-btn-active")

        # Update config in memory and persist to disk
        self._cfg["position"]["anchor"] = anchor
        cfg_mod.save(self._cfg)

        # Reposition the widget live
        GLib.idle_add(self._widget._position_window)

        print(f"[position] Anchor changed: {old_anchor} → {anchor}")

    # ── CSS ───────────────────────────────────────────────────────────

    def _css(self) -> str:
        return """
        .picker-outer {
            background-color: rgba(18, 18, 24, 0.97);
        }
        .picker-title {
            font-size: 12px;
            color: rgba(255, 255, 255, 0.60);
        }
        .picker-btn {
            font-size: 20px;
            color: rgba(255, 255, 255, 0.55);
            background-color: rgba(255, 255, 255, 0.06);
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.10);
            padding: 0;
        }
        .picker-btn:hover {
            background-color: rgba(29, 158, 117, 0.25);
            color: rgba(255, 255, 255, 0.90);
        }
        .picker-btn-active {
            background-color: rgba(29, 158, 117, 0.55);
            color: white;
            border: 1px solid rgba(29, 158, 117, 0.80);
        }
        .picker-close {
            font-size: 12px;
            color: rgba(255, 255, 255, 0.50);
            background-color: rgba(255, 255, 255, 0.06);
            border-radius: 6px;
            border: 1px solid rgba(255, 255, 255, 0.08);
        }
        .picker-close:hover {
            background-color: rgba(255, 255, 255, 0.12);
            color: rgba(255, 255, 255, 0.85);
        }
        """


# ---------------------------------------------------------------------------
# Context menu (right-click on widget)
# ---------------------------------------------------------------------------

class WidgetContextMenu:
    """
    Attaches a right-click popover menu to the widget window.
    Menu items: Change Position, Quit.
    """

    def __init__(self, widget: "IslamicWidget", cfg: dict):
        self._widget = widget
        self._cfg    = cfg
        self._picker = None

        # Right-click gesture
        gesture = Gtk.GestureClick()
        gesture.set_button(3)   # right mouse button
        gesture.connect("pressed", self._on_right_click)
        widget.add_controller(gesture)

    def _on_right_click(self, gesture, n_press, x, y) -> None:
        menu = Gtk.Popover()
        menu.set_parent(self._widget)
        menu.set_has_arrow(False)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(4)
        box.set_margin_end(4)
        menu.set_child(box)

        # Change position
        pos_btn = Gtk.Button(label="⚙  Change Position")
        pos_btn.add_css_class("menu-item")
        pos_btn.connect("clicked", self._open_picker, menu)
        box.append(pos_btn)

        # Separator
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        box.append(sep)

        # Quit
        quit_btn = Gtk.Button(label="✕  Quit")
        quit_btn.add_css_class("menu-item")
        quit_btn.connect("clicked", lambda _: self._widget.get_application().quit())
        box.append(quit_btn)

        # Style the menu
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            .menu-item {
                font-size: 13px;
                color: rgba(255,255,255,0.80);
                background: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
            }
            .menu-item:hover {
                background-color: rgba(29,158,117,0.30);
                color: white;
            }
        """)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 3,
        )

        # Position popover near cursor
        rect = Gdk.Rectangle()
        rect.x = int(x); rect.y = int(y)
        rect.width = 1;  rect.height = 1
        menu.set_pointing_to(rect)
        menu.popup()

    def _open_picker(self, btn, menu: Gtk.Popover) -> None:
        menu.popdown()
        if self._picker is None or not self._picker.get_visible():
            self._picker = PositionPicker(self._widget, self._cfg)
            self._picker.present()