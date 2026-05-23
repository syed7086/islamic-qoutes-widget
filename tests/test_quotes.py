"""Tests for QuoteManager — run with: python3 -m pytest tests/test_quotes.py -v"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from islamic_widget.quotes import QuoteManager, QuoteError
import pytest


def test_loads_quotes():
    qm = QuoteManager(shuffle=False)
    assert qm.total() == 40


def test_current_has_required_fields():
    qm = QuoteManager(shuffle=False)
    q = qm.current()
    assert "arabic"   in q
    assert "english"  in q
    assert "source"   in q
    assert "category" in q


def test_next_advances():
    qm = QuoteManager(shuffle=False)
    first = qm.current()["id"]
    qm.next()
    second = qm.current()["id"]
    assert first != second


def test_cycles_back_to_start():
    qm = QuoteManager(shuffle=False)
    total = qm.total()
    for _ in range(total):
        qm.next()
    # After total() advances we're back at index 0
    assert qm.position()[0] == 1


def test_prev_wraps_around():
    qm = QuoteManager(shuffle=False)
    qm.prev()
    assert qm.position()[0] == qm.total()


def test_category_filter_quran():
    qm = QuoteManager(shuffle=False, categories=["quran"])
    for _ in range(qm.total()):
        assert qm.current()["category"] == "quran"
        qm.next()


def test_category_filter_hadith():
    qm = QuoteManager(shuffle=False, categories=["hadith"])
    for _ in range(qm.total()):
        assert qm.current()["category"] == "hadith"
        qm.next()


def test_invalid_category_raises():
    with pytest.raises(QuoteError):
        QuoteManager(categories=["nonexistent"])


def test_position_format():
    qm = QuoteManager(shuffle=False)
    pos, total = qm.position()
    assert pos == 1
    assert total == 40


def test_shuffle_gives_different_order():
    """Two shuffled managers very likely start on different quotes."""
    results = set()
    for _ in range(10):
        qm = QuoteManager(shuffle=True)
        results.add(qm.current()["id"])
    assert len(results) > 1
