"""The Flash UI editor tests' fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def editor(tmp_path: Path, monkeypatch):
    """``editor(game folder or "")``: the Flash page's window offscreen, its settings under ``tmp_path``."""
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from annotoolbox.flashui.uiwindow import CEditorWindow

    QApplication.instance() or QApplication([])
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "settings"))  # not the user's
    monkeypatch.setattr(CEditorWindow, "is_synchronous", True)  # the folder indexed on the test's thread
    made = []

    def make(game: str = ""):
        made.append(CEditorWindow(game, str(tmp_path / "edits.json") if game else None, is_last_game=bool(game)))
        return made[-1]

    yield make
    for window in made:
        window.m_project.m_saved = window.m_project.to_json()  # closing asks about unsaved edits otherwise
        window.close()
