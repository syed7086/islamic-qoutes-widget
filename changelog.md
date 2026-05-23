# Changelog

All notable changes are documented here, one entry per chunk / release.

## [Unreleased]

## [0.6.0] — Chunk 6: Position picker

### Added
- `islamic_widget/position.py` — PositionPicker (3x3 grid), WidgetContextMenu
- Right-click on widget opens context menu: Change Position + Quit
- Position picker highlights current anchor, updates widget live on click
- New position saved to ~/.config/islamic-widget/config.json immediately
- GTK imports guarded so anchor data is importable without a display
- `tests/test_position.py` — 7 tests covering anchors, grid layout, config persistence

## [0.5.0] — Chunk 5: Theme engine

### Added
- `islamic_widget/theme.py` — ThemeEngine, derive_theme, build_css, color utilities
- Wallpaper palette → bg/text/accent/border colors with luminance-based light/dark logic
- Dynamic GTK CSS provider layered at runtime over base widget.css
- GLib.idle_add ensures palette callbacks always apply on GTK main thread
- ThemeEngine wired into WidgetApp.do_activate
- `tests/test_theme.py` — 12 tests covering theme derivation and CSS generation
- `requirements.txt` updated with all dependencies documented

## [0.4.0] — Chunk 4: Wallpaper color sampler

### Added
- `islamic_widget/colors.py` — WallpaperSampler, k-means color extraction, luminance utility
- Reads wallpaper path from GSettings (GNOME)
- Samples in a background thread — never blocks the UI
- GSettings signal watcher — auto re-samples on wallpaper change
- Callback system for ThemeEngine (Chunk 5)
- `tests/test_colors.py` — 11 tests covering luminance, distance, clustering, callbacks

## [0.3.0] — Chunk 3: Cycling logic

### Added
- QuoteManager wired into IslamicWidget
- GLib timer auto-cycles quotes every N seconds (configurable)
- Click handler advances quote and resets timer
- Footer row: category badge + position counter (e.g. "3 / 40")
- assets/widget.css updated with footer/badge/counter styles
- tests/test_cycling.py — 5 cycling tests, all passing

## [0.2.0] — Chunk 2: Quote database

### Added
- `data/quotes.json` — 40 quotes across 3 categories (15 Quran, 15 Hadith, 10 scholars)
- `islamic_widget/quotes.py` — QuoteManager with shuffle, cycle, prev/next, category filter
- `tests/test_quotes.py` — 10 unit tests, all passing

## [0.1.0] — Chunk 1: GTK skeleton window

### Added
- `islamic_widget/` Python package structure
- `IslamicWidget` GTK4 borderless window, top-right corner
- `config.py` — load defaults from `data/config.json`, merge with user overrides
- `assets/widget.css` — GTK stylesheet (extracted from code)
- `data/config.json` — default configuration
- 9-point anchor system in `main.py` (`_anchor_to_coords`)
- gtk4-layer-shell Wayland integration with X11 fallback
- Stub modules for all future chunks (`quotes.py`, `colors.py`, `theme.py`, `position.py`)
- `tests/test_config.py` — config load and deep-merge tests
- `pyproject.toml` — pip-installable, exposes `islamic-widget` CLI entry point
- `README.md`, `.gitignore`, `run.sh`, `linux/install.sh`