"""The asset editor does not write a change set whose text carries a control character (``suite.texthygiene``): the
person is told where, and the file on disk stays as it was."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMessageBox
from tests.sources.sourcesfakes import asset_game

from annotoolbox.assetedit.assetwindow import CAssetWindow
from annotoolbox.suite.settings import CSettings


@pytest.fixture
def window(qt, tmp_path):
    settings = CSettings(anno117=str(asset_game(tmp_path / "117")), workspace=str(tmp_path / "ws"))
    win = CAssetWindow(settings, tmp_path / "s.json")
    win.open("anno117", is_waiting=True)
    yield win
    win.m_doc.m_undo.mark_clean()
    win.close()
    qt.processEvents()


def test_a_text_with_a_control_character_is_not_saved_and_the_file_stays(window, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text, *_a: said.append(text))
    path = window.m_doc.m_path
    window.m_doc.set_text("english", "5", "five")
    assert window.save()
    before = path.read_bytes()
    window.m_doc.set_text("english", "5", "fi\x00ve")
    assert window.save() is False
    assert len(said) == 1 and "texts" in said[0] and "U+0000" in said[0]
    assert path.read_bytes() == before


def test_a_pasted_line_break_is_kept(window):
    window.m_doc.set_text("english", "5", "one\r\ntwo")
    assert window.save()
