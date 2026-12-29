"""The core's inspector kit (``suite.widgets.inspectorkit``), offscreen: the editor a row's ``SEditor`` opens and the text
it writes back, a refused text, the chooser's button, the filter over a tree, the changed mark and the swatch."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QLineEdit,
    QStyleOptionViewItem,
    QTreeWidget,
    QTreeWidgetItem,
)

from annotoolbox.suite.widgets import inspectorkit
from annotoolbox.suite.widgets.inspectorkit import CHOICE, NUMBER, VECTOR, WHOLE, CValueDelegate, SEditor


def _tree() -> tuple[QTreeWidget, CValueDelegate]:
    tree = QTreeWidget()
    tree.setColumnCount(2)
    delegate = CValueDelegate(tree)
    tree.setItemDelegate(delegate)
    return tree, delegate


def _row(tree, name: str, text: str, spec: SEditor | None, parent=None) -> QTreeWidgetItem:
    item = QTreeWidgetItem(parent or tree, [name, text])
    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
    if spec is not None:
        item.setData(1, inspectorkit.EDITOR_ROLE, spec)
    return item


def _edit(tree, delegate, item):
    index = tree.indexFromItem(item, 1)
    editor = delegate.createEditor(tree.viewport(), QStyleOptionViewItem(), index)
    delegate.setEditorData(editor, index)
    return editor, index


def test_each_kind_opens_its_editor_and_writes_the_rows_text(qt):
    tree, delegate = _tree()
    number = _row(tree, "Alpha", "0.25", SEditor(NUMBER))
    editor, index = _edit(tree, delegate, number)
    assert isinstance(editor, QDoubleSpinBox) and editor.value() == 0.25
    editor.setValue(0.5)
    delegate.setModelData(editor, tree.model(), index)
    assert number.text(1) == "0.5"  # no trailing zeros
    whole = _row(tree, "Z", "3", SEditor(WHOLE, low=0, high=9))
    editor, index = _edit(tree, delegate, whole)
    assert isinstance(editor, QDoubleSpinBox) and editor.decimals() == 0  # whole: no decimals to type
    assert (editor.minimum(), editor.maximum(), editor.value()) == (0, 9, 3)
    editor.setValue(7)
    delegate.setModelData(editor, tree.model(), index)
    assert whole.text(1) == "7"
    choice = _row(tree, "Anchor", "4  Center", SEditor(CHOICE, ("0  TopLeft", "4  Center")))
    editor, index = _edit(tree, delegate, choice)
    assert isinstance(editor, QComboBox) and editor.currentText() == "4  Center"
    editor.setCurrentIndex(0)
    delegate.setModelData(editor, tree.model(), index)
    assert choice.text(1) == "0  TopLeft"
    vector = _row(tree, "Position", "10, 20.5, x", SEditor(VECTOR, count=3))
    editor, index = _edit(tree, delegate, vector)
    assert [box.value() for box in editor.m_boxes] == [10.0, 20.5, 0.0]  # what is no number reads as 0
    editor.m_boxes[2].setValue(-3.0)
    delegate.setModelData(editor, tree.model(), index)
    assert vector.text(1) == "10, 20.5, -3"
    plain = _row(tree, "Name", "old", None)  # no spec: Qt's own line
    editor, index = _edit(tree, delegate, plain)
    assert isinstance(editor, QLineEdit)
    editor.setText("new")
    delegate.setModelData(editor, tree.model(), index)
    assert plain.text(1) == "new"
    assert inspectorkit.number_text(2.0) == "2" and inspectorkit.number_text(1e12) == "1e+12"
    assert inspectorkit.numbers_of("1 2", 3) == [1.0, 2.0, 0.0] and inspectorkit.numbers_of("", 1) == [0.0]


def test_a_refused_text_leaves_the_row_and_says_why_and_the_chooser_asks_the_app(qt):
    tree, delegate = _tree()
    item = _row(tree, "Colour", "1, 2, 3", SEditor(has_chooser=True))
    delegate.m_check = lambda _item, text: "" if text.count(",") == 2 else "three numbers"
    refused, chosen, changes = [], [], []
    delegate.rejected.connect(lambda row, text, why: refused.append((row.text(0), text, why)))
    delegate.chooser_asked.connect(lambda row: chosen.append(row.text(0)))
    tree.itemChanged.connect(lambda row, _column: changes.append(row.text(1)))
    editor, index = _edit(tree, delegate, item)
    assert editor.text() == "1, 2, 3" and delegate.m_editor is editor
    editor.set_text("1, 2")
    delegate.setModelData(editor, tree.model(), index)
    assert refused == [("Colour", "1, 2", "three numbers")] and item.text(1) == "1, 2, 3" and changes == []
    editor.m_button.click()
    assert chosen == ["Colour"]
    editor.set_text("4, 5, 6")
    delegate.setModelData(editor, tree.model(), index)
    assert item.text(1) == "4, 5, 6" and changes == ["4, 5, 6"]
    delegate.setModelData(editor, tree.model(), index)  # the same text again: no change is signalled
    assert changes == ["4, 5, 6"]


def test_the_filter_keeps_matching_rows_their_headings_and_a_matching_headings_rows(qt):
    tree, _delegate = _tree()
    layout = _row(tree, "Layout", "", None)
    position, scale = _row(tree, "Position", "10, 20", None, layout), _row(tree, "Scale", "1, 1", None, layout)
    text = _row(tree, "Text", "", None)
    style = _row(tree, "TextStyle", "abc", None, text)
    assert inspectorkit.filter_rows(tree, "pos") == 1
    assert (
        not layout.isHidden()
        and layout.isExpanded()
        and not position.isHidden()
        and scale.isHidden()
        and text.isHidden()
    )
    assert inspectorkit.filter_rows(tree, "text ABC") == 1 and not style.isHidden() and layout.isHidden()  # every word
    assert inspectorkit.filter_rows(tree, "layout") == 1 and not scale.isHidden() and not position.isHidden()
    assert inspectorkit.filter_rows(tree, "nothing-has-this") == 0 and layout.isHidden() and text.isHidden()
    assert inspectorkit.filter_rows(tree, "  ") == 0 and not any(
        row.isHidden() for row in (layout, position, scale, text, style)
    )


def test_a_changed_row_is_bold_with_its_tip_and_a_colour_has_its_swatch(qt):
    tree, _delegate = _tree()
    item = _row(tree, "Alpha", "0.5", SEditor(NUMBER))
    assert not item.font(0).bold()
    inspectorkit.mark_changed(item, "the game's file has 1")
    assert item.font(0).bold() and item.toolTip(0) == "the game's file has 1"
    inspectorkit.set_swatch(item, (10, 20, 30))
    assert item.data(1, Qt.ItemDataRole.DecorationRole) == QColor(10, 20, 30)
    inspectorkit.set_swatch(item, None)
    assert item.data(1, Qt.ItemDataRole.DecorationRole) is None


@pytest.mark.parametrize(
    ("shown", "spec"),
    [
        ("4294967295", SEditor(WHOLE, low=0, high=2**32 - 1)),  # a U32 past what a whole-number box of Qt holds
        ("2147483648", SEditor(WHOLE, low=0, high=2**32 - 1)),
        ("0.123456", SEditor(NUMBER)),  # more decimals than the box shows
        ("1e-07", SEditor(NUMBER)),  # shown as 0 in the box
        ("1.23457e+12", SEditor(NUMBER)),  # past the box's reach
        ("0.123456, 1e-07, 3", SEditor(VECTOR, count=3)),
        ("7  NotInTheList", SEditor(CHOICE, ("0  TopLeft", "4  Center"))),  # a value the list does not offer
        ("not, a, colour", SEditor(has_chooser=True)),
    ],
)
def test_an_editor_opened_and_left_writes_nothing(qt, shown, spec):
    tree, delegate = _tree()
    item = _row(tree, "Value", shown, spec)
    delegate.m_check = lambda _item, _text: "refused"  # nor is an untouched value judged
    changes, refused = [], []
    tree.itemChanged.connect(lambda row, _column: changes.append(row.text(1)))
    delegate.rejected.connect(lambda *found: refused.append(found))
    editor, index = _edit(tree, delegate, item)
    delegate.setModelData(editor, tree.model(), index)  # what leaving the editor does (the focus goes: it commits)
    assert item.text(1) == shown and changes == [] and refused == []


def test_a_whole_number_box_holds_all_of_a_32_bit_value_and_writes_it_whole(qt):
    tree, delegate = _tree()
    item = _row(tree, "Flags", "4294967295", SEditor(WHOLE, low=0, high=2**32 - 1))
    editor, index = _edit(tree, delegate, item)
    assert editor.value() == 2**32 - 1 and editor.maximum() == 2**32 - 1 and editor.decimals() == 0
    editor.setValue(2**31)
    delegate.setModelData(editor, tree.model(), index)
    assert item.text(1) == "2147483648"  # no decimal point, no exponent


def test_changing_one_number_of_a_vector_leaves_the_others_as_they_were_written(qt):
    tree, delegate = _tree()
    item = _row(tree, "Position", "0.123456789, 1e-07, 3", SEditor(VECTOR, count=3))
    editor, index = _edit(tree, delegate, item)
    editor.m_boxes[2].setValue(4.5)
    delegate.setModelData(editor, tree.model(), index)
    assert item.text(1) == "0.123456789, 1e-07, 4.5"
    single = _row(tree, "Alpha", "0.123456789", SEditor(NUMBER))
    editor, index = _edit(tree, delegate, single)
    editor.setValue(0.25)
    editor.setValue(numbers_of("0.123456789")[0])  # typed back to what it was: the row's own text stays
    delegate.setModelData(editor, tree.model(), index)
    assert single.text(1) == "0.123456789"


def numbers_of(text: str) -> list[float]:
    return inspectorkit.numbers_of(text, 1)


def test_the_delegate_forgets_an_editor_qt_destroyed(qt):
    tree, delegate = _tree()
    item = _row(tree, "Name", "old", SEditor())
    editor, index = _edit(tree, delegate, item)
    assert delegate.m_editor is editor
    delegate.destroyEditor(editor, index)
    assert delegate.m_editor is None
    delegate.set_editor_text("late")  # nothing open: nothing written, nothing raised
    other, _index = _edit(tree, delegate, item)
    delegate.destroyEditor(editor, index)  # an editor that is not the open one: the open one stays
    assert delegate.m_editor is other
