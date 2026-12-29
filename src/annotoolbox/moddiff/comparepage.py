"""The Mod diff as a page of the Mods app (Qt): ``CComparePage`` holds the Mod diff's window under the Mods app's tabs, beside
Mods and Installs. All the comparing is ``window.py``; the page is registered for the Mods app at the composition root
(``suite/apps/apps.py``, ``features.MOD_PAGES`` under ``"compare"``). docs/apps/mod-diff.md, mod-manager.md.

The window is made when the page is first shown or asked a question: it reads the game's files when it starts, and
that must not slow the start of the Mods app. Its menu bar and status bar are the Mods app's: the status line is
passed on, and the Mods app's Check menu has the two report commands. What the Mods app calls: ``ask``,
``follow_game`` with the signal ``game_asked``, ``has_report``, ``export_report`` and ``choose_loose_files``.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

from . import jobs
from .window import CModDiffWindow


class CComparePage(QWidget):
    game_asked = Signal(str)  # the question needs another game: the Mods app opens it

    def __init__(self, settings, say: Callable[[str], None], is_synchronous: bool = False) -> None:
        super().__init__()
        self.m_settings, self.m_say, self.m_is_synchronous = settings, say, is_synchronous
        self.m_game = ""  # the game of the Mods app, for a window not made yet
        self.m_diff: CModDiffWindow | None = None
        self.m_layout = QVBoxLayout(self)
        self.m_layout.setContentsMargins(0, 0, 0, 0)

    def diff(self) -> CModDiffWindow:
        """The Mod diff's window, made now when it was not yet."""
        if self.m_diff is None:
            diff = CModDiffWindow(self.m_settings, None, self.m_is_synchronous)
            diff.menuBar().hide()
            diff.statusBar().hide()
            diff.statusBar().messageChanged.connect(self.m_say)
            self.m_layout.addWidget(diff)
            self.m_diff = diff
            self.follow_game(self.m_game)
            diff.m_game_box.currentIndexChanged.connect(
                lambda _index: self.game_asked.emit(diff.m_game_box.currentData() or "")
            )
        return self.m_diff

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.diff()

    def follow_game(self, key: str) -> None:
        """The Mods app is on ``key``: the question's game follows when the question can be about it."""
        self.m_game = key
        if self.m_diff is None:
            return
        box = self.m_diff.m_game_box
        index = box.findData(key)
        if index >= 0 and box.currentIndex() != index:
            box.setCurrentIndex(index)

    def ask(self, mode: str, game: str, first: str = "", second: str = "", profile: str = "") -> None:
        """Show a question from another page (a mod, the open profile) and run it (``mode``: ``jobs.MODES``)."""
        self.diff().open_job(jobs.SJob(mode, game, first, second, profile))

    def has_report(self) -> bool:
        return self.m_diff is not None and self.m_diff.m_report is not None

    def export_report(self) -> None:
        if self.m_diff is not None and self.has_report():
            self.m_diff.export_report()

    def choose_loose_files(self) -> None:
        """The question about a folder of loose files, its folder asked for."""
        self.diff().browse("a", should_pick_folder=True)
