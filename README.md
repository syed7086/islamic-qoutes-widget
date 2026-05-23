# Islamic Quotes Widget

A GNOME desktop widget that cycles through Islamic quotes (Quran, Hadith, scholars),
automatically color-matched to your wallpaper.

![Widget preview](assets/preview.png)

## Features

- Displays Arabic text + English translation + source reference
- Auto-cycles on a configurable timer (default: 60 seconds)
- Click to skip to the next quote immediately
- Samples your wallpaper's dominant color and adapts the widget palette
- 9-point position picker (top-right by default)
- Borderless overlay — feels like part of the desktop

## Requirements

- Linux with GNOME (Wayland or X11)
- Python 3.10+
- GTK4 Python bindings

```bash
# Ubuntu / Debian
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0

# Fedora
sudo dnf install python3-gobject gtk4

# Optional — for precise Wayland positioning
sudo apt install libgtk4-layer-shell     # Ubuntu
sudo dnf install gtk4-layer-shell        # Fedora

# Optional — for Arabic text rendering
sudo apt install fonts-noto-core
```

## Install

```bash
git clone https://github.com/your-username/islamic-quotes-widget.git
cd islamic-quotes-widget
pip install -e . --break-system-packages
```

Or just run without installing:

```bash
bash run.sh
```

## Configuration

On first run, a user config is created at `~/.config/islamic-widget/config.json`.
Edit it to customize position, timer interval, widget width, and more.

```json
{
    "position": {
        "anchor": "top-right"
    },
    "cycling": {
        "timer_seconds": 60,
        "shuffle": true
    },
    "appearance": {
        "width": 340
    }
}
```

Anchor options: `top-left`, `top-center`, `top-right`, `middle-left`, `middle-right`,
`bottom-left`, `bottom-center`, `bottom-right`.

## Development

```bash
# Run tests
python -m pytest tests/

# Run from repo root
python -m islamic_widget.main
```

### Build roadmap

| Chunk | Branch | Status |
|-------|--------|--------|
| 1 — GTK skeleton window       | `chunk-1/skeleton-window`   | ✅ done |
| 2 — Quote database            | `chunk-2/quote-database`    | 🔲 next |
| 3 — Cycling logic             | `chunk-3/cycling-logic`     | 🔲 |
| 4 — Wallpaper color sampler   | `chunk-4/color-sampler`     | 🔲 |
| 5 — Theme engine              | `chunk-5/theme-engine`      | 🔲 |
| 6 — Position picker UI        | `chunk-6/position-picker`   | 🔲 |

## Contributing

Pull requests welcome! Please open an issue first for anything beyond typo fixes.
When adding quotes, follow the schema in `data/quotes.json`.

## License

MIT
