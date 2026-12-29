"""``suite.widgets.inform``: a note that doesn't block is an InfoBar of the Toolbox window, else a status bar line; and
the apps that used a box for such a note post it."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMainWindow, QMessageBox
from tests.sources.sourcesfakes import asset_game
from tests.suite.widgets.toolboxfakes import FakeToolbox, seat

from annotoolbox.assetedit.assetwindow import CAssetWindow
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.widgets import inform


def test_a_note_is_an_infobar_with_its_detail_and_a_later_note_of_the_key_replaces_it(qt):
    toolbox = FakeToolbox(CSettings())
    page = seat(QMainWindow(), toolbox)
    inform.tell(page, "k", "warning", "first", "the long text")
    inform.tell(page, "k", "error", "second")
    (note,) = toolbox.m_notices.bars()
    assert (note.text, note.severity, note.detail) == ("second", "error", "")
    inform.tell(page, "other", "info", "third", "why")
    assert {each.key: each.detail for each in toolbox.m_notices.bars()} == {"k": "", "other": "why"}


def test_without_a_toolbox_window_the_status_bar_says_it(qt):
    page = QMainWindow()
    inform.tell(page, "k", "info", "said")
    assert page.statusBar().currentMessage() == "said"


def test_the_asset_editor_tells_a_file_that_is_no_change_set_as_a_bar_not_a_box(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    settings = CSettings(anno117=str(asset_game(tmp_path / "117")), workspace=str(tmp_path / "ws"))
    toolbox = FakeToolbox(settings)
    window = seat(CAssetWindow(settings, tmp_path / "s.json"), toolbox)
    window.open("anno117", is_waiting=True)
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    boxes = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: boxes.append(a))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_a, **_k: (str(bad), ""))
    window.load_changes()
    assert boxes == [] and [note.key for note in toolbox.m_notices.bars()] == ["assets-change-set"]
    window.m_doc.m_undo.mark_clean()
    window.close()
