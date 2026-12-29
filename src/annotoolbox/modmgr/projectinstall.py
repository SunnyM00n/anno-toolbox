"""Putting the open project's build into a mods folder as a mod, Qt-free: the check that the project is for the
manager's game (``check_game``) and the job the window runs off its thread (``install_job``)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ..infra.i18n import tr
from ..suite.project import project


def check_game(project_game: str, manager_game: str) -> ValueError | None:
    """The refusal when the open project is another game's, else None."""
    if project_game == manager_game:
        return None
    return ValueError(tr("mods.open_project_s_mods_folder", project_game=project_game, game=manager_game))


def install_job(current: project.CProject, mods_dir: Path) -> Callable[[], Path]:
    """The work of the install: hashing and copying the mod, then the game's answer to the announcement."""
    return lambda: project.install(current, mods_dir, lambda _text: None)
