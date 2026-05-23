"""
colors.py — Wallpaper color sampler.

Chunk 4:
  - Reads current GNOME wallpaper path via GSettings
  - Samples the image using Pillow k-means clustering
  - Returns a dominant color palette (list of RGB tuples)
  - Watches for wallpaper changes via GSettings signal
  - Callback system so the ThemeEngine (Chunk 5) can react
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse, unquote


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _gsettings_wallpaper_path() -> Optional[Path]:
    """
    Read the current wallpaper file path from GNOME GSettings.
    Returns None if GSettings or the key is unavailable.
    """
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio

        settings = Gio.Settings.new("org.gnome.desktop.background")
        uri = settings.get_string("picture-uri")

        if not uri:
            # Try dark variant (GNOME 42+)
            uri = settings.get_string("picture-uri-dark")

        if not uri:
            return None

        # GSettings returns a file:// URI — convert to a plain path
        parsed = urlparse(uri)
        path = Path(unquote(parsed.path))
        return path if path.exists() else None

    except Exception as e:
        print(f"[colors] Could not read wallpaper path from GSettings: {e}")
        return None


def _dominant_colors(path: Path, n_colors: int = 5, sample_size: int = 150) -> list[tuple[int, int, int]]:
    """
    Extract the N most dominant colors from an image using k-means clustering.

    Args:
        path:        Path to the image file.
        n_colors:    Number of clusters (dominant colors) to extract.
        sample_size: Resize image to this before clustering (speed optimisation).

    Returns:
        List of (R, G, B) tuples sorted by cluster size (most dominant first).
    """
    from PIL import Image

    img = Image.open(path).convert("RGB")

    # Downsample for speed — we don't need full resolution for color extraction
    img.thumbnail((sample_size, sample_size), Image.LANCZOS)

    pixels = [img.getpixel((x, y)) for y in range(img.height) for x in range(img.width)]

    # Simple k-means implementation (no numpy/sklearn dependency)
    import random
    clusters = random.sample(pixels, min(n_colors, len(pixels)))

    for _ in range(20):   # 20 iterations is plenty for color quantization
        buckets: list[list[tuple[int,int,int]]] = [[] for _ in range(n_colors)]

        for px in pixels:
            # Assign pixel to nearest cluster center
            nearest = min(range(n_colors),
                          key=lambda i: _color_distance(px, clusters[i]))
            buckets[nearest].append(px)

        new_clusters = []
        for i, bucket in enumerate(buckets):
            if bucket:
                r = sum(p[0] for p in bucket) // len(bucket)
                g = sum(p[1] for p in bucket) // len(bucket)
                b = sum(p[2] for p in bucket) // len(bucket)
                new_clusters.append((r, g, b))
            else:
                new_clusters.append(clusters[i])  # keep old center if empty

        if new_clusters == clusters:
            break   # converged
        clusters = new_clusters

    # Sort by bucket size — largest cluster = most dominant color
    sizes = [(len(b), c) for b, c in zip(buckets, clusters) if b]
    sizes.sort(reverse=True)
    return [color for _, color in sizes]


def _color_distance(a: tuple, b: tuple) -> int:
    """Squared Euclidean distance in RGB space — fast, no sqrt needed."""
    return (a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2


def luminance(r: int, g: int, b: int) -> float:
    """
    Relative luminance (0.0 = black, 1.0 = white) per WCAG 2.1.
    Used by ThemeEngine to decide light vs dark text.
    """
    def chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


# ---------------------------------------------------------------------------
# WallpaperSampler
# ---------------------------------------------------------------------------

class WallpaperSampler:
    """
    Reads the GNOME wallpaper and extracts its dominant color palette.
    Watches for wallpaper changes and fires registered callbacks.

    Usage:
        sampler = WallpaperSampler()
        sampler.on_change(lambda colors: print(colors))
        sampler.start()                        # begin watching
        colors = sampler.current_palette()     # [(R,G,B), ...]
    """

    def __init__(self, n_colors: int = 5):
        self._n_colors  = n_colors
        self._palette:  list[tuple[int,int,int]] = []
        self._callbacks: list[Callable] = []
        self._settings  = None

    # ── Public API ────────────────────────────────────────────────────

    def on_change(self, callback: Callable[[list], None]) -> None:
        """Register a function to call when the palette changes."""
        self._callbacks.append(callback)

    def start(self) -> None:
        """Sample wallpaper now and begin watching for changes."""
        self._sample()
        self._watch()

    def current_palette(self) -> list[tuple[int,int,int]]:
        """Return the most recently sampled palette."""
        return self._palette

    def dominant(self) -> Optional[tuple[int,int,int]]:
        """Return the single most dominant color, or None if unavailable."""
        return self._palette[0] if self._palette else None

    # ── Internal ──────────────────────────────────────────────────────

    def _sample(self) -> None:
        """Sample the current wallpaper in a background thread."""
        def _run():
            path = _gsettings_wallpaper_path()
            if path is None:
                print("[colors] No wallpaper path found — using fallback palette.")
                self._palette = [(30, 30, 40)]   # dark fallback
                self._fire()
                return

            print(f"[colors] Sampling wallpaper: {path}")
            try:
                palette = _dominant_colors(path, self._n_colors)
                self._palette = palette
                print(f"[colors] Palette: {palette}")
                self._fire()
            except Exception as e:
                print(f"[colors] Sampling failed: {e}")
                self._palette = [(30, 30, 40)]
                self._fire()

        threading.Thread(target=_run, daemon=True).start()

    def _watch(self) -> None:
        """Connect to GSettings signal to detect wallpaper changes."""
        try:
            import gi
            gi.require_version("Gio", "2.0")
            from gi.repository import Gio

            self._settings = Gio.Settings.new("org.gnome.desktop.background")
            self._settings.connect("changed::picture-uri",      self._on_wallpaper_changed)
            self._settings.connect("changed::picture-uri-dark", self._on_wallpaper_changed)
            print("[colors] Watching GSettings for wallpaper changes.")
        except Exception as e:
            print(f"[colors] Could not watch GSettings: {e}")

    def _on_wallpaper_changed(self, settings, key) -> None:
        print(f"[colors] Wallpaper changed ({key}) — re-sampling...")
        self._sample()

    def _fire(self) -> None:
        """Notify all registered callbacks with the new palette."""
        for cb in self._callbacks:
            try:
                cb(self._palette)
            except Exception as e:
                print(f"[colors] Callback error: {e}")