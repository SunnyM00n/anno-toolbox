"""Which layer a UI file belongs to: the Widget Library's (L1), the game's own (L2) or ours (L3).

``layer_of(guid, library)`` applies the rule of docs/ui/117/library-layers.md, "The line, as a rule": a file whose GUID
has a description in the library is the library's, any other is the game's; a file of ours is marked by the caller
(the Our items catalogue), never by a path or an id. ``parent_chain`` lists a file's parents with the layer of each.
No Qt; the Gallery reads it for its chip, filter and group header.
"""

from __future__ import annotations

from collections.abc import Callable

from ..infra.i18n import N_
from .library import CLibrary

LIBRARY, GAME, OURS = "L1", "L2", "L3"
GAME_1800, UNKNOWN = "L2-1800", "L?"  # a GUID with no file in 117: 1800 ships it, or nobody read it
LAYER_NAMES = {
    LIBRARY: N_("ui.layer_library"),
    GAME: N_("ui.layer_game"),
    OURS: N_("ui.layer_ours"),
    GAME_1800: N_("ui.layer_game_1800"),
    UNKNOWN: N_("ui.layer_unknown"),
}


def layer_of(
    guid: str,
    library: CLibrary,
    has_file: Callable[[str], bool] | None = None,
    in_1800: Callable[[str], bool] | None = None,
) -> str:
    """The rule of the library's layers: ``LIBRARY`` when the library describes ``guid``; else ``GAME``, unless
    ``has_file`` says 117 has no file for it: then ``GAME_1800`` when ``in_1800`` says 1800 ships it, else ``UNKNOWN``.
    Without ``has_file`` every GUID has a file."""
    if guid.lower() in library.m_items:
        return LIBRARY
    if has_file is None or has_file(guid):
        return GAME
    return GAME_1800 if in_1800 is not None and in_1800(guid) else UNKNOWN


def parent_chain(
    guid: str,
    library: CLibrary,
    parent_of: Callable[[str], str | None],
    has_file: Callable[[str], bool] | None = None,
    in_1800: Callable[[str], bool] | None = None,
) -> list[tuple[str, str]]:
    """``(guid, layer)`` of a file and the files it extends, its own first; ``parent_of`` gives a game file's parent
    (the library's items carry their own); ``has_file`` and ``in_1800`` are ``layer_of``'s. A cycle ends the chain."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    current: str | None = guid.lower()
    while current and current not in seen:
        seen.add(current)
        out.append((current, layer_of(current, library, has_file, in_1800)))
        item = library.m_items.get(current)
        current = item.parent if item is not None else parent_of(current)
        current = current.lower() if current else None
    return out
