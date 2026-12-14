"""The core's empty states (``suite.emptystate``), offscreen: the card with its buttons and parts, and a panel that
shows a line of text until it has something to show."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QLabel, QTreeWidget

from annotoolbox.suite.emptystate import CCard, CHinted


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
