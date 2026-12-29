"""The old interface page's edit kept in the open project: read when a game opens, written after every edit.

``attach(window, page)`` gives the page of 2070 the project's dialog edit file (``gui-edits/anno2070.json``) and saves it
whenever the page's edit changes; a file that does not read leaves the page not editable (nothing overwrites it) and the
status bar says why. The file is the writer's (``guiold.guifolder2070``). docs/ui/old-gui-writer.md.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from ..infra.i18n import N_, tr
from ..suite import carry
from ..suite.project import project
from ..suite.project.buildout import CFileRef
from ..suite.project.project import SPart
from .guiedit2070 import EDIT_FILE, CGuiEditError, SGuiEdit, edit_data, read_edit

if TYPE_CHECKING:  # the old files read icons and textures, which need numpy: the light build only loads them in render
    from .files import COldGui

GAME = "anno2070"  # the one game the dialog edit has a writer for


def edit_file(open_project: project.CProject) -> Path:
    """Where ``open_project`` keeps the dialog edit."""
    return open_project.folder / EDIT_FILE


def edit_path(settings) -> Path:
    """Where the open project keeps the dialog edit."""
    return edit_file(project.current(settings))


def has_work(open_project: project.CProject) -> bool:
    """Whether the project is a 2070 one with a dialog edit that changes something (one that does not read counts:
    the build then says why it stops)."""
    path = edit_file(open_project)
    if open_project.game != GAME or not path.is_file():
        return False
    try:
        return not load(path).is_empty()
    except (CGuiEditError, OSError):
        return True


def old_files(settings) -> COldGui:
    """The install's old interface files, read through the archive overlay."""
    from ..gamedata.assets import assetgame
    from ..sources import gametree
    from .files import COldGui

    return COldGui(gametree.open_game(GAME, Path(settings.anno2070), assetgame.cache_dir(settings.workspace)))


def render(open_project: project.CProject, settings, log: Callable[[str], None]) -> dict[str, bytes | CFileRef]:
    """The dialog files the project's edit writes, by game path. What names a widget the install no longer has is
    left out with a log line, the rest applies; a broken rule refuses the build with the reasons."""
    from ..guiold import staleedit
    from ..guiold.guifolder2070 import composed_files
    from ..guiold.guiwrite2070 import CGuiRefused

    old = old_files(settings)
    try:
        edit = load(edit_file(open_project))
    except CGuiEditError as error:
        raise ValueError(f"{edit_file(open_project)}: {error}") from error
    kept, stale = staleedit.current(old, edit)
    for line in stale:
        log(f"old interface: skipped {line}")
    try:
        composed = composed_files(kept, old)
    except CGuiRefused as error:
        raise ValueError(
            "the dialog edit is refused:\n" + "\n".join(f"  {problem}" for problem in error.problems)
        ) from error
    log(f"old interface: {len(composed.files)} dialog files")
    files: dict[str, bytes | CFileRef] = dict(composed.files)
    return files


PART = SPart("ui2070", N_("common.ui"), has_work, render)


def load(path: Path) -> SGuiEdit:
    """The edit file's edit, an empty one where there is no file; ``CGuiEditError`` or ``OSError`` where it does not
    read."""
    if not path.is_file():
        return SGuiEdit()
    return read_edit(path.read_text(encoding="utf-8-sig"))


def save(path: Path, edit: SGuiEdit) -> None:
    """Write the edit whole or not at all; an empty edit writes no file where there was none. An older file is kept as
    ``.v<old>.bak`` first; one that does not read or is a newer Toolbox's is never replaced (``CGuiEditError``)."""
    if edit.is_empty() and not path.is_file():
        return
    try:
        carry.save(path, edit_data(edit), over=carry.open("guiedits2070", path), indent=2, is_ascii=False)
    except carry.CProjectFileError as error:
        raise CGuiEditError(str(error)) from error


def attach(window, page) -> None:
    """Make ``page`` (a page of the game ``window.m_key``) edit the project's dialog edit and keep it saved."""
    if window.m_key != GAME:
        return
    try:
        path = edit_path(window.settings)
        page.set_edit(load(path))
    except (CGuiEditError, OSError, ValueError) as error:
        window.statusBar().showMessage(tr("ui.old_edit_file_unreadable", error=error))
        return
    page.m_is_editable = True
    page.edited.connect(lambda: _saved(window, path, page))


def _saved(window, path: Path, page) -> None:
    try:
        save(path, page.m_edit)
    except (OSError, CGuiEditError) as error:
        window.statusBar().showMessage(tr("ui.old_edit_not_saved", path=path, error=error))
        return
    window.statusBar().showMessage(tr("ui.old_edit_saved", path=path))
