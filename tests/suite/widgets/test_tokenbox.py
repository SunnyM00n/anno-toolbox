"""The text box that keeps placeholders whole (``suite.widgets.tokenbox``), offscreen: a token goes whole, nothing is typed
into one, the caret steps over it, the list inserts one."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent, QTextCursor

from annotoolbox.suite.widgets.tokenbox import CTokenBox, CTokenPicker

TEXT = "ab [TAG x] cd"


def press(box, key, text: str = "", modifiers=Qt.KeyboardModifier.NoModifier) -> None:
    box.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, key, modifiers, text))


def box_at(position: int, text: str = TEXT) -> CTokenBox:
    box = CTokenBox(text)
    cursor = box.textCursor()
    cursor.setPosition(position)
    box.setTextCursor(cursor)
    return box


def test_backspace_and_delete_take_a_placeholder_away_whole(qt):
    box = box_at(10)  # behind the token
    press(box, Qt.Key.Key_Backspace)
    assert box.toPlainText() == "ab  cd"
    box = box_at(3)  # before it
    press(box, Qt.Key.Key_Delete)
    assert box.toPlainText() == "ab  cd"
    box = box_at(2)
    press(box, Qt.Key.Key_Backspace)  # a plain character goes alone
    assert box.toPlainText() == "a [TAG x] cd"


def test_a_selection_that_cuts_a_placeholder_takes_it_whole(qt):
    box = box_at(1)
    cursor = box.textCursor()
    cursor.setPosition(5, QTextCursor.MoveMode.KeepAnchor)  # "b [T"
    box.setTextCursor(cursor)
    press(box, Qt.Key.Key_Delete)
    assert box.toPlainText() == "a cd"


def test_typing_and_pasting_never_land_inside_a_placeholder(qt):
    box = box_at(6)  # inside the token
    press(box, Qt.Key.Key_Z, "z")
    assert box.toPlainText() == "ab [TAG x]z cd"
    box = box_at(6)
    box.insert_token("[NEW]")
    assert box.toPlainText() == "ab [TAG x][NEW] cd"


def test_the_arrow_keys_step_over_a_placeholder(qt):
    box = box_at(3)
    press(box, Qt.Key.Key_Right)
    assert box.textCursor().position() == 10
    press(box, Qt.Key.Key_Left)
    assert box.textCursor().position() == 3


def test_a_read_only_box_keeps_its_text(qt):
    box = box_at(10)
    box.setReadOnly(True)
    press(box, Qt.Key.Key_Backspace)
    assert box.toPlainText() == TEXT


def test_flagged_placeholders_are_marked_without_changing_the_text(qt):
    box = box_at(0, "a [BAD] b [GOOD]")
    box.set_flagged(["[BAD]"])
    formats = box.document().firstBlock().layout().formats()
    wavy = [
        (one.start, one.length)
        for one in formats
        if one.format.underlineStyle() != one.format.UnderlineStyle.NoUnderline
    ]
    assert wavy == [(2, 5)] and len(formats) == 2  # both are chips, one is marked wrong
    assert box.toPlainText() == "a [BAD] b [GOOD]" and not box.document().isModified()


def test_the_list_offers_the_texts_own_placeholders_first_and_inserts_the_picked_one(qt):
    picker, picked = CTokenPicker("Insert"), []
    picker.picked.connect(picked.append)
    picker.set_tokens(["[GUIDNAME 5]", "[GUIDNAME 5]"], {"AMOUNT": "a number", "TIME": ""})
    texts = [picker.itemText(row) for row in range(picker.count())]
    assert texts == ["Insert", "[GUIDNAME 5]", "", "[AMOUNT]", "[TIME]"]
    assert picker.itemData(3, Qt.ItemDataRole.ToolTipRole) == "a number"
    picker.activated.emit(3)
    assert picked == ["[AMOUNT]"] and picker.currentIndex() == 0
    picker.activated.emit(0)  # the label is no placeholder
    assert picked == ["[AMOUNT]"]
    picker.set_tokens([], {})
    assert not picker.isEnabled()
