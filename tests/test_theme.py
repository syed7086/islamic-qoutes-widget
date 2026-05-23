"""
Tests for ThemeEngine color derivation and CSS generation.
No GTK required — pure logic tests.
Run with: python3 -m pytest tests/test_theme.py -v
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from islamic_widget.theme import derive_theme, build_css, _pick_accent, _fallback_theme
from islamic_widget.colors import luminance


# ── derive_theme ──────────────────────────────────────────────────────────────

def test_theme_has_required_keys():
    theme = derive_theme([(30, 30, 40)])
    for key in ["bg_color", "bg_opacity", "text_color", "text_muted",
                "accent_color", "border_color", "is_dark_bg"]:
        assert key in theme


def test_dark_wallpaper_gives_light_text():
    theme = derive_theme([(20, 20, 25)])   # very dark dominant color
    r, g, b = theme["text_color"]
    assert luminance(r, g, b) > 0.5       # text should be light


def test_light_wallpaper_gives_dark_bg():
    theme = derive_theme([(230, 225, 220)])  # very light dominant color
    br, bg, bb = theme["bg_color"]
    assert luminance(br, bg, bb) < 0.4      # bg should be darkened


def test_empty_palette_uses_fallback():
    theme = derive_theme([])
    fallback = _fallback_theme()
    assert theme["bg_color"] == fallback["bg_color"]
    assert theme["accent_color"] == fallback["accent_color"]


def test_opacity_in_range():
    theme = derive_theme([(100, 120, 140)])
    assert 0.0 < theme["bg_opacity"] <= 1.0


def test_all_colors_are_valid_rgb():
    theme = derive_theme([(80, 100, 60)])
    for key in ["bg_color", "text_color", "text_muted", "accent_color", "border_color"]:
        r, g, b = theme[key]
        assert 0 <= r <= 255
        assert 0 <= g <= 255
        assert 0 <= b <= 255


# ── _pick_accent ──────────────────────────────────────────────────────────────

def test_green_palette_picks_green_accent():
    palette = [(20, 160, 80), (200, 50, 50)]   # green dominant
    accent = _pick_accent(palette)
    r, g, b = accent
    assert g > r and g > b                     # still greenish


def test_no_green_palette_falls_back_to_teal():
    palette = [(180, 50, 50), (50, 50, 180)]   # red and blue, no green
    accent = _pick_accent(palette)
    r, g, b = accent
    # Should be teal-ish (blended with default)
    assert b > r or g >= r


# ── build_css ─────────────────────────────────────────────────────────────────

def test_build_css_contains_card():
    theme = derive_theme([(40, 50, 60)])
    css = build_css(theme)
    assert ".card" in css
    assert "background-color" in css


def test_build_css_contains_accent():
    theme = derive_theme([(40, 50, 60)])
    css = build_css(theme)
    assert ".accent-bar" in css


def test_build_css_is_string():
    theme = derive_theme([(100, 80, 120)])
    assert isinstance(build_css(theme), str)


def test_build_css_no_negative_values():
    theme = derive_theme([(250, 250, 250)])   # very light — stresses clamping
    css = build_css(theme)
    # No negative numbers should appear in rgba() calls
    import re
    values = re.findall(r"rgba?\(([^)]+)\)", css)
    for v in values:
        for part in v.split(","):
            part = part.strip()
            try:
                assert float(part) >= 0
            except ValueError:
                pass  # skip non-numeric parts