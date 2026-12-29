"""The questions the island editor asks before it opens an island (Qt): the size of a new island, the mod folder and the
island in it, the island of the open project.

Each takes the window and returns what the person chose, or ``None`` when they cancelled or there is nothing to choose
from (the reason is shown). The window loads what they return (``workbench.CMainWindow._load``).
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from ...infra.i18n import tr
from ...islands.donor117 import GRID_SIZES
from .. import editorapp

TITLE = "Anno Island Editor"


def grid_tiles(window) -> int | None:
    """The grid size of a new 117 island, in tiles."""
    sizes = [str(size) for size in GRID_SIZES]
    text, is_accepted = QInputDialog.getItem(window, TITLE, tr("islands.grid_size_new_island_tiles"), sizes, 2, False)
    return int(text) if is_accepted else None


def size_tiles(window) -> int | None:
    """The size of a new 2070 island, in tiles."""
    sizes = [str(size) for size in editorapp.NEW_SIZES]
    text, is_accepted = QInputDialog.getItem(window, TITLE, tr("islands.size_new_island_tiles"), sizes, 0, False)
    return int(text) if is_accepted else None


def mod_island(window) -> tuple[str, Path] | None:
    """A mod folder, then one of the islands it holds, loose or packed in its archives: (island, folder)."""
    start = window.m_app.m_settings.mods or ""
    folder = QFileDialog.getExistingDirectory(window, tr("islands.mod_folder"), start)
    if not folder:
        return None
    try:
        islands = window.m_app.mod_islands(Path(folder))
    except Exception as error:  # the reason, not a crash
        QMessageBox.warning(window, TITLE, f"{type(error).__name__}: {error}")
        return None
    if not islands:
        QMessageBox.information(window, TITLE, tr("islands.no_island_a7m_loose_archive", folder=folder))
        return None
    island, is_accepted = QInputDialog.getItem(
        window, TITLE, tr("islands.islands_of_name", name=Path(folder).name), islands, 0, False
    )
    return (island, Path(folder)) if is_accepted else None


def project_island(window) -> str | None:
    """One of the islands of the mod the open project imported."""
    islands = window.m_app.project_islands()
    if not islands:
        QMessageBox.information(window, TITLE, tr("islands.project_holds_no_islands"))
        return None
    island, is_accepted = QInputDialog.getItem(window, TITLE, tr("islands.islands_of_project"), islands, 0, False)
    return island if is_accepted else None
