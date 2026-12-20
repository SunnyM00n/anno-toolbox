"""What the translation table does beyond showing cells: the keyboard flow of editing and the undo step of a cell.

In the table Enter commits a cell and edits the cell below it, Tab and Shift+Tab move to the next and the previous
editable cell, Esc leaves a cell as it was, and Enter on a cell that is not being edited starts editing it.
``CCellEdit`` is one undo step: one cell, or (``macro``) a whole import.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtGui import QUndoCommand
from PySide6.QtWidgets import QAbstractItemDelegate, QAbstractItemView, QTableView

from ..infra import i18n
from .langdoc import LangDoc


class CCellEdit(QUndoCommand):
    """One cell set to a new entry (None: the text taken out); ``after`` tells the window to redraw."""

    def __init__(
        self, doc: LangDoc, code: str, ident: str, new: i18n.Entry | None, label: str, after: Callable[[str], None]
    ) -> None:
        super().__init__(label)
        self.doc, self.code, self.ident, self.new, self.after = doc, code, ident, new, after
        self.old = doc.text(code, ident)

    def redo(self) -> None:
        self.doc.set_text(self.code, self.ident, self.new)
        self.after(self.ident)

    def undo(self) -> None:
        self.doc.set_text(self.code, self.ident, self.old)
        self.after(self.ident)


class CLangTable(QTableView):
    """The cells table: single cells, edited in place, with the keyboard flow of a spreadsheet."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.SelectedClicked
        )
        self.setTabKeyNavigation(True)
        self.setWordWrap(False)
        self.verticalHeader().hide()
        self.setAlternatingRowColors(True)
        self.setAccessibleName("translations")

    def is_editable(self, index: QModelIndex) -> bool:
        return bool(index.isValid() and index.flags() & Qt.ItemFlag.ItemIsEditable)

    def closeEditor(self, editor, hint) -> None:
        """Enter (``SubmitModelCache``) commits and goes on to the cell below; Tab and Shift+Tab are the view's own,
        but pass over the cells that cannot be edited."""
        here = self.currentIndex()
        if hint == QAbstractItemDelegate.EndEditHint.SubmitModelCache:
            super().closeEditor(editor, QAbstractItemDelegate.EndEditHint.NoHint)
            below = self.model().index(here.row() + 1, here.column())
            if self.is_editable(below):
                self.setCurrentIndex(below)
                self.edit(below)
            return
        super().closeEditor(editor, hint)
        if hint in (
            QAbstractItemDelegate.EndEditHint.EditNextItem,
            QAbstractItemDelegate.EndEditHint.EditPreviousItem,
        ):
            self._edit_editable(forward=hint == QAbstractItemDelegate.EndEditHint.EditNextItem)

    def _edit_editable(self, forward: bool) -> None:
        """After a Tab: if the cell the view moved to cannot be edited, go on in the same direction to one that can."""
        model = self.model()
        index = self.currentIndex()
        step = 1 if forward else -1
        for _ in range(model.rowCount() * model.columnCount()):
            if self.is_editable(index):
                if self.state() != QAbstractItemView.State.EditingState:
                    self.edit(index)
                return
            column = index.column() + step
            row = index.row()
            if column >= model.columnCount() or column < 0:
                row += step
                column = 0 if forward else model.columnCount() - 1
            if not 0 <= row < model.rowCount():
                return
            index = model.index(row, column)
            self.setCurrentIndex(index)

    def keyPressEvent(self, event) -> None:
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self.state() != QAbstractItemView.State.EditingState
            and self.is_editable(self.currentIndex())
        ):
            self.edit(self.currentIndex())
            return
        super().keyPressEvent(event)
