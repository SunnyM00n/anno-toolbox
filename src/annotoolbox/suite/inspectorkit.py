"""An inspector's parts for any app (Qt): a typed editor for each value of a tree of rows, a filter over the rows, the
mark of a value that was changed, a colour's swatch.

A row says how its value is edited with an ``SEditor`` under ``EDITOR_ROLE``; ``CValueDelegate`` then opens a number
box, a list of choices, boxes for a vector, or a line with a chooser button, and writes the value back as the text
the row shows; an editor that is opened and left untouched writes nothing. ``filter_rows`` hides what a search
does not find; ``mark_changed`` and ``set_swatch`` dress a row. docs/tool-suite.md, "The inspector kit".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLineEdit,
    QStyledItemDelegate,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from ..infra.i18n import tr

EDITOR_ROLE = Qt.ItemDataRole.UserRole + 20  # a row's ``SEditor``, on the column its value stands in
NUMBER, WHOLE, CHOICE, VECTOR, TEXT = "number", "whole", "choice", "vector", "text"
DECIMALS = 6  # of a number box [I]: as many as a row shows of a number
REACH = 1.0e9  # a number box takes values up to this either way [I]
OPENED = "openedText"  # an editor's property: the text it held when it was filled from its row


@dataclass(frozen=True)
class SEditor:
    """How a row's value is edited. ``kind``: ``NUMBER``, ``WHOLE``, ``CHOICE`` (``choices``: the texts a row may
    show), ``VECTOR`` (``count`` numbers, written "x, y, z"), ``TEXT``. ``has_chooser``: a button beside the line
    that asks the app for a value (a colour, a file)."""

    kind: str = TEXT
    choices: tuple[str, ...] = ()
    count: int = 0
    has_chooser: bool = False
    low: float = -REACH
    high: float = REACH


def number_text(value: float) -> str:
    """A number as a row shows it: no trailing zeros, no exponent for the sizes an interface has."""
    return f"{value:.{DECIMALS}f}".rstrip("0").rstrip(".") if abs(value) < REACH else f"{value:g}"


def numbers_of(text: str, count: int) -> list[float]:
    """The numbers of "x, y, z" (commas or spaces), ``count`` of them: missing ones are 0, what is no number too."""
    found = []
    for part in text.replace(",", " ").split():
        try:
            found.append(float(part))
        except ValueError:
            found.append(0.0)
    return (found + [0.0] * count)[:count]


class _CNumber(QDoubleSpinBox):
    """A number box that remembers the text it was filled from: while its number is the one it was filled with, it
    gives that text back, so a value the box cannot show exactly (more decimals, a number past its reach) is not
    rounded by being looked at. ``decimals`` 0: a whole number, up to 32 bits without a sign."""

    def __init__(self, parent, low: float, high: float, decimals: int = DECIMALS) -> None:
        super().__init__(parent)
        self.setDecimals(decimals)
        self.setRange(low, high)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)  # typed, or the wheel and the arrow keys
        self.setKeyboardTracking(False)
        self.m_source, self.m_filled = "", self.value()

    def fill(self, source: str) -> None:
        """Show the number ``source`` writes (what is no number: 0) and remember how it was written."""
        self.setValue(numbers_of(source, 1)[0])
        self.m_source, self.m_filled = source.strip() or "0", self.value()

    def row_text(self) -> str:
        """The number as its row writes it: as it was written while untouched, else as the box holds it."""
        if self.value() == self.m_filled:
            return self.m_source
        return str(round(self.value())) if self.decimals() == 0 else number_text(self.value())


class _CVector(QWidget):
    """``count`` number boxes in a row."""

    def __init__(self, parent, count: int) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(1)
        self.m_boxes = [_CNumber(self, -REACH, REACH) for _index in range(count)]
        for box in self.m_boxes:
            row.addWidget(box)
        self.setFocusProxy(self.m_boxes[0])
        self.setAutoFillBackground(True)

    def text(self) -> str:
        return ", ".join(box.row_text() for box in self.m_boxes)

    def set_text(self, text: str) -> None:
        parts = text.replace(",", " ").split()
        for box, part in zip(self.m_boxes, parts + [""] * len(self.m_boxes), strict=False):
            box.fill(part)


class _CChosen(QWidget):
    """A line of text with a button that asks the app for a value."""

    def __init__(self, parent, asked: Callable[[], None]) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(1)
        self.m_line = QLineEdit(self)
        self.m_button = QToolButton(self)
        self.m_button.setText("…")  # i18n: ok (a sign)
        self.m_button.setAccessibleName(tr("common.choose"))
        self.m_button.setToolTip(tr("common.choose"))
        self.m_button.clicked.connect(lambda _checked=False: asked())
        row.addWidget(self.m_line, 1)
        row.addWidget(self.m_button)
        self.setFocusProxy(self.m_line)
        self.setAutoFillBackground(True)

    def text(self) -> str:
        return self.m_line.text()

    def set_text(self, text: str) -> None:
        self.m_line.setText(text)


class CValueDelegate(QStyledItemDelegate):
    """The editors of a tree's value column. ``chooser_asked(item)``: the button beside a line was pressed;
    ``rejected(item, text, why)``: ``m_check`` refused what was typed (the row keeps its value)."""

    chooser_asked = Signal(object)
    rejected = Signal(object, str, str)

    def __init__(self, tree: QTreeWidget, column: int = 1) -> None:
        super().__init__(tree)
        self.m_tree, self.m_column = tree, column
        self.m_check: Callable[[QTreeWidgetItem, str], str] | None = (
            None  # "" for a text the row may take, else why not
        )
        self.m_editor: QWidget | None = None  # the editor open now (the app may write into it)

    def createEditor(self, parent, option, index):
        spec = index.data(EDITOR_ROLE)
        item = self.m_tree.itemFromIndex(index)
        if not isinstance(spec, SEditor) or index.column() != self.m_column:
            editor = super().createEditor(parent, option, index)
        elif spec.kind == NUMBER:
            editor = _CNumber(parent, spec.low, spec.high)
        elif spec.kind == WHOLE:  # not Qt's whole-number box: that one ends at 2**31 - 1
            editor = _CNumber(parent, spec.low, spec.high, decimals=0)
        elif spec.kind == CHOICE:
            editor = QComboBox(parent)
            editor.addItems(list(spec.choices))
        elif spec.kind == VECTOR:
            editor = _CVector(parent, spec.count)
        elif spec.has_chooser:
            editor = _CChosen(parent, lambda: self.chooser_asked.emit(item))
        else:
            editor = QLineEdit(parent)
        self.m_editor = editor
        return editor

    def setEditorData(self, editor, index) -> None:
        text = str(index.data(Qt.ItemDataRole.EditRole) or "")
        if isinstance(editor, _CNumber):
            editor.fill(text)
        elif isinstance(editor, QComboBox):
            at = editor.findText(text)
            editor.setCurrentIndex(
                at if at >= 0 else editor.findText(text.split("  ")[0], Qt.MatchFlag.MatchStartsWith)
            )
        elif isinstance(editor, (_CVector, _CChosen)):
            editor.set_text(text)
        else:
            super().setEditorData(editor, index)
        editor.setProperty(OPENED, self.text_of(editor))  # leaving the editor untouched writes nothing

    def destroyEditor(self, editor, index) -> None:
        if editor is self.m_editor:
            self.m_editor = None  # Qt deletes it: nothing is written into it any more
        super().destroyEditor(editor, index)

    def text_of(self, editor) -> str | None:
        """What an editor holds, as the row's text (None: an editor of Qt's own, which writes itself)."""
        if isinstance(editor, _CNumber):
            return editor.row_text()
        if isinstance(editor, QComboBox):
            return editor.currentText()
        if isinstance(editor, (_CVector, _CChosen, QLineEdit)):
            return editor.text()
        return None

    def set_editor_text(self, text: str) -> None:
        """Write ``text`` into the editor that is open (a refused text shown again to be corrected)."""
        editor = self.m_editor
        if isinstance(editor, (_CVector, _CChosen)):
            editor.set_text(text)
        elif isinstance(editor, QLineEdit):
            editor.setText(text)

    def setModelData(self, editor, model, index) -> None:
        text = self.text_of(editor)
        if text is None:
            super().setModelData(editor, model, index)
            return
        if text == editor.property(OPENED):  # opened and left: the row keeps the text it has, unjudged
            return
        item = self.m_tree.itemFromIndex(index)
        why = self.m_check(item, text) if self.m_check is not None else ""
        if why:
            self.rejected.emit(item, text, why)
        elif text != str(index.data(Qt.ItemDataRole.EditRole) or ""):
            model.setData(index, text, Qt.ItemDataRole.EditRole)

    def eventFilter(self, editor, event) -> bool:
        # a click on the chooser's button or a second box takes the focus inside the editor: it stays open
        if event.type() == QEvent.Type.FocusOut and isinstance(editor, (_CVector, _CChosen)):
            focus = editor.window().focusWidget() if editor.window() is not None else None
            if focus is not None and editor.isAncestorOf(focus):
                return False
        return super().eventFilter(editor, event)


def filter_rows(tree: QTreeWidget, text: str, columns: tuple[int, ...] = (0, 1)) -> int:
    """Show only the rows whose text holds every word of ``text`` (in ``columns``), with the rows above them; a
    heading that matches keeps all its rows. Empty text shows everything. The number of matching rows."""
    words = text.lower().split()

    def visit(item: QTreeWidgetItem, is_kept: bool) -> int:
        own = " ".join(item.text(column) for column in columns).lower()
        is_match = bool(words) and all(word in own for word in words)
        below = [item.child(index) for index in range(item.childCount())]
        found = sum(visit(child, is_kept or is_match) for child in below if child is not None)
        item.setHidden(bool(words) and not (is_match or is_kept or found))
        if words and found:
            item.setExpanded(True)
        return found + int(is_match)

    tops = [tree.topLevelItem(index) for index in range(tree.topLevelItemCount())]
    return sum(visit(top, False) for top in tops if top is not None)


def mark_changed(item: QTreeWidgetItem, tip: str, column: int = 0) -> None:
    """Dress a row whose value is not the original's: its name bold, ``tip`` on it."""
    font = item.font(column)
    font.setBold(True)
    item.setFont(column, font)
    item.setToolTip(column, tip)


def set_swatch(item: QTreeWidgetItem, rgb: tuple[int, int, int] | None, column: int = 1) -> None:
    """A colour's small square before its numbers (None: none)."""
    item.setData(column, Qt.ItemDataRole.DecorationRole, QColor(*rgb) if rgb is not None else None)
