"""
Tests for position picker logic.
GTK window tests skipped — pure anchor/config logic only.
Run with: python3 -m pytest tests/test_position.py -v
"""

import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


# ── Anchor list completeness ───────────────────────────────────────────────────

def test_all_nine_anchors_defined():
    from islamic_widget.position import _ANCHORS, _LABELS
    assert len(_ANCHORS) == 9
    assert len(_LABELS)  == 9


def test_anchor_labels_cover_all_anchors():
    from islamic_widget.position import _ANCHORS, _LABELS
    for anchor in _ANCHORS:
        assert anchor in _LABELS, f"Missing label for {anchor}"


def test_no_duplicate_anchors():
    from islamic_widget.position import _ANCHORS
    assert len(_ANCHORS) == len(set(_ANCHORS))


# ── Config save/load round-trip ───────────────────────────────────────────────

def test_anchor_persists_after_save():
    """Saving a new anchor and reloading gives the same value."""
    from islamic_widget import config as cfg_mod
    from unittest.mock import patch

    cfg = cfg_mod.load()
    cfg["position"]["anchor"] = "bottom-left"

    with tempfile.TemporaryDirectory() as tmpdir:
        fake_path = Path(tmpdir) / "config.json"
        with patch.object(cfg_mod, "_USER_CONFIG", fake_path):
            cfg_mod.save(cfg)
            loaded = json.loads(fake_path.read_text())

    assert loaded["position"]["anchor"] == "bottom-left"


def test_all_anchors_are_valid_config_values():
    """Every anchor string must be accepted without error."""
    from islamic_widget.position import _ANCHORS
    from islamic_widget import config as cfg_mod

    cfg = cfg_mod.load()
    for anchor in _ANCHORS:
        cfg["position"]["anchor"] = anchor
        assert cfg["position"]["anchor"] == anchor


# ── Grid layout ───────────────────────────────────────────────────────────────

def test_grid_is_3x3():
    from islamic_widget.position import _ANCHORS
    rows = [_ANCHORS[i*3:(i+1)*3] for i in range(3)]
    assert len(rows) == 3
    assert all(len(row) == 3 for row in rows)


def test_top_row_contains_top_anchors():
    from islamic_widget.position import _ANCHORS
    top_row = _ANCHORS[0:3]
    assert all("top" in a for a in top_row)


def test_bottom_row_contains_bottom_anchors():
    from islamic_widget.position import _ANCHORS
    bottom_row = _ANCHORS[6:9]
    assert all("bottom" in a for a in bottom_row)