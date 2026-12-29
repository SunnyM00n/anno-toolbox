"""The Conflicts tab's table, and the Dropped tab's list. ``CConflictTable.set_conflicts`` fills the table (a model that
reads a row's text only when the view shows it, so no conflict is left out), a double click on a row says which target it
is about (``opened``). ``docs/apps/mod-diff.md`` "The views".
"""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QPlainTextEdit, QTableView

from ..infra.i18n import N_, tr, trn
from .model import (
    ADDED,
    ASSET,
    BLOCK,
    BYTES,
    CONFLICT,
    DUPLICATE,
    FILE,
    GONE,
    LATE_PHASE,
    NAME_ORDER,
    NOTED,
    ORDER,
    OVERLAP,
    REMOVED,
    SET_VALUE,
    VALUE,
    VALUES,
    SConflict,
)

KINDS = {
    VALUE: N_("moddiff.same_value"), BLOCK: N_("ui.block"), GONE: N_("moddiff.removed_used"), DUPLICATE: N_("moddiff.added_twice"),
    FILE: N_("moddiff.same_file"), ASSET: N_("moddiff.same_asset"),
}  # fmt: skip
NO_PARENT = QModelIndex()  # the default parent of a model's questions: the top level
LEVELS = {CONFLICT: N_("moddiff.conflict"), OVERLAP: N_("moddiff.overlap")}
# ``LoadAfter`` is the loader's own word and stays
DECIDED = {
    LATE_PHASE: N_("moddiff.late_phase"),
    NAME_ORDER: N_("moddiff.name_order"),
    ORDER: N_("moddiff.load_order"),
}
NOTE_WORDS = {ADDED: N_("moddiff.added"), REMOVED: N_("moddiff.removed"), SET_VALUE: N_("moddiff.set_value")}
NOTE_UNITS = (VALUES, BYTES)
HEADERS = (
    N_("common.level"),
    N_("ui.kind"),
    N_("common.target"),
    N_("islands.path"),
    N_("moddiff.mods_values_load_order"),
    N_("moddiff.winner"),
    N_("moddiff.decided_by"),
)


def shown_value(kind: str, value: str | None) -> str:
    """One mod's value of a conflict of ``kind``: the game's data as it is (none: ``-``), a note of ours (``added``,
    ``3 value(s)``, ``12 bytes``) in the interface's language."""
    if value is None:
        return "-"
    if kind not in NOTED:
        return value
    if value in NOTE_WORDS:
        word = tr(NOTE_WORDS[value])  # the table's own capital is dropped: the value follows ``mod: ``
        return word[:1].lower() + word[1:]
    count, _, unit = value.partition(" ")
    if unit not in NOTE_UNITS or not count.isdigit():
        return value
    if unit == VALUES:
        return trn("moddiff.n_values", int(count), shown=count)
    return trn("viewer.n_bytes", int(count), shown=count)


def values_text(conflict: SConflict) -> str:
    """Each mod's value in load order: ``mod: value`` joined by a semicolon (removed: ``-``)."""
    shown = (shown_value(conflict.kind, value) for value in conflict.values)
    return "; ".join(f"{mod}: {value}" for mod, value in zip(conflict.mods, shown, strict=True))


def cells(conflict: SConflict) -> list[str]:
    """The seven columns of one conflict."""
    target = conflict.file if not conflict.key else f"{conflict.key} {conflict.name}".strip()
    return [
        tr(LEVELS.get(conflict.level, conflict.level)),
        tr(KINDS[conflict.kind]),
        target,
        conflict.path,
        values_text(conflict),
        conflict.winner,
        tr(DECIDED[conflict.decided]) if conflict.decided in DECIDED else conflict.decided,
    ]


class CConflictModel(QAbstractTableModel):
    def __init__(self) -> None:
        super().__init__()
        self.m_found: list[SConflict] = []

    def set_conflicts(self, conflicts: list[SConflict]) -> None:
        self.beginResetModel()
        self.m_found = conflicts
        self.endResetModel()

    def rowCount(self, parent=NO_PARENT) -> int:
        return 0 if parent.isValid() else len(self.m_found)

    def columnCount(self, parent=NO_PARENT) -> int:
        return 0 if parent.isValid() else len(HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return tr(HEADERS[section])
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return None
        return cells(self.m_found[index.row()])[index.column()]


class CConflictTable(QTableView):
    opened = Signal(str, str)  # the file and the key of the row's target

    def __init__(self) -> None:
        super().__init__()
        self.m_model = CConflictModel()
        self.setModel(self.m_model)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setDefaultSectionSize(22)
        self.setColumnWidth(2, 260)
        self.setColumnWidth(3, 240)
        self.setColumnWidth(4, 360)
        self.doubleClicked.connect(self._open)

    @property
    def found(self) -> list[SConflict]:
        return self.m_model.m_found

    def set_conflicts(self, conflicts: list[SConflict]) -> None:
        self.m_model.set_conflicts(conflicts)

    def _open(self, index: QModelIndex) -> None:
        if 0 <= index.row() < len(self.found):
            self.opened.emit(self.found[index.row()].file, self.found[index.row()].key)


class CDroppedList(QPlainTextEdit):
    """What the loader would log or skip, one line each."""

    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

    def set_lines(self, dropped: list[str], notes: list[str]) -> None:
        self.setPlainText("\n".join([*dropped, *notes]) or tr("moddiff.nothing_loader_drop"))
