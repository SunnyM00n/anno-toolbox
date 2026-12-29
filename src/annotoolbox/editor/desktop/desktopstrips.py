"""Hides the stale tab strip of a dock group in the Islands window: tabbing a third dock onto two leaves Qt's strip of the
first two in view, floating over the 3D view (the strip of the whole group is another one)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QMainWindow, QTabBar


def stale_strips(window: QMainWindow) -> list[QTabBar]:
    """The window's visible dock tab strips whose tabs are only some of another visible strip's."""
    bars = [
        bar
        for bar in window.findChildren(QTabBar, options=Qt.FindChildOption.FindDirectChildrenOnly)
        if bar.count() and bar.isVisible()
    ]
    names = {bar: {bar.tabText(k) for k in range(bar.count())} for bar in bars}
    return [bar for bar in bars if any(names[bar] < names[other] for other in bars if other is not bar)]


def fit_tabs(bar: QTabBar) -> None:
    """Shrinks the tabs of a dock group's strip to the dock's width, their text elided, instead of scrolling them: in
    a narrow dock the selected tab sat mostly out of view behind scroll arrows."""
    if bar.usesScrollButtons():
        bar.setUsesScrollButtons(False)
        bar.setElideMode(Qt.TextElideMode.ElideRight)


class CStaleStrips(QObject):
    """After each layout of ``window``, hides the strips ``stale_strips`` finds."""

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self.m_window = window
        window.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Show, QEvent.Type.Resize):
            QTimer.singleShot(0, self, self.hide_strips)  # owned by the filter: gone with the window
        return False

    def hide_strips(self) -> None:
        for bar in stale_strips(self.m_window):
            bar.hide()
        for bar in self.m_window.findChildren(QTabBar, options=Qt.FindChildOption.FindDirectChildrenOnly):
            fit_tabs(bar)
