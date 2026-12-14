"""What every app window of the Toolbox has in common beyond its docks (Qt): Undo and Redo that name what they
take back, "go to an item by its name" (Ctrl+P), and the status bar's parts in their fixed order on the right.

``label_undo(undo_action, redo_action, stack)`` names the two Edit entries after the stack's next steps;
``go_to(window, title, rows)`` asks for an item by name; ``CStatusParts(window)`` holds the problems count and the
progress with its Stop; ``CCentralChoice`` hides an app's own game box inside the Toolbox. docs/tool-suite.md, "The window kit".
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QPushButton, QToolBar, QToolButton, QWidget

from ..infra.i18n import tr, trn
from . import widgets
from .undo import CUndoStack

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


def view_bar(window, name: str, title: str, entries) -> QToolBar:
    """An app's one-row view tool bar from entries its View menu has: an action as a button, a submenu as a button
    that opens it. ``name`` is the bar's fixed object name. Every entry stays in the menu."""
    bar = widgets.fixed_tool_bar(title, window, name)
    for entry in entries:
        if isinstance(entry, QMenu):
            button = QToolButton()
            button.setText(entry.title().replace("&", ""))
            button.setMenu(entry)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            bar.addWidget(button)
        else:
            bar.addAction(entry)
    window.addToolBar(bar)
    return bar


def progress_place(window) -> QWidget:
    """The status bar's place for running jobs: a row at the right end, made where it is first asked for. A window
    with parts that are always there (the shaders, the game link) asks for it before it adds them, so progress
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


def to_progress_place(window, part: QWidget) -> None:
    """Move a status bar part that shows a running job into the bar's place for progress (``progress_place``). It
    stays shown or hidden as it was."""
    was_hidden = part.isHidden()
    window.statusBar().removeWidget(part)  # (it hides the part)
    row = progress_place(window).layout()
    if row is not None:  # (it always has its row; said for the type checker)
        row.addWidget(part)
    part.setVisible(not was_hidden)


class CCentralChoice(QObject):
    """One place for the game: an app's own game box (``parts``: its tool bar's actions, or widgets) is shown only
    while the app's window stands alone. As a page of the Toolbox the game is chosen in File > Open game, which
    every app follows (``gamesync``); the box is kept in step all the same, hidden."""

    def __init__(self, window, parts) -> None:
        super().__init__(window)
        self.m_window, self.m_parts = window, list(parts)
        window.installEventFilter(self)
        self.apply()

    def apply(self) -> None:
        for part in self.m_parts:
            part.setVisible(self.m_window.isWindow())

    def eventFilter(self, watched, event) -> bool:
        window = getattr(self, "m_window", None)  # gone while the window is being torn down
        if window is not None and watched is window and event.type() in (QEvent.Type.ParentChange, QEvent.Type.Show):
            self.apply()
        return False


class CStatusParts(QWidget):
    """The right end of an app's status bar, in the order every app keeps: the problems count (a button that shows
    them), then the progress of a running job with its Stop. ``problems_asked``: the count was clicked."""

    problems_asked = Signal()

    def __init__(self, window) -> None:
        super().__init__(window)
        self.m_problems = QPushButton()
        self.m_problems.setFlat(True)
        self.m_problems.clicked.connect(lambda _checked=False: self.problems_asked.emit())
        self.m_progress = QLabel()
        self.m_stop = QPushButton(tr("common.stop"))
        self._m_stop: Callable[[], None] | None = None
        self.m_stop.clicked.connect(lambda _checked=False: self._m_stop() if self._m_stop is not None else None)
        bar = window.statusBar()
        for part in (self.m_problems, self.m_progress, self.m_stop):
            bar.addPermanentWidget(part)
            part.hide()

    def set_problems(self, count: int) -> None:
        """Show how many problems the open document has (none: the part goes)."""
        self.m_problems.setText(trn("common.problems_n", count))
        self.m_problems.setAccessibleName(self.m_problems.text())
        self.m_problems.setVisible(count > 0)

    def start(self, text: str, stop: Callable[[], None] | None = None) -> None:
        """A job runs: ``text`` says which; with ``stop`` a Stop button ends it."""
        self.m_progress.setText(text)
        self.m_progress.show()
        self._m_stop = stop
        self.m_stop.setVisible(stop is not None)

    def finish(self) -> None:
        """The job is done or stopped: its text and its Stop go."""
        self._m_stop = None
        self.m_progress.hide()
        self.m_stop.hide()
