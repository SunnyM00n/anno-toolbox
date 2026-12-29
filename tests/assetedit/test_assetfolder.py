"""The asset editor's open with no game folder: an InfoBar with "Set folder…" instead of a box, also for a link's request,
and the action sets the folder and opens the game."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMessageBox
from tests.sources.sourcesfakes import asset_game
from tests.suite.widgets.toolboxfakes import FakeToolbox, seat

from annotoolbox.assetedit.assetwindow import CAssetWindow
from annotoolbox.infra.i18n import tr
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.widgets import gamefolder


@pytest.mark.parametrize("named", ["", "gone"])
def test_a_game_without_a_folder_is_a_bar_with_set_folder_and_the_action_opens_it(qt, tmp_path, monkeypatch, named):
    game = asset_game(tmp_path / "117")
    settings = CSettings(anno117=str(tmp_path / named) if named else "", workspace=str(tmp_path / "ws"))
    toolbox = FakeToolbox(settings, {"anno117": str(game)})
    window = seat(CAssetWindow(settings, tmp_path / "s.json"), toolbox)
    boxes = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a: boxes.append(_a))
    window.open("anno117", is_waiting=True)
    note = toolbox.bar(gamefolder.note_key("anno117"))
    assert note is not None and "Anno 117" in note.text and boxes == []
    assert note.action == tr("gamefolder.set") and window.m_game is None
    monkeypatch.setattr(window.m_background, "run", lambda work, then, **_k: then(work()))  # on this thread
    note.on_action()
    assert toolbox.bar(gamefolder.note_key("anno117")) is None and toolbox.opened == ["games"]
    assert window.m_game is not None  # the retry opened the game
    window.m_doc.m_undo.mark_clean()
    window.close()
    qt.processEvents()
