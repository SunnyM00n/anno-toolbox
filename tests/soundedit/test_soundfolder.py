"""The Sound editor's open with no game folder: an InfoBar with "Set folder…" (``suite.widgets.gameopen``)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMessageBox
from tests.suite.widgets.toolboxfakes import FakeToolbox, seat

from annotoolbox.infra.i18n import tr
from annotoolbox.soundedit.soundwindow import CSoundWindow
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.widgets import gamefolder


def test_a_game_without_a_folder_is_a_bar_with_set_folder_not_a_box(qt, tmp_path, monkeypatch):
    settings = CSettings(workspace=str(tmp_path), anno2070="")
    toolbox = FakeToolbox(settings, {"anno2070": str(tmp_path)})
    window = seat(CSoundWindow(settings), toolbox)
    boxes = []
    monkeypatch.setattr(QMessageBox, "information", lambda *_a: boxes.append(_a))
    window.open_game("anno2070", is_waiting=True)
    note = toolbox.bar(gamefolder.note_key("anno2070"))
    assert note is not None and note.text == tr("gamefolder.not_set", game="Anno 2070") and boxes == []
    assert note.action == tr("gamefolder.set") and window.m_tree is None
    window.deleteLater()
