"""
config.py — load and persist user configuration.

Default config lives in  data/config.json  (repo, never edited by users).
User config lives in     ~/.config/islamic-widget/config.json
                         (created on first run, gitignored).
"""

import json
import os
from pathlib import Path

# Directories
_REPO_DATA   = Path(__file__).parent.parent / "data" / "config.json"
_USER_CONFIG = Path.home() / ".config" / "islamic-widget" / "config.json"


def load() -> dict:
    """Return merged config: defaults from repo, overridden by user file."""
    with open(_REPO_DATA, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    if _USER_CONFIG.exists():
        with open(_USER_CONFIG, "r", encoding="utf-8") as f:
            user = json.load(f)
        _deep_merge(cfg, user)

    return cfg


def save(cfg: dict) -> None:
    """Persist current config to the user config file."""
    _USER_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    with open(_USER_CONFIG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4, ensure_ascii=False)


def _deep_merge(base: dict, override: dict) -> None:
    """Merge override into base in-place, recursing into nested dicts."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
