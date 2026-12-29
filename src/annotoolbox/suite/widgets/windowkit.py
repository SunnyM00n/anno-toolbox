"""What every app window of the Toolbox has in common beyond its docks (Qt): Undo and Redo that name what they
take back, "go to an item by its name" (Ctrl+P), and the status bar's parts in their fixed order on the right.

``label_undo(undo_action, redo_action, stack)`` names the two Edit entries after the stack's next steps;
``go_to(window, title, rows)`` asks for an item by name, ``go_to_action`` puts it into a menu with its key;
``CStatusParts(window)`` holds the problems count and keeps the place of the progress; ``CCentralChoice`` hides an app's
own game box inside the Toolbox. docs/tool-suite.md, "The window kit".
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QHBoxLayout, QMenu, QPushButton, QWidget

from ...infra.i18n import tr, trn
from ..document.undo import CUndoStack
from . import notify, widgets

GO_TO_KEY = "Ctrl+P"  # go to an item by its name, in every app (the Toolbox's UX standard)
GO_TO_SIZE_PX = (520, 600)
PROGRESS_PLACE = "progressPlace"  # the object name of the status bar's row for running jobs


def undo_texts(stack: CUndoStack | None) -> tuple[str, str]:
    """The texts of Undo and Redo for a stack: each names the step it would take ("Undo move Title"), the plain word
    where there is none."""
    undo, redo = tr("common.undo"), tr("common.redo")
    if stack is None:
        return undo, redo
    labels = [label.replace("&", "&&") for label in stack.labels()]  # a label's ampersand is no access key
    if stack.m_index:
        undo = tr("common.undo_what", what=labels[stack.m_index - 1])
    if stack.m_index < len(labels):
        redo = tr("common.redo_what", what=labels[stack.m_index])
    return undo, redo


def label_undo(undo_action: QAction, redo_action: QAction, stack: CUndoStack | None) -> None:
    """Name and enable Edit > Undo and Redo after ``stack`` (None: no document): what each would take back or do
    again."""
    undo, redo = undo_texts(stack)
    undo_action.setText(undo)
    redo_action.setText(redo)
    undo_action.setEnabled(bool(stack and stack.m_index))
    redo_action.setEnabled(bool(stack and stack.m_index < len(stack.m_commands)))


def go_to(window, title: str, rows: Callable[[str], list[tuple[str, object]]], placeholder: str = "") -> object | None:
    """Ask for an item by its name: a list with a search over ``rows(query)`` (the text shown, the value); the value
    chosen, None when cancelled."""
    return widgets.pick_from_list(window, title, "", rows, size_px=GO_TO_SIZE_PX, placeholder=placeholder)


def go_to_action(
    window, menu: QMenu, title: str, rows: Callable[[str], list[tuple[str, object]]], picked: Callable[..., object],
    placeholder: str = "",
) -> QAction:  # fmt: skip
    """The "Go to…" entry of ``menu`` with the key every app shares: it asks with ``go_to`` and calls ``picked(value)``
    for the value chosen (nothing when cancelled)."""

    def ask() -> None:
        value = go_to(window, title, rows, placeholder)
        if value is not None:
            picked(value)

    action = QAction(tr("common.go_to_menu"), menu)
    action.setShortcut(QKeySequence(GO_TO_KEY))
    action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
    action.triggered.connect(lambda _checked=False: ask())
    menu.addAction(action)
    return action


def progress_place(window) -> QWidget:
    """The status bar's place for running jobs: a row at the right end, made where it is first asked for. A window
    with parts that are always there (the shaders, the live link) asks for it before it adds them, so progress
    stands left of them, the Toolbox's order."""
    bar = window.statusBar()
    place = bar.findChild(QWidget, PROGRESS_PLACE)
    if place is None:
        place = QWidget()
        place.setObjectName(PROGRESS_PLACE)
        row = QHBoxLayout(place)
        row.setContentsMargins(0, 0, 0, 0)
        bar.addPermanentWidget(place)
    return place


def tasks_of(window) -> notify.CTasks:
    """The running jobs of ``window`` (``notify.CTasks``) with their place in its status bar, made on the first ask."""
    tasks = getattr(window, "m_tasks", None)
    if tasks is None:
        tasks = notify.CTasks(window)
        window.m_tasks = tasks
        row = progress_place(window).layout()
        if row is not None:
            row.addWidget(notify.CTaskSlot(tasks))
    return tasks


def to_progress_place(window, part: QWidget) -> None:
    """Move a status bar part that shows a running job into the bar's place for progress (``progress_place``). It
    stays shown or hidden as it was."""
    was_hidden = part.isHidden()
    window.statusBar().removeWidget(part)  # (it hides the part)
    row = progress_place(window).layout()
    if row is not None:  # (it always has its row; said for the type checker)
        row.addWidget(part)
    part.setVisible(not was_hidden)


class CStatusParts(QWidget):
    """The right end of an app's status bar, in the order every app keeps: the problems count (a button that shows
    them), then the place of the progress of a running job (``notify``'s task slot: the jobs report through
    ``CBackground``). ``problems_asked``: the count was clicked."""

    problems_asked = Signal()

    def __init__(self, window) -> None:
        super().__init__(window)
        self.m_window = window
        self.m_problems = QPushButton()
        self.m_problems.setFlat(True)
        self.m_problems.clicked.connect(lambda _checked=False: self.problems_asked.emit())
        window.statusBar().addPermanentWidget(self.m_problems)
        self.m_problems.hide()
        tasks_of(window)  # the progress goes where every window's jobs go, right of the count

    def set_problems(self, count: int) -> None:
        """Show how many problems the open document has (none: the part goes)."""
        self.m_problems.setText(trn("common.problems_n", count))
        self.m_problems.setAccessibleName(self.m_problems.text())
        self.m_problems.setVisible(count > 0)
