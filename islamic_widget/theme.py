"""
theme.py — Theme engine.

Chunk 5:
  - Takes dominant color palette from WallpaperSampler
  - Decides background color (dominant color at reduced opacity)
  - Decides text color (light or dark) based on luminance
  - Picks accent color (complementary or palette-derived)
  - Generates a GTK CSS override and applies it at runtime
  - Connects WallpaperSampler callbacks to IslamicWidget
"""

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from islamic_widget.main import IslamicWidget

from islamic_widget.colors import WallpaperSampler, luminance


# ---------------------------------------------------------------------------
# Color utilities
# ---------------------------------------------------------------------------

def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"


def _clamp(v: int, lo: int = 0, hi: int = 255) -> int:
    return max(lo, min(hi, v))


def _darken(r: int, g: int, b: int, factor: float = 0.6) -> tuple[int, int, int]:
    return (_clamp(int(r * factor)),
            _clamp(int(g * factor)),
            _clamp(int(b * factor)))


def _lighten(r: int, g: int, b: int, factor: float = 1.4) -> tuple[int, int, int]:
    return (_clamp(int(r * factor)),
            _clamp(int(g * factor)),
            _clamp(int(b * factor)))


def _mix(c1: tuple, c2: tuple, t: float = 0.5) -> tuple[int, int, int]:
    """Linear interpolation between two RGB colors. t=0 → c1, t=1 → c2."""
    return (
        _clamp(int(c1[0] * (1 - t) + c2[0] * t)),
        _clamp(int(c1[1] * (1 - t) + c2[1] * t)),
        _clamp(int(c1[2] * (1 - t) + c2[2] * t)),
    )


def derive_theme(palette: list[tuple[int, int, int]]) -> dict:
    """
    Given a color palette (most dominant first), return a theme dict:

      bg_color     — card background RGB (dominant color, darkened if light)
      bg_opacity   — float 0–1 for card background alpha
      text_color   — primary text RGB (high contrast vs bg)
      text_muted   — muted text RGB (source / counter labels)
      accent_color — accent bar RGB (green-ish or palette-derived)
      border_color — card border RGB
      is_dark_bg   — bool, True if bg is dark (text should be light)

    Falls back gracefully if palette is empty.
    """
    if not palette:
        return _fallback_theme()

    dominant = palette[0]
    r, g, b  = dominant
    lum      = luminance(r, g, b)

    # ── Background ────────────────────────────────────────────────────
    # We want the card to feel like it belongs to the wallpaper.
    # If the dominant color is light, darken it so text stays readable.
    if lum > 0.4:
        bg = _darken(r, g, b, factor=0.35)
        is_dark_bg = True
    elif lum > 0.15:
        bg = _darken(r, g, b, factor=0.55)
        is_dark_bg = True
    else:
        # Already dark — use as-is, maybe slightly lightened
        bg = _mix(dominant, (30, 30, 40), t=0.4)
        is_dark_bg = True   # dark bg → light text

    bg_lum = luminance(*bg)

    # ── Text ──────────────────────────────────────────────────────────
    if bg_lum < 0.18:
        text_color = (245, 245, 240)          # near-white
        text_muted = (180, 175, 165)
    else:
        text_color = (15, 12, 10)             # near-black
        text_muted = (60, 55, 50)
        is_dark_bg = False

    # ── Accent bar ────────────────────────────────────────────────────
    # Prefer a green-ish color to keep the Islamic aesthetic.
    # If the palette has a greenish color use it, else default teal.
    accent = _pick_accent(palette)

    # ── Border ────────────────────────────────────────────────────────
    if is_dark_bg:
        border = _lighten(*bg, factor=1.8)
        border = (_clamp(border[0]), _clamp(border[1]), _clamp(border[2]))
    else:
        border = _darken(*bg, factor=0.7)

    return {
        "bg_color":     bg,
        "bg_opacity":   0.88,
        "text_color":   text_color,
        "text_muted":   text_muted,
        "accent_color": accent,
        "border_color": border,
        "is_dark_bg":   is_dark_bg,
    }


