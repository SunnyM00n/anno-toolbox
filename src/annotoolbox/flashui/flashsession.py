"""The Flash UI editor's work on its documents, without a window (no Qt): reading an install's movies, opening a movie
with the project's edits, the checks and the comparison of the shown frame, the build's work and the font file names.
The window (``uiedit/flash/window``) calls these and shows what they return."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np

from ..formats import feuedit, feuread
from ..othergames import ui2205
from ..othergames.installs import GAMES
from . import firechecks, firepage
from .docfacade import CFlashDocument
from .uidoc import CMovieDoc
from .uiproject import CProject, changes

READ_ERRORS = (feuread.CFeuError, feuedit.CEditError, ValueError, OSError)  # a movie that does not open


def is_game(path: Path) -> bool:
    """Whether ``path`` is an Anno 2205 folder."""
    return GAMES["anno2205"].is_install(path)


def read_game(path: Path) -> tuple[ui2205.CUiFiles, list[str]]:
    """An Anno 2205 folder's archives indexed, and its movies (slow: the window runs it off its thread)."""
    ui_files = ui2205.CUiFiles(GAMES["anno2205"].tree(path))
    return ui_files, ui_files.movies()


def open_movie(ui_files: ui2205.CUiFiles, path: str, project: CProject) -> tuple[CMovieDoc, CFlashDocument]:
    """A movie of the install with the project's edits, and its neutral view; ``READ_ERRORS`` where it does not read."""
    doc = CMovieDoc.from_game(ui_files, path, project)
    return doc, CFlashDocument(doc)


def findings(
    doc: CMovieDoc, ui_files: ui2205.CUiFiles | None, frame: int, picture: Callable, choose: Callable | None
) -> list:
    """The shared layout checks of a frame and the source's own checks of the movie."""
    shared = firepage.findings(doc.m_movie, frame, picture, choose)
    return shared + firechecks.checks(doc.m_movie, ui_files, doc.m_path)


def compare(doc: CMovieDoc, frame: int, picture: Callable, choose: Callable | None, game: np.ndarray):
    """A frame held against a screenshot of the game (``pixelcompare``); None where the picture is not the stage's shape."""
    return firepage.compare(doc.m_movie, frame, picture, choose, game)


def out_paths(base: Path) -> tuple[Path, Path]:
    """The build and where an earlier version kept the game's ``file.db``, in the build folder ``base``."""
    return base / ui2205.OUT_NAME, base / f"{ui2205.OUT_NAME}-kept" / "file.db"


def build(
    project: CProject, ui_files: ui2205.CUiFiles, game: Path, backup: Path, built: Path, say: Callable[[str], None]
) -> bool:
    """The mod built from the project's edits into ``built``; False where the project changes nothing."""
    files = changes(project, ui_files)
    if not files:
        return False
    ui2205.build(files, ui2205.base_index(game, backup), built, say)
    return True


def font_name(file: str) -> str:
    """A font file as the movies name it (``roboto_default.ffd`` -> ``Roboto_Default.ffd``)."""
    return "_".join(part[:1].upper() + part[1:] for part in file.split("_"))
