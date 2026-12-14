"""A look at an installed game for the update watch (``infra/keptwatch``): its stamp and its newest archive's time.

``look(game, folder)`` stats the archives the game's record names (about 40 files for 117) and opens none.
"""

from __future__ import annotations

from pathlib import Path

from ..infra import keptplace
from ..infra.keptwatch import SLook
from ..othergames import installs


def look(game: str, folder: Path) -> SLook:
    """The stamp of ``game`` at ``folder`` and the time of its newest archive; an empty stamp and 0 for a folder
    without archives."""
    record = installs.GAMES.get(game)
    files = record.archive_files(Path(folder)) if record is not None else []
    newest = 0.0
    for file in files:
        try:
            newest = max(newest, file.stat().st_mtime)
        except OSError:
            continue
    return SLook(keptplace.stamp_of(files) if files else "", newest)
