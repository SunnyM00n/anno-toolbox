"""The place a game tree's kept entries lie in (``infra/keptplace``): ``place_of_tree(tree)`` for a tree opened by
``gametree.open_game``.
"""

from __future__ import annotations

from ..infra import keptplace
from ..othergames import installs

LOOSE = "loose"  # the install folder of trees that are no install: loose files, a mod laid over a game


def place_of_tree(tree) -> keptplace.SPlace | None:
    """The place of ``tree``'s game build. A tree that is no install (loose files, a mod laid over a game) lies in the
    game's folder ``loose`` under its own stamp; None for a tree without a stamp."""
    folder = getattr(tree, "m_folder", None)
    record = installs.GAMES.get(getattr(tree, "m_game", ""))
    place = record.place(folder) if folder is not None and record is not None else None
    if place is not None:
        keptplace.remember(place)
        return place
    stamp = getattr(tree, "m_stamp", "")
    return keptplace.SPlace(getattr(tree, "m_game", "") or keptplace.UNKNOWN, LOOSE, stamp) if stamp else None
