"""Open an installed game in an app's window: ``open_installed`` checks the game's folder from the settings, indexes
its archives off the window's thread (one index per game for the whole suite, ``Settings.index_dir``) and hands the
result to the window. The viewer, the object builder, the sound editor and the UI editor each had their own copy.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ...infra.i18n import tr
from ...sources import gametree
from ..background import CBackground, long_lived
from . import gamefolder


def open_installed(
    window,
    settings,
    key: str,
    background: CBackground,
    *,
    then: Callable[[object], None],
    prepare: Callable[[object], object] = lambda tree: tree,
    is_waiting: bool = False,
    does_read_textures: bool = False,
) -> bool:
    """Open game ``key`` from ``settings``. ``prepare(tree)`` runs on the background thread (lay the project over
    the tree, read the app's own indexes); ``then(result)`` runs on the window's thread with what it returned, or
    with the exception when opening failed. ``is_waiting``: do it all here (tests). False when no folder is set (the
    window has said so). ``does_read_textures``: the tree reads the higher-resolution textures of the settings (a view
    that only shows files)."""
    folder = getattr(settings, key, "")
    title = gametree.GAMES.get(key, key)
    if gamefolder.problem(settings, key):

        def again() -> None:  # what the InfoBar's action runs once the folder is set
            open_installed(
                window, settings, key, background, then=then, prepare=prepare, does_read_textures=does_read_textures
            )

        gamefolder.report(window, settings, key, again)
        return False
    window.statusBar().showMessage(tr("common.opening_archives_indexed_once", title=title))
    index = settings.index_dir(key)
    textures = Path(settings.texture_intake) if does_read_textures and settings.texture_intake else None
    background.run(lambda: _opened_tree(key, Path(folder), index, prepare, textures), then, is_waiting=is_waiting)
    return True


def _opened_tree(
    key: str, folder: Path, index: Path, prepare: Callable[[object], object], textures: Path | None
) -> object:
    """The game opened and prepared, its half million paths kept out of the cycle collector's passes (0.3 to 0.5 s
    each while the window waits; viewer-performance.md "Built: the remaining stalls")."""
    with long_lived():
        more = {"texture_intake": textures} if textures is not None else {}  # off: the tree as every app opens it
        return prepare(gametree.open_game(key, folder, index, **more))
