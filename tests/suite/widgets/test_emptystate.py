"""The core's empty states (``suite.widgets.emptystate``), offscreen: the card with its buttons and parts, and a panel that
shows a line of text until it has something to show."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QLabel, QMainWindow, QTreeWidget

from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.widgets.emptystate import CARD_WIDTH_PX, CCard, CGated, CHinted, game_card

GAMES = {"anno117": "Anno 117", "anno1800": "Anno 1800", "anno1404": "Anno 1404"}
LONG_TEXT = "Open a game to edit its assets and select a file on the left. " * 4 + "Select one"


def test_a_cards_text_is_not_cut_off_in_a_wide_or_a_narrow_window(qt):
    for width in (1000, 520, 300):
        card = CCard("Assets", LONG_TEXT)
        card.add_button("Anno 117", lambda: None)
        card.resize(width, 600)
        card.show()
        qt.processEvents()
        text = card.m_text
        assert text.height() >= text.heightForWidth(text.width()) > text.fontMetrics().height()
        card.close()
    card = CCard("Assets", LONG_TEXT)
    wrapped = card.m_text.heightForWidth(CARD_WIDTH_PX - 20)
    assert card.sizeHint().height() >= wrapped + card.m_title.sizeHint().height()  # the hint holds the wrapped text
    assert card.sizeHint().width() >= CARD_WIDTH_PX


def test_a_game_card_offers_only_the_games_whose_folder_is_set(qt, tmp_path):
    settings = CSettings(anno117=str(tmp_path), anno1800=str(tmp_path / "gone"))
    opened = []
    card = game_card("Which game?", "Open one.", GAMES, settings, opened.append)
    assert [button.text() for button in card.m_buttons] == ["Anno 117"]  # 1800's folder is not there, 1404's not set
    card.m_buttons[0].click()
    assert opened == ["anno117"]
    settings.anno1404 = str(tmp_path)
    card.refresh()
    assert [button.text() for button in card.m_buttons] == ["Anno 117", "Anno 1404"]
    assert card.m_text.text() == "Open one."


def test_with_no_game_set_the_card_offers_the_games_folders_page_of_the_settings(qt):
    class Host(QMainWindow):
        asked: list = []

        def edit_settings(self, page: str = "") -> bool:
            self.asked.append(page)
            return True

    host, settings = Host(), CSettings()
    card = game_card("Which game?", "Open one.", GAMES, settings, lambda key: None)
    host.setCentralWidget(card)
    card.refresh()
    assert [button.text() for button in card.m_buttons] == ["Set the game folders…"]
    assert "Open one." not in card.m_text.text()
    card.m_buttons[0].click()
    assert host.asked == ["games"]
    alone = game_card("Which game?", "Open one.", GAMES, settings, lambda key: None)
    assert alone.m_buttons == []  # no Toolbox around it: no settings to open and no menu to point at


def test_a_game_card_has_a_button_for_every_game_and_a_gate_shows_it_until_there_is_content(qt, tmp_path):
    opened = []
    settings = CSettings(anno117=str(tmp_path), anno1800=str(tmp_path))
    card = game_card(
        "Which game?", "Open one.", {"anno117": "Anno 117", "anno1800": "Anno 1800"}, settings, opened.append
    )
    assert [button.text() for button in card.m_buttons] == ["Anno 117", "Anno 1800"]
    card.m_buttons[1].click()
    assert opened == ["anno1800"]
    gate = CGated(card, QTreeWidget())
    assert gate.is_card_shown() and gate.currentWidget() is card
    gate.show_content()
    assert not gate.is_card_shown() and isinstance(gate.currentWidget(), QTreeWidget)
    gate.show_card()
    assert gate.is_card_shown()


def test_a_card_offers_buttons_in_order_the_first_as_default_and_is_filled_anew(qt):
    card = CCard("Open a game", "Choose one.")
    pressed = []
    first = card.add_button("Anno 117", lambda: pressed.append("117"), "the folder")
    second = card.add_button("Anno 1800", lambda: pressed.append("1800"))
    part = card.add_part(QLabel("Recent files"))
    assert first.isDefault() and not second.isDefault() and first.toolTip() == "the folder"
    second.click()
    first.click()
    assert pressed == ["1800", "117"] and card.m_buttons == [first, second]
    assert card.m_column.indexOf(part) > card.m_column.indexOf(second) > card.m_column.indexOf(first)
    card.clear()
    assert card.m_buttons == [] and card.m_column.indexOf(part) == -1
    card.set_text("No game", "")
    assert card.m_title.text() == "No game" and card.m_text.isHidden()
    again = card.add_button("Set the game folders…", lambda: pressed.append("set"))
    assert again.isDefault()  # the first of the new filling


def test_a_hinted_panel_shows_its_line_until_it_has_something(qt):
    panel = QTreeWidget()
    hinted = CHinted(panel, "The elements of the open file are listed here.")
    assert not hinted.is_empty() and hinted.currentWidget() is panel
    hinted.set_empty(True)
    assert hinted.is_empty() and hinted.m_hint.text().startswith("The elements")
    hinted.set_empty(False)
    assert hinted.currentWidget() is panel
