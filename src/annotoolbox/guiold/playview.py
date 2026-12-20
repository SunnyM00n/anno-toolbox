"""Play mode on the old interface's stage (Qt): the pointer handed to ``play2070``, a clock that redraws while
something moves, and the tooltip drawn over the dialog.

Start at ``CPlayDriver(stage)``: ``start`` plays the stage's dialog, ``stop`` restores it. The rules are the
session's; nothing here decides them (docs/apps/ui-editor.md, "The old interface").
"""

from __future__ import annotations

import time

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPen

from . import labeltext, scroll2070, tooltips2070
from .play2070 import CPlaySession

STEP_MS = 16
KEY_NAMES = {
    int(key): name
    for key, name in (
        (Qt.Key.Key_Tab, "Tab"),
        (Qt.Key.Key_Backtab, "Tab"),
        (Qt.Key.Key_Return, "Return"),
        (Qt.Key.Key_Enter, "Return"),
        (Qt.Key.Key_Escape, "Escape"),
        (Qt.Key.Key_Space, "Space"),
        (Qt.Key.Key_Left, "Left"),
        (Qt.Key.Key_Right, "Right"),
        (Qt.Key.Key_Up, "Up"),
        (Qt.Key.Key_Down, "Down"),
        (Qt.Key.Key_PageUp, "PageUp"),
        (Qt.Key.Key_PageDown, "PageDown"),
    )
}
TIP_WIDTH = 300.0  # the sheet's ``tooltip`` maximum width
TIP_PADDING = 6.0  # [I] around the text: the tooltip frame's own backgrounds are not drawn
TIP_FILL, TIP_EDGE = QColor(16, 26, 40, 240), QColor(110, 150, 190)


class CPlayDriver(QObject):
    """One stage's Play mode; ``m_session`` is the played dialog, None while off. ``page_requested`` carries each call
    the dialog's scripts made on the main menu's page stack (an ``eventscripts2070.SPageRequest``) for the page to do."""

    page_requested = Signal(object)

    def __init__(self, stage) -> None:
        super().__init__(stage)
        self.m_stage = stage
        self.m_session: CPlaySession | None = None
        self.m_now_ms = lambda: time.monotonic() * 1000.0  # a test sets its own
        self.m_timer = QTimer(self, interval=STEP_MS)
        self.m_timer.timeout.connect(self.step)

    def start(self) -> None:
        """Play the stage's dialog from its opening (nothing without one)."""
        self.stop()
        stage = self.m_stage
        if stage.m_root is None or stage.m_files is None:
            return
        self.m_session = CPlaySession(stage.m_files, stage.m_root)
        stage.m_play = self
        stage.setMouseTracking(True)
        stage.setFocusPolicy(Qt.FocusPolicy.StrongFocus)  # the keys come to the stage while it plays
        self.m_session.start(self.m_now_ms())
        self.step()

    def stop(self) -> None:
        """Back to the dialog as designed."""
        self.m_timer.stop()
        if self.m_session is not None:
            self.m_session.restore()
        self.m_session = None
        self.m_stage.m_play = None
        self.m_stage.setMouseTracking(False)
        self.m_stage.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.m_stage.update()

    def step(self) -> None:
        """Draw this moment; the clock runs only while a later one differs."""
        session = self.m_session
        if session is None:
            return
        now_ms = self.m_now_ms()
        session.advance(now_ms)
        self.m_stage.update()
        pages = self.m_stage.m_pages
        if session.is_busy(now_ms) or (pages is not None and pages.is_busy(now_ms)):  # a page fading in redraws too
            self.m_timer.start()
        else:
            self.m_timer.stop()

    def pointer(self, kind: str, point: tuple[float, float] | None = None, is_right_button: bool = False) -> None:
        """``move``, ``press``, ``release`` or ``leave`` at a point of the virtual screen; ``is_right`` for the right
        button."""
        session = self.m_session
        if session is None:
            return
        now_ms = self.m_now_ms()
        if point is not None and kind in ("move", "press", "release"):
            session.move(*point, now_ms)
        if kind == "press":
            session.press(now_ms, is_right_button)
        elif kind == "release":
            session.release(now_ms, is_right_button)
        elif kind == "leave":
            session.leave(now_ms)
        self._done()

    def wheel(self, point: tuple[float, float], delta: float, is_horizontal: bool = False) -> None:
        """The wheel turned ``delta`` (a notch is 120, positive away from the user) over a point."""
        if self.m_session is not None:
            self.m_session.wheel(*point, delta / scroll2070.WHEEL_NOTCH, self.m_now_ms(), is_horizontal)
            self._done()

    def key(self, qt_key: int, is_shift_held: bool = False) -> bool:
        """A key of the keyboard; True when the dialog's keys include it (the stage then accepts the event)."""
        name = KEY_NAMES.get(int(qt_key))
        if self.m_session is None or name is None:
            return False
        pages = self.m_stage.m_pages
        if pages is not None and not pages.allows_key(name, self.m_now_ms()):
            return True  # the page is fading in: the key is taken and does nothing
        self.m_session.key(name, self.m_now_ms(), is_shift_held or qt_key == int(Qt.Key.Key_Backtab))
        self._done()
        return True

    def _done(self) -> None:
        """Draw, and hand the page stack's calls to the page."""
        self.step()
        session = self.m_session
        while session is not None and session.m_requests:
            self.page_requested.emit(session.m_requests.pop(0))
            session = self.m_session  # the page may have stopped the play

    def scroll(self, node):
        """The played state of a scroll box (its position), None without a session or for a widget that does not scroll."""
        return self.m_session.m_controls.m_scrolls.get(node) if self.m_session is not None else None

    def look(self, node):
        return self.m_session.look(node, self.m_now_ms()) if self.m_session is not None else None

    def paint(self, painter) -> None:
        """The tooltip showing now, the painter in the virtual screen's space."""
        session = self.m_session
        if session is None:
            return
        tip = session.tooltip(self.m_now_ms())
        if tip is None or not tip.text:
            return
        text = self.m_stage.text_layout
        font = labeltext.SLabelFont(None)
        laid = text.lay(tip.text, font, labeltext.SLabelSetting(is_wrapping=True), (TIP_WIDTH, 0.0))
        size = (laid.width + 2 * TIP_PADDING, laid.height + 2 * TIP_PADDING)
        x, y = tooltips2070.place(tip.alignment, tip.anchor, size, session.m_point, self.m_stage.m_screen)
        painter.save()
        painter.setClipping(False)
        painter.setPen(QPen(TIP_EDGE))
        painter.setBrush(TIP_FILL)
        painter.drawRect(QRectF(x, y, *size))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.translate(QPointF(x + TIP_PADDING, y + TIP_PADDING))
        self.m_stage.draw_text_items(painter, laid.items)
        painter.restore()
