"""The Islands panel of a game that is not set up shows a card with the action that sets it, not an empty list."""

import pytest

pytest.importorskip("PySide6")

from tests.editor.editorfakes import desktop_window

from annotoolbox.infra.i18n import tr


def test_a_game_without_a_folder_shows_a_card_with_the_action_that_sets_it(tmp_path, monkeypatch):
    qt, window = desktop_window(tmp_path)  # the folders point at an empty folder: no game is installed there
    window.reload(is_waiting=True)
    tabs = [window.m_tabs.widget(k) for k in range(window.m_tabs.count())]
    cards = [tab for tab in tabs if getattr(tab, "m_card", None) is not None]
    assert cards, "a tab of a game that is not installed has no card"
    card = cards[0].m_card
    game = card.m_title.text().replace(tr("islands.empty_title", game=""), "").strip()
    assert card.m_buttons and card.m_buttons[0].text() == tr(
        "islands.set_game_folder", game=game.removesuffix(" is not set up")
    )
    assert not cards[0].m_tabs.isVisibleTo(cards[0])  # the empty lists are not shown beside it
    opened = []
    monkeypatch.setattr(window, "edit_settings", lambda: opened.append(True))
    card.m_buttons[0].click()
    assert opened == [True]
    window.close()
