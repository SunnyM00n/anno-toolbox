"""The Objects app's empty state: a card in place of the view until an object is open, in the centre."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from annotoolbox.objbuild.objwindow import CObjectWindow
from annotoolbox.sources import gametree
from annotoolbox.suite.settings import CSettings


def test_objects_shows_the_card_with_the_set_games_and_then_says_what_to_double_click(qt, tmp_path):
    window = CObjectWindow(CSettings(workspace=str(tmp_path / "ws"), anno117=str(tmp_path)), None)
    assert window.m_gate.is_card_shown() and window.m_gate.m_card is window.m_card
    assert [button.text() for button in window.m_card.m_buttons] == ["Anno 117"]
    tree = gametree.loose_tree(tmp_path, "Anno 117")
    tree.m_game = "anno117"
    window.set_tree(tree)
    assert window.m_gate.is_card_shown() and window.m_card.m_buttons == []
    assert "Double-click a model config" in window.m_card.m_text.text()  # in the centre, not only the status bar
    window.close_object()
    assert window.m_gate.is_card_shown() and "Double-click" in window.m_card.m_text.text()
    window.close()
