"""The one-time move of what the Toolbox kept in the workspace into the cache root (docs/build-cache.md, "Where it
lies").

``migrate_game(old_dir, new_dir)`` moves a game's per-archive index sets and its thumbnail folder from the workspace's
``game-index/<game>`` to the install's folder (``keptplace.install_folder_of``) and writes a marker, so it runs once per
install. What it leaves (the UI index, the asset index, the reference graph, the user's own field names) is not
moved: the first is read again from the game, the last is the user's own file and stays.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from . import buildcache

MARKER = "migrated.json"
MOVES = ("index", "index117", "ui/thumbs")  # folders below the game's folder; the same names in the new place


def is_migrated(new_dir: Path) -> bool:
    return (new_dir / MARKER).is_file()


def _move(source: Path, target: Path) -> None:
    """``source`` made ``target`` whole or not at all: a rename where it can be, else a copy to ``<name>.tmp``, a
    rename of that and only then the removal of the source (a failed copy leaves the source and no half target)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.rename(source, target)
        return
    except OSError:  # another volume (or a folder in use): copy instead
        pass
    part = target.with_name(target.name + ".tmp")
    shutil.rmtree(part, ignore_errors=True)
    try:
        shutil.copytree(source, part)
        os.replace(part, target)
    except OSError:
        shutil.rmtree(part, ignore_errors=True)
        raise
    shutil.rmtree(source, ignore_errors=True)  # a leftover is offered for removal later


def migrate_game(old_dir: Path, new_dir: Path) -> list[str]:
    """Move what ``old_dir`` holds of ``MOVES`` into ``new_dir`` where it has no such folder yet; the names moved. A
    folder that cannot be moved stays where it is (it is offered for removal later), and then no marker is written, so
    the next start tries again. Does nothing once every folder went."""
    if is_migrated(new_dir):
        return []
    moved: list[str] = []
    has_failed = False
    for name in MOVES:
        source, target = old_dir / name, new_dir / name
        if not source.is_dir() or target.exists():
            continue
        try:
            _move(source, target)
        except OSError:
            has_failed = True
            continue
        moved.append(name)
    if not has_failed:
        try:
            buildcache.write_atomic(new_dir / MARKER, b"{}", is_synchronous=False)
        except OSError:
            pass
    return moved
