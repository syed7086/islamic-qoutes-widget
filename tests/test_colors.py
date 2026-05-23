"""
Tests for WallpaperSampler and color utilities.
Run with: python3 -m pytest tests/test_colors.py -v
"""

import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from islamic_widget.colors import luminance, _color_distance, _dominant_colors


# ── luminance ─────────────────────────────────────────────────────────────────

def test_luminance_black():
    assert luminance(0, 0, 0) == 0.0

def test_luminance_white():
    assert abs(luminance(255, 255, 255) - 1.0) < 0.001

def test_luminance_dark_is_low():
    assert luminance(20, 20, 30) < 0.05

def test_luminance_light_is_high():
    assert luminance(220, 230, 240) > 0.7


# ── color distance ────────────────────────────────────────────────────────────

def test_same_color_distance_zero():
    assert _color_distance((100, 150, 200), (100, 150, 200)) == 0

def test_distance_is_positive():
    assert _color_distance((0, 0, 0), (255, 255, 255)) > 0

def test_distance_symmetric():
    a, b = (10, 20, 30), (40, 50, 60)
    assert _color_distance(a, b) == _color_distance(b, a)


# ── dominant colors ───────────────────────────────────────────────────────────

def _make_test_image(colors: list, size: int = 60):
    """Create a temp PNG with solid blocks of the given colors."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (size * len(colors), size))
    draw = ImageDraw.Draw(img)
    for i, color in enumerate(colors):
        draw.rectangle([i * size, 0, (i+1) * size - 1, size - 1], fill=color)
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)
    return Path(tmp.name)


def test_dominant_returns_correct_count():
    path = _make_test_image([(255,0,0), (0,255,0), (0,0,255)])
    colors = _dominant_colors(path, n_colors=3)
    assert len(colors) == 3


def test_dominant_finds_red():
    """A mostly-red image should have red as dominant."""
    path = _make_test_image([(220,30,30)] * 5 + [(0,0,200)])
    colors = _dominant_colors(path, n_colors=2)
    r, g, b = colors[0]
    assert r > g and r > b


def test_dominant_finds_dark():
    """A mostly-dark image should have a dark dominant color."""
    path = _make_test_image([(20,20,25)] * 8 + [(200,200,200)])
    colors = _dominant_colors(path, n_colors=2)
    r, g, b = colors[0]
    assert luminance(r, g, b) < 0.1


# ── WallpaperSampler callback ─────────────────────────────────────────────────

def test_sampler_fallback_fires_callback():
    """Sampler fires callback even when no wallpaper is available."""
    import time
    from islamic_widget.colors import WallpaperSampler
    from unittest.mock import patch

    received = []

    with patch("islamic_widget.colors._gsettings_wallpaper_path", return_value=None):
        s = WallpaperSampler()
        s.on_change(lambda p: received.append(p))
        s.start()
        time.sleep(0.3)   # let the background thread finish

    assert len(received) == 1
    assert isinstance(received[0], list)