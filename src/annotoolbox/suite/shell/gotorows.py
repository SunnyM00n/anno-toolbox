"""The rows of an app's "Go to…" list, without Qt: the items whose name holds every word typed.

``by_words(items, query)`` is what ``windowkit.go_to_action`` asks of an app: the app lists its items as (text, value)
pairs, the person types a few words, the rows that match come back in the app's order. docs/tool-suite.md, "The window kit".
"""

from __future__ import annotations

from collections.abc import Iterable

ROW_LIMIT = 400  # rows a list shows; a longer list asks for more words [I]


def by_words(items: Iterable[tuple[str, object]], query: str, limit: int = ROW_LIMIT) -> list[tuple[str, object]]:
    """The (text, value) pairs of ``items`` whose text holds every word of ``query`` (any case), at most ``limit``."""
    words = query.lower().split()
    found: list[tuple[str, object]] = []
    for text, value in items:
        if all(word in text.lower() for word in words):
            found.append((text, value))
            if len(found) >= limit:
                break
    return found
