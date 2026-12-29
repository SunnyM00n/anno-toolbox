"""The gap search, without Qt: before an item of ours is made, what the library, the game's files and our own items
already offer for the purpose.

``find(purpose, library, titles, ours)`` ranks candidates by how many words of the purpose they hold: the library's
items (L1) by name, folder, description and property names, the game's widget files (L2) by title, our items (L3) by name
and what they add. ``purposes`` is an optional table from a GUID to words that say what it is for (the components'
purpose table); it adds words to a candidate without changing the others. The result goes into the item's manifest.
docs/ui-editor-rework.md, section 7, "The Phoenix lacks this path".
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from . import layers
from .items import SManifest
from .library import CLibrary

MIN_WORD = 3  # shorter words are left out of a purpose [I]
LIMIT = 20  # candidates listed at most [I]


@dataclass(frozen=True)
class SCandidate:
    """What may already give the purpose: its layer, GUID, name, the purpose words it holds and the layer's order."""

    layer: str
    guid: str
    title: str
    matched: tuple[str, ...]


def words_of(text: str) -> list[str]:
    """The words of a purpose that are worth searching: lower case, at least ``MIN_WORD`` letters, each once."""
    found: list[str] = []
    for word in text.lower().replace(",", " ").replace(".", " ").split():
        if len(word) >= MIN_WORD and word not in found:
            found.append(word)
    return found


def _matched(words: list[str], text: str) -> tuple[str, ...]:
    held = text.lower()
    return tuple(word for word in words if word in held)


def _library_text(item) -> str:
    parts = [
        item.name,
        item.folder,
        item.description,
        *(f"{entry.name} {entry.description}" for entry in item.properties),
    ]
    return " ".join(parts)


def find(
    purpose: str,
    library: CLibrary | None,
    titles: Mapping[str, str],
    ours: Iterable[SManifest] = (),
    purposes: Mapping[str, tuple[str, ...]] | None = None,
) -> list[SCandidate]:
    """The candidates for ``purpose``, the most matching first, then ours before the game's before the library's, then
    by name; at most ``LIMIT``. ``titles`` are the game's widget files by GUID."""
    words = words_of(purpose)
    if not words:
        return []
    extra = purposes or {}
    found: list[SCandidate] = []
    for manifest in ours:
        held = _matched(words, f"{manifest.name} {manifest.adds}")
        if held:
            found.append(SCandidate(layers.OURS, manifest.guid, manifest.name, held))
    for guid, title in titles.items():
        held = _matched(words, f"{title} {' '.join(extra.get(guid, ()))}")
        if held:
            found.append(SCandidate(layers.GAME, guid, title, held))
    for item in library.m_items.values() if library is not None else ():
        held = _matched(words, f"{_library_text(item)} {' '.join(extra.get(item.guid, ()))}")
        if held:
            found.append(SCandidate(layers.LIBRARY, item.guid, item.name, held))
    order = {layers.OURS: 0, layers.GAME: 1, layers.LIBRARY: 2}
    found.sort(key=lambda each: (-len(each.matched), order[each.layer], each.title.lower(), each.guid))
    return found[:LIMIT]
