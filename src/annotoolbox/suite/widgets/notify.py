"""Notifications and progress, one model for every app (Qt): what the person is told and what is running.

Three kinds of message, by how long they matter. ``CNotices.post`` is a persistent state (an InfoBar: severity, what
and why, an action, Details, dismiss) shown until it is dismissed or replaced by a note of the same key; ``say`` is a
transient result for the status bar; both are kept in the history that an Output panel lists. A decision or a failure
that blocks is still a dialog (``dialogs``). ``CTasks`` is the running jobs: ``CTaskSlot`` shows the oldest one in
the status bar once it has run for ``IN_PLACE_S`` seconds and offers Stop after ``STOP_S``.
``CInfoBarRegion`` shows the notes under the command bar. docs/ux-design.md, "Notifications" and "Progress".
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import cast

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPalette, QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...infra.i18n import tr
from ..look import theme

SEVERITIES = ("info", "success", "warning", "error")
HISTORY_MAX = 200
IN_PLACE_S = 1.0  # a job shorter than this shows nothing
STOP_S = 5.0  # a job longer than this offers Stop (when it can be stopped)
POLL_MS = 250
KEEP = object()  # "leave as it is" for a job's fraction (None means: no measure)


@dataclass(frozen=True)
class SNote:
    """One message. ``key`` makes a note replace an earlier one of the same key; ``action`` is the label of the button
    that calls ``on_action``; ``detail`` is shown on request."""

    key: str
    severity: str
    text: str
    detail: str = ""
    action: str = ""
    on_action: Callable[[], None] | None = None

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"unknown severity {self.severity!r}")


class CNotices(QObject):
    """The notes of a window: the ones shown as InfoBars, the last transient line, and the history of both."""

    changed = Signal()  # the InfoBars changed
    said = Signal(str)  # a transient result
    recorded = Signal()  # the history grew

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.m_bars: list[SNote] = []
        self.m_history: list[SNote] = []

    def post(self, note: SNote) -> None:
        """Show a persistent note (an earlier note of its key is replaced) and keep it in the history."""
        self.m_bars = [*(each for each in self.m_bars if each.key != note.key), note]
        self._remember(note)
        self.changed.emit()

    def dismiss(self, key: str) -> None:
        before = len(self.m_bars)
        self.m_bars = [each for each in self.m_bars if each.key != key]
        if len(self.m_bars) != before:
            self.changed.emit()

    def say(self, text: str, severity: str = "info") -> None:
        """A transient result: the status bar shows it until the next one; the history keeps it."""
        self._remember(SNote("", severity, text))
        self.said.emit(text)

    def bars(self) -> list[SNote]:
        """The notes now shown, the most severe first (the order of posting within a severity)."""
        return sorted(self.m_bars, key=lambda note: -SEVERITIES.index(note.severity))

    def history(self) -> list[SNote]:
        return list(self.m_history)

    def _remember(self, note: SNote) -> None:
        self.m_history = [*self.m_history, note][-HISTORY_MAX:]
        self.recorded.emit()


def history_line(note: SNote) -> str:
    """One line of the Output: the severity, the text and, after a dash, the detail."""
    line = f"[{note.severity}] {note.text}"
    return f"{line} - {note.detail}" if note.detail else line


class COutputPanel(QPlainTextEdit):
    """The history of a ``CNotices`` as read-only text, newest last; the Output dock holds it."""

    def __init__(self, notices: CNotices, parent=None) -> None:
        super().__init__(parent)
        self.m_notices = notices
        self.setReadOnly(True)
        self.setAccessibleName(tr("notify.output"))
        notices.recorded.connect(self.refill)
        self.refill()

    def refill(self) -> None:
        self.setPlainText("\n".join(history_line(note) for note in self.m_notices.history()))
        self.moveCursor(QTextCursor.MoveOperation.End)


def _severity_color(severity: str) -> str:
    colors = theme.colors()
    return {"error": colors["danger"], "warning": colors["warning"]}.get(severity, colors["accent"])


class CInfoBar(QFrame):
    """One note as a bar: a stripe in the severity's colour, the text, Details when there is one, the action and a
    dismiss button. The bar is a ``dismissed(key)`` signal; it does not remove itself."""

    dismissed = Signal(str)

    def __init__(self, note: SNote, parent=None) -> None:
        super().__init__(parent)
        self.m_note = note
        self.setObjectName("infoBar")
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(theme.colors()["raised"]))
        self.setPalette(palette)
        self.setAccessibleName(note.text)
        stripe = QFrame()
        stripe.setFixedWidth(4)
        stripe.setAutoFillBackground(True)
        stripe_palette = stripe.palette()
        stripe_palette.setColor(QPalette.ColorRole.Window, QColor(_severity_color(note.severity)))
        stripe.setPalette(stripe_palette)
        self.m_text = QLabel(note.text)
        self.m_text.setWordWrap(True)
        self.m_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.m_detail = QLabel(note.detail)
        self.m_detail.setWordWrap(True)
        self.m_detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.m_detail.hide()
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.m_text)
        column.addWidget(self.m_detail)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 8, 0)
        row.addWidget(stripe)
        row.addLayout(column, 1)
        self.m_buttons: list[QPushButton] = []
        if note.detail:
            self.m_details = self._button(tr("notify.details"), self._toggle_detail)
            row.addWidget(self.m_details)
        if note.action and note.on_action is not None:
            self.m_action = self._button(note.action, note.on_action)
            row.addWidget(self.m_action)
        self.m_close = self._button(tr("common.close"), lambda: self.dismissed.emit(note.key))
        row.addWidget(self.m_close)

    def _button(self, text: str, clicked: Callable[[], object]) -> QPushButton:
        button = QPushButton(text)
        button.setFlat(True)
        button.clicked.connect(lambda _checked=False: clicked())
        self.m_buttons.append(button)
        return button

    def _toggle_detail(self) -> None:
        self.m_detail.setVisible(self.m_detail.isHidden())


class CInfoBarRegion(QWidget):
    """The InfoBars of one ``CNotices`` in a column, empty (and zero high) when there is nothing to say."""

    def __init__(self, notices: CNotices, parent=None) -> None:
        super().__init__(parent)
        self.m_notices = notices
        self.m_column = QVBoxLayout(self)
        self.m_column.setContentsMargins(0, 0, 0, 0)
        self.m_column.setSpacing(1)
        self.m_shown: list[CInfoBar] = []
        notices.changed.connect(self.refill)
        self.refill()

    def refill(self) -> None:
        for bar in self.m_shown:
            self.m_column.removeWidget(bar)
            bar.deleteLater()
        self.m_shown = []
        for note in self.m_notices.bars():
            bar = CInfoBar(note)
            bar.dismissed.connect(self.m_notices.dismiss)
            self.m_column.addWidget(bar)
            self.m_shown.append(bar)
        self.setVisible(bool(self.m_shown))


@dataclass(frozen=True)
class STask:
    """A running job: what it is doing, how far (0 to 1; None: no measure), whether and how it can be stopped."""

    id: int
    text: str
    started: float
    fraction: float | None = None
    stop: Callable[[], None] | None = None
    in_place_s: float = IN_PLACE_S  # a job that must always show (a person waits for it) sets 0
    stop_s: float = STOP_S
    extra: tuple[str, Callable[[], None]] | None = None  # a second button: its label and what it does (Pause)
    tip: str = ""

    def is_in_place(self, now: float) -> bool:
        return now - self.started >= self.in_place_s

    def offers_stop(self, now: float) -> bool:
        return self.stop is not None and now - self.started >= self.stop_s


class CTasks(QObject):
    """The jobs running in a window: ``begin`` returns an id, ``update`` and ``end`` take it."""

    changed = Signal()

    def __init__(self, parent=None, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__(parent)
        self.m_tasks: dict[int, STask] = {}
        self.m_next = 1
        self.m_clock = clock

    def begin(
        self,
        text: str,
        stop: Callable[[], None] | None = None,
        *,
        in_place_s: float = IN_PLACE_S,
        stop_s: float = STOP_S,
        extra: tuple[str, Callable[[], None]] | None = None,
        tip: str = "",
    ) -> int:
        task = STask(self.m_next, text, self.m_clock(), None, stop, in_place_s, stop_s, extra, tip)
        self.m_next += 1
        self.m_tasks[task.id] = task
        self.changed.emit()
        return task.id

    def update(
        self,
        task_id: int,
        fraction: float | None | object = KEEP,
        text: str | None = None,
        extra: tuple[str, Callable[[], None]] | None | object = KEEP,
        tip: str | None = None,
    ) -> None:
        """Change a job; ``fraction`` None sets "no measure" and ``extra`` None takes the second button away, left
        out each stays. An unknown id is ignored."""
        task = self.m_tasks.get(task_id)
        if task is None:
            return
        if fraction is KEEP:
            kept = task.fraction
        elif isinstance(fraction, (int, float)):
            kept = max(0.0, min(1.0, float(fraction)))
        else:
            kept = None
        self.m_tasks[task_id] = replace(
            task,
            fraction=kept,
            text=task.text if text is None else text,
            extra=task.extra if extra is KEEP else cast("tuple[str, Callable[[], None]] | None", extra),
            tip=task.tip if tip is None else tip,
        )
        self.changed.emit()

    def end(self, task_id: int) -> None:
        if self.m_tasks.pop(task_id, None) is not None:
            self.changed.emit()

    def active(self) -> list[STask]:
        return list(self.m_tasks.values())


class CTaskSlot(QWidget):
    """The status bar's place for the oldest running job: its text, a bar (a busy bar without a fraction) and Stop."""

    def __init__(self, tasks: CTasks, parent=None) -> None:
        super().__init__(parent)
        self.m_tasks = tasks
        self.m_label, self.m_bar = QLabel(), QProgressBar()
        self.m_bar.setMaximumWidth(160)
        self.m_bar.setTextVisible(False)
        self.m_stop = QPushButton(tr("common.stop"))
        self.m_stop.clicked.connect(self._stop)
        self.m_extra = QPushButton()
        self.m_extra.clicked.connect(self._extra)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        for part in (self.m_label, self.m_bar, self.m_extra, self.m_stop):
            row.addWidget(part)
        self.m_timer = QTimer(self)
        self.m_timer.setInterval(POLL_MS)
        self.m_timer.timeout.connect(self.refresh)
        tasks.changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        """Show the oldest job that has run long enough; the timer runs while any job runs, so a job crosses the
        thresholds without another change."""
        now = self.m_tasks.m_clock()
        jobs = self.m_tasks.active()
        if jobs:
            self.m_timer.start()
        else:
            self.m_timer.stop()
        task = next((each for each in jobs if each.is_in_place(now)), None)
        self.setVisible(task is not None)
        if task is None:
            return
        self.m_label.setText(task.text)
        if task.fraction is None:
            self.m_bar.setRange(0, 0)
        else:
            self.m_bar.setRange(0, 100)
            self.m_bar.setValue(round(task.fraction * 100))
        self.m_stop.setVisible(task.offers_stop(now))
        self.m_extra.setVisible(task.extra is not None)
        if task.extra is not None:
            self.m_extra.setText(task.extra[0])
        self.m_bar.setToolTip(task.tip)
        self.setAccessibleName(task.text)

    def _extra(self) -> None:
        now = self.m_tasks.m_clock()
        for task in self.m_tasks.active():
            if task.is_in_place(now) and task.extra is not None:
                task.extra[1]()
                return

    def _stop(self) -> None:
        now = self.m_tasks.m_clock()
        for task in self.m_tasks.active():
            if task.is_in_place(now) and task.stop is not None:
                task.stop()
                return
