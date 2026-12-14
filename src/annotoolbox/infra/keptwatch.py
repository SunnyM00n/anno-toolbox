"""Noticing that a game was updated (docs/build-cache.md, "Noticing an update").

``CGameWatch.check(game, folder)`` compares the game's stamp (its archives' names, sizes and times) with the one last
seen. A change is acted on only when the newest archive is older than ``UPDATE_SETTLE_S``: a game being updated is
still writing its files. Then ``game.changed`` is emitted (``keptservice``) and the caller builds ahead. A stamp seen
for the first time counts as a change when entries of other builds of the install are on disk and none is of this one
(the game was updated while the Toolbox was closed).
"""

from __future__ import annotations

import enum
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import keptplace, keptservice

UPDATE_SETTLE_S = 120.0  # [I] "about 2 minutes" of toolbox-cache-design: how old the newest archive must be


@dataclass(frozen=True)
class SLook:
    """What a look at a game's files found: its stamp and when its newest archive was written (epoch seconds)."""

    build: str
    newest_s: float


class EChange(enum.Enum):
    FIRST = "first"  # seen for the first time, nothing on disk says it was updated
    SAME = "same"
    SETTLING = "settling"  # changed, but the newest archive is young: ask again later
    CHANGED = "changed"  # changed and settled: ``game.changed`` was emitted


class CGameWatch:
    """Remembers the stamp last seen per game folder. ``look(game, folder)`` reads it (``sources.gamewatch.look``);
    ``now`` is the clock (a test's)."""

    def __init__(self, look: Callable[[str, Path], SLook], now: Callable[[], float] = time.time) -> None:
        self._m_look, self._m_now = look, now
        self._m_seen: dict[tuple[str, str], str] = {}
        self._m_lock = threading.Lock()

    def check(self, game: str, folder: Path) -> EChange:
        """Look at ``game`` at ``folder`` once (about 40 stats); the result says whether to build ahead."""
        found = self._m_look(game, folder)
        if not found.build:  # no archives: a loose folder or none, nothing to build ahead
            return EChange.SAME
        name = (game, str(Path(folder).absolute()))
        with self._m_lock:
            was = self._m_seen.get(name)
            if was == found.build:
                return EChange.SAME
            if was is None and not self._is_news(game, folder, found.build):
                self._m_seen[name] = found.build
                return EChange.FIRST
            if self._m_now() - found.newest_s < UPDATE_SETTLE_S:
                return EChange.SETTLING
            self._m_seen[name] = found.build
        keptservice.emit(keptservice.GAME_CHANGED, game=game, folder=str(folder), build=found.build, was=was or "")
        return EChange.CHANGED

    @staticmethod
    def _is_news(game: str, folder: Path, build: str) -> bool:
        """Whether the install has entries of other builds only: the game changed while nobody was looking."""
        place = keptplace.place_of(game, folder, build)
        folders = keptplace.build_folders(place)
        return bool(folders) and place.build_folder not in folders

    def is_current(self, game: str, folder: Path, build: str) -> bool:
        """Whether the game still has the stamp ``build`` (asked after a build: an update may have come meanwhile)."""
        return self._m_look(game, folder).build == build
