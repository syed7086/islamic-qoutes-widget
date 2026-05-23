"""
quotes.py — Quote database loader and manager.

Loads quotes.json from the data/ folder, validates each entry,
and provides sequential + shuffled access with history tracking.
Cycling logic (timer + click) is wired in Chunk 3.
"""

import json
import random
from pathlib import Path
from typing import Optional

_DATA_FILE = Path(__file__).parent.parent / "data" / "quotes.json"

# Required fields every quote must have
_REQUIRED_FIELDS = {"id", "category", "arabic", "english", "source"}
_VALID_CATEGORIES = {"quran", "hadith", "scholar"}


class QuoteError(Exception):
    """Raised when the quote database is missing or malformed."""
    pass


class QuoteManager:
    """
    Loads and cycles through Islamic quotes.

    Usage:
        qm = QuoteManager(shuffle=True)
        quote = qm.current()   # get current quote dict
        quote = qm.next()      # advance and return next quote dict
        quote = qm.prev()      # go back one quote
    """

    def __init__(self, shuffle: bool = True, categories: Optional[list] = None):
        """
        Args:
            shuffle:    Randomise order. If False, quotes cycle in file order.
            categories: Filter to specific categories e.g. ["quran", "hadith"].
                        None means all categories.
        """
        self._shuffle    = shuffle
        self._categories = set(categories) if categories else None
        self._quotes     = []
        self._index      = 0

        self._load()

    # ── Public API ────────────────────────────────────────────────────────────

    def current(self) -> dict:
        """Return the current quote without advancing."""
        return self._quotes[self._index]

    def next(self) -> dict:
        """Advance to the next quote and return it."""
        self._index = (self._index + 1) % len(self._quotes)
        return self.current()

    def prev(self) -> dict:
        """Go back one quote and return it."""
        self._index = (self._index - 1) % len(self._quotes)
        return self.current()

    def total(self) -> int:
        """Total number of loaded quotes."""
        return len(self._quotes)

    def position(self) -> tuple[int, int]:
        """Return (current_index + 1, total) for display e.g. '3 / 40'."""
        return self._index + 1, len(self._quotes)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _load(self):
        if not _DATA_FILE.exists():
            raise QuoteError(f"Quote database not found: {_DATA_FILE}")

        with open(_DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        raw = data.get("quotes", [])
        if not raw:
            raise QuoteError("Quote database is empty.")

        valid = []
        for i, q in enumerate(raw):
            missing = _REQUIRED_FIELDS - q.keys()
            if missing:
                print(f"[quotes] Warning: quote #{i} missing fields {missing}, skipping.")
                continue
            if q["category"] not in _VALID_CATEGORIES:
                print(f"[quotes] Warning: quote #{q['id']} has unknown category '{q['category']}', skipping.")
                continue
            valid.append(q)

        if not valid:
            raise QuoteError("No valid quotes found after validation.")

        # Filter by category if requested
        if self._categories:
            valid = [q for q in valid if q["category"] in self._categories]
            if not valid:
                raise QuoteError(f"No quotes found for categories: {self._categories}")

        if self._shuffle:
            random.shuffle(valid)

        self._quotes = valid
        self._index  = 0

        cats = {}
        for q in valid:
            cats[q["category"]] = cats.get(q["category"], 0) + 1
        summary = ", ".join(f"{v} {k}" for k, v in sorted(cats.items()))
        print(f"[quotes] Loaded {len(valid)} quotes ({summary})")
