"""The Viewer's empty state: a card with the games whose folder is set, in place of a line that points at a menu."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from annotoolbox.suite.settings import CSettings
from annotoolbox.viewer.viewerwindow import CViewerWindow


def test_the_viewer_shows_the_card_until_a_game_is_open_and_offers_only_set_games(qt, tmp_path):
    window = CViewerWindow(CSettings(workspace=str(tmp_path / "ws"), anno117=str(tmp_path)), None)
    assert window.m_pages.currentWidget() is window.m_card
    assert [button.text() for button in window.m_card.m_buttons] == ["Anno 117"]
    assert "File >" not in window.m_card.m_text.text() and "File >" not in window.m_message.text()
    window.close()


def test_with_no_game_folder_the_viewers_card_has_no_button_alone(qt, tmp_path):
    window = CViewerWindow(CSettings(workspace=str(tmp_path / "ws")), None)
    assert window.m_card.m_buttons == [] and "No game folder" in window.m_card.m_text.text()
    window.close()
