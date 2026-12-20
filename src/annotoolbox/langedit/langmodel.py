"""The translation window's table: one row per string id, a column for the id and one for each language shown, the
source language first. A cell of another language than the source is editable in place and carries its state (missing,
changed, the same as the source, much longer, a place that does not match) as a tint, a mark and a tool tip.

``LangModel(doc)``; ``show(codes, source, ids)`` replaces the rows, ``refresh(ident)`` redraws one after an edit. A typed
cell is handed to the ``edited`` signal (code, id, entry) instead of being written, so the window can make it one undo
step.
"""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap

from ..infra.i18n import N_, tr
from .langdoc import LangDoc

TINTS = {
    "problem": QColor(220, 70, 60, 70),
    "missing": QColor(230, 150, 40, 60),
    "same": QColor(120, 120, 200, 55),
    "long": QColor(200, 170, 40, 55),
    "changed": QColor(70, 170, 90, 55),
}
MARKS = {"problem": "✗", "missing": "∅", "same": "=", "long": "↔", "changed": "●"}  # not by colour alone
STATE_NAMES = {
    "problem": N_("translate.state_problem"),
    "missing": N_("translate.state_missing"),
    "same": N_("translate.state_same"),
    "long": N_("translate.state_long"),
    "changed": N_("translate.state_changed"),
}
CELL_LIMIT = 160  # characters of a text a cell draws; the tool tip has the whole text
_g_icons: dict[str, QIcon] = {}


def mark_icon(state: str) -> QIcon:
    """The small mark of a cell state (a glyph on its tint), made once."""
    if state not in _g_icons:
        pixmap = QPixmap(16, 16)
        pixmap.fill(QColor(TINTS[state].red(), TINTS[state].green(), TINTS[state].blue(), 140))
        painter = QPainter(pixmap)
        painter.setFont(QFont(painter.font().family(), 9, QFont.Weight.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, MARKS[state])
        painter.end()
        _g_icons[state] = QIcon(pixmap)
    return _g_icons[state]


class LangModel(QAbstractTableModel):
    edited = Signal(str, str, object)  # (language, id, the entry typed): the window turns it into an undo step

    def __init__(self, doc: LangDoc, parent=None) -> None:
        super().__init__(parent)
        self.doc, self.codes, self.source, self.ids = doc, [], "", []
        self.is_source_editable = False

    def show(self, codes: list[str], source: str, ids: list[str]) -> None:
        self.beginResetModel()
        self.codes, self.source, self.ids = list(codes), source, ids
        self.endResetModel()

    def ident_at(self, row: int) -> str:
        return self.ids[row] if 0 <= row < len(self.ids) else ""

    def code_at(self, column: int) -> str:
        """The language of a column ("" for the id column)."""
        return self.codes[column - 1] if 1 <= column <= len(self.codes) else ""

    def column_of(self, code: str) -> int:
        return self.codes.index(code) + 1 if code in self.codes else -1

    def row_of(self, ident: str) -> int:
        try:
            return self.ids.index(ident)
        except ValueError:
            return -1

    def refresh(self, ident: str) -> None:
        row = self.row_of(ident)
        if row >= 0:
            self.dataChanged.emit(self.index(row, 0), self.index(row, self.columnCount() - 1))

    def refresh_header(self) -> None:
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, self.columnCount() - 1)

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: B008  (Qt's signature)
        return 0 if parent.isValid() else len(self.ids)

    def columnCount(self, parent=QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self.codes) + 1

    def flags(self, index):
        flags = super().flags(index)
        code = self.code_at(index.column()) if index.isValid() else ""
        if code and (code != self.source or self.is_source_editable):
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole or orientation != Qt.Orientation.Horizontal:
            return None
        code = self.code_at(section)
        if not code:
            return tr("translate.col_id")
        name = self.doc.title(code) + (" *" if code in self.doc.dirty() else "")
        return tr("translate.col_source", name=name) if code == self.source else name

    def state_line(self, code: str, ident: str) -> str:
        return ", ".join(tr(STATE_NAMES[state]) for state in self.doc.cell_states(code, ident, self.source))

    def tooltip(self, code: str, ident: str) -> str:
        lines = [self.doc.text_line(code, ident)[:1500]]
        if code != self.source:
            lines += [tr(STATE_NAMES[state]) for state in self.doc.cell_states(code, ident, self.source)]
            lines += [problem.message for problem in self.doc.problems(code, ident)]
        return "\n".join(line for line in lines if line)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        ident, code = self.ids[index.row()], self.code_at(index.column())
        if not code:  # the id column
            if role == Qt.ItemDataRole.DisplayRole:
                return ident
            return (
                ident + ("\n" + tr("translate.unused_id") if self.doc.is_unused(ident) else "")
                if role == Qt.ItemDataRole.ToolTipRole
                else None
            )
        states = self.doc.cell_states(code, ident, self.source)
        if role == Qt.ItemDataRole.DisplayRole:
            return self.doc.text_line(code, ident)[:CELL_LIMIT]
        if role == Qt.ItemDataRole.EditRole:
            return self.doc.text_line(code, ident)
        if role == Qt.ItemDataRole.ToolTipRole:
            return self.tooltip(code, ident)
        if role == Qt.ItemDataRole.BackgroundRole:
            return TINTS[states[0]] if states else None
        if role == Qt.ItemDataRole.DecorationRole:
            return mark_icon(states[0]) if states else None
        if role == Qt.ItemDataRole.AccessibleDescriptionRole:
            return self.state_line(code, ident)
        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole) -> bool:
        code = self.code_at(index.column()) if index.isValid() else ""
        if role != Qt.ItemDataRole.EditRole or not code:
            return False
        ident = self.ids[index.row()]
        entry = self.doc.entry_of_line(ident, str(value))
        if entry in ("", ["", ""]):
            entry = None  # an empty cell takes the text out
        if entry != self.doc.text(code, ident):
            self.edited.emit(code, ident, entry)
        return True
