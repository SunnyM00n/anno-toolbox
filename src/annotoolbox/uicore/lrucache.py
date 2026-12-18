"""A small least-recently-used cache for the pictures the drawing backends keep (Qt-free).

``CLru(limit)`` is a mapping that drops its least recently used entry, one at a time, when it holds more than
``limit``: a cache that is dropped all at once when full makes the next paint decode everything again.
"""

from __future__ import annotations

from collections import OrderedDict


class CLru[K, V]:
    """The last ``limit`` entries used, in a dict's way: ``[]``, ``in``, ``get``, ``len``, ``clear``."""

    def __init__(self, limit: int) -> None:
        if limit < 1:
            raise ValueError("a cache keeps at least one entry")
        self.m_limit = limit
        self._m_items: OrderedDict[K, V] = OrderedDict()

    def __contains__(self, key: object) -> bool:
        return key in self._m_items

    def __len__(self) -> int:
        return len(self._m_items)

    def __getitem__(self, key: K) -> V:
        value = self._m_items[key]
        self._m_items.move_to_end(key)
        return value

    def __setitem__(self, key: K, value: V) -> None:
        self._m_items[key] = value
        self._m_items.move_to_end(key)
        while len(self._m_items) > self.m_limit:
            self._m_items.popitem(last=False)

    def get(self, key: K, default: V | None = None) -> V | None:
        """The value of ``key`` (it counts as used), ``default`` for none."""
        return self[key] if key in self._m_items else default

    def clear(self) -> None:
        self._m_items.clear()
