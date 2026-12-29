"""The game build each saved UI file was read from, in the UI editor's window (Qt): ``keep`` saves a file into the project
and notes the build, ``say`` tells at the next open which kept files were saved against another build.
docs/apps/ui-editor.md, "The game build of a file".
"""

from __future__ import annotations

from pathlib import Path

from ..infra.i18n import trn
from ..uiengine import builds, projectpart


def _record_path(window) -> Path:
    return projectpart.sidecar(window.project(), window.game.m_key, "builds")


def current(window) -> str | None:
    """The installed game's build, once the game's data is read (None before, or where it cannot be told)."""
    return getattr(getattr(window, "game_data", None), "m_build", None)


def keep(window, path: str, data: bytes) -> Path:
    """Save a UI file into the project (``projectpart.save_file``) and note the build it was saved against."""
    where = _record_path(window)
    record = builds.CBuilds.load(where)
    record.record(path, current(window))
    record.check(where)  # a record that must not be replaced refuses before the file is written
    destination = projectpart.save_file(window.project(), window.game.m_key, path, data)
    record.save(where)
    return destination


def older(window, build: str | None) -> list[str]:
    """The project's files saved against a build other than ``build``."""
    if window.game is None or not build:
        return []
    return builds.CBuilds.load(_record_path(window)).older(build)


def say(window, build: str | None) -> None:
    """Once the game's data is read: the status bar says how many kept files were saved against another build."""
    found = older(window, build)
    if found:
        window.statusBar().showMessage(trn("ui.builds_older", len(found)))
