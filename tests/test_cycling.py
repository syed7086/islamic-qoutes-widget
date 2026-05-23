"""
Tests for cycling logic — QuoteManager behaviour only.
Timer/GTK tests are skipped (no display in CI).
Run with: python3 -m pytest tests/test_cycling.py -v
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from islamic_widget.quotes import QuoteManager


def test_next_then_prev_returns_to_start():
    qm = QuoteManager(shuffle=False)
    original_id = qm.current()["id"]
    qm.next()
    qm.prev()
    assert qm.current()["id"] == original_id


def test_full_cycle_visits_all_quotes():
    qm = QuoteManager(shuffle=False)
    total = qm.total()
    seen_ids = {qm.current()["id"]}
    for _ in range(total - 1):
        qm.next()
        seen_ids.add(qm.current()["id"])
    assert len(seen_ids) == total


def test_shuffle_visits_all_quotes():
    """Shuffled cycle still visits every quote exactly once."""
    qm = QuoteManager(shuffle=True)
    total = qm.total()
    seen_ids = {qm.current()["id"]}
    for _ in range(total - 1):
        qm.next()
        seen_ids.add(qm.current()["id"])
    assert len(seen_ids) == total


def test_counter_increments():
    qm = QuoteManager(shuffle=False)
    pos1, _ = qm.position()
    qm.next()
    pos2, _ = qm.position()
    assert pos2 == pos1 + 1


def test_counter_wraps():
    qm = QuoteManager(shuffle=False)
    total = qm.total()
    for _ in range(total):
        qm.next()
    pos, _ = qm.position()
    assert pos == 1