def _pick_accent(palette: list[tuple[int, int, int]]) -> tuple[int, int, int]:
    """
    Pick an accent color from the palette that is greenish,
    or fall back to the default Islamic teal #1D9E75.
    """
    default_teal = (29, 158, 117)

    for r, g, b in palette:
        # Greenish: green channel dominant, reasonable saturation
        if g > r and g > b and g > 80 and (g - max(r, b)) > 30:
            # Boost saturation slightly
            return (_clamp(int(r * 0.8)), _clamp(int(g * 1.1)), _clamp(int(b * 0.9)))

    # No green in palette — blend default teal with dominant color slightly
    if palette:
        return _mix(default_teal, palette[0], t=0.2)

    return default_teal


def _fallback_theme() -> dict:
    return {
        "bg_color":     (15, 15, 20),
        "bg_opacity":   0.85,
        "text_color":   (245, 245, 240),
        "text_muted":   (160, 155, 145),
        "accent_color": (29, 158, 117),
        "border_color": (45, 45, 55),
        "is_dark_bg":   True,
    }


def build_css(theme: dict) -> str:
    """
    Generate a GTK CSS string from a theme dict.
    This is layered on top of widget.css at runtime.
    """
    br, bg, bb   = theme["bg_color"]
    op           = theme["bg_opacity"]
    tr, tg, tb   = theme["text_color"]
    mr, mg, mb   = theme["text_muted"]
    ar, ag, ab   = theme["accent_color"]
    bdr, bdg, bdb = theme["border_color"]

    return f"""
.card {{
    background-color: rgba({br}, {bg}, {bb}, {op});
    border: 1px solid rgba({bdr}, {bdg}, {bdb}, 0.35);
}}
.accent-bar {{
    background-color: rgb({ar}, {ag}, {ab});
}}
.arabic {{
    color: rgba({tr}, {tg}, {tb}, 0.95);
}}
.english {{
    color: rgba({tr}, {tg}, {tb}, 0.85);
}}
.source {{
    color: rgba({mr}, {mg}, {mb}, 0.80);
}}
.badge {{
    color: rgba({mr}, {mg}, {mb}, 0.70);
}}
.counter {{
    color: rgba({mr}, {mg}, {mb}, 0.55);
}}
.divider {{
    background-color: rgba({tr}, {tg}, {tb}, 0.12);
}}
"""


# ---------------------------------------------------------------------------
# ThemeEngine — connects sampler → widget
# ---------------------------------------------------------------------------

class ThemeEngine:
    """
    Connects WallpaperSampler to IslamicWidget.
    Applies wallpaper-derived colors to the widget via GTK CSS.

    Usage:
        engine = ThemeEngine(widget, cfg)
        engine.start()   # begins sampling + watching
    """

    def __init__(self, widget: "IslamicWidget", cfg: dict):
        self._widget  = widget
        self._cfg     = cfg
        self._sampler = WallpaperSampler(n_colors=5)
        self._provider = None   # current Gtk.CssProvider

    def start(self) -> None:
        self._sampler.on_change(self._on_palette)
        self._sampler.start()

    def _on_palette(self, palette: list) -> None:
        """Called by WallpaperSampler (background thread) — schedule GTK work on main thread."""
        from gi.repository import GLib
        GLib.idle_add(self._apply_palette, palette)

    def _apply_palette(self, palette: list) -> bool:
        """Apply the new palette to the widget. Must run on the GTK main thread."""
        try:
            import gi
            gi.require_version("Gtk", "4.0")
            gi.require_version("Gdk", "4.0")
            from gi.repository import Gtk, Gdk

            theme = derive_theme(palette)
            css   = build_css(theme)

            # Remove old dynamic provider if present
            if self._provider is not None:
                Gtk.StyleContext.remove_provider_for_display(
                    Gdk.Display.get_default(),
                    self._provider,
                )

            # Install new provider at higher priority than the base stylesheet
            self._provider = Gtk.CssProvider()
            self._provider.load_from_data(css.encode())
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                self._provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
            )

            print(f"[theme] Applied palette: bg={theme['bg_color']} accent={theme['accent_color']}")

        except Exception as e:
            print(f"[theme] Failed to apply theme: {e}")

        return False   # GLib.idle_add callback — don't repeat