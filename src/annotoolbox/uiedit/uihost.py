"""The UI app: one page for each kind of interface file, a switcher over them.

``CUiHost(settings, kinds)`` holds the pages of the kinds ``page_kinds`` derives from the registered UI sources
(``SPageKind``: its games, how its page is made) in one window, the way the island editor holds every game; a page is made (its modules imported) the
first time it is shown. ``open_game`` is the entry other code calls: the game's own kind of page comes to the front.
``suite/apps.py`` is where the kinds are put together; docs/apps/ui-editor.md.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..infra.i18n import tr
from ..sources import gametree
from ..suite import gamesync
from ..uimodel import sources

APP = "ui"  # the key of the UI app's remembered state in the settings
GAMES = {key: gametree.GAMES[key] for key in ("anno117", "anno1800", "anno1404", "anno1701")}  # the editor page's


@dataclass(frozen=True)
class SPageKind:
    """One kind of interface file: the page that edits or shows it. ``label`` and ``tip`` are string ids of the
    switcher's button, ``games`` the games whose files it takes, ``make`` the page's maker."""

    key: str
    label: str
    tip: str
    games: tuple[str, ...]
    make: Callable[[], QMainWindow]
    does_take_game: bool = True  # False: the page holds its one game whatever is chosen and has no ``open_game``
    setting: str = ""  # the key under the app's state that keeps its game
    default_game: str = ""  # opened with the last page when none is kept


def page_kinds(shell: Any = None) -> tuple[SPageKind, ...]:
    """The page kinds of the registered UI sources (``uimodel.sources``), in their order; ``shell`` is what each
    source's ``make_page`` builds its page from (None where only the games and keys are asked)."""
    return tuple(
        SPageKind(
            source.key, source.label, source.tip, source.games, partial(source.make_page, shell),
            source.does_take_game, source.setting, source.default_game,
        )
        for source in sources.sources()
    )  # fmt: skip


def kind_of(kinds: Sequence[SPageKind], game: str) -> str:
    """The kind of page a game's interface files need: the first that lists the game, else the first."""
    return next((kind.key for kind in kinds if game in kind.games), kinds[0].key)


class CUiHost(QWidget):
    """The switcher on top, the open kind's editor below it."""

    menus_changed = Signal()  # another kind came to the front: its menus stand for the page (``suite.centralmenu``)

    def __init__(self, settings, kinds: Sequence[SPageKind]) -> None:
        super().__init__()
        self.settings = settings
        self.m_kinds = {kind.key: kind for kind in kinds}
        self.m_pages: dict[str, QMainWindow] = {}
        self.m_current: str | None = None
        self.m_stack = QStackedWidget()
        self.m_buttons: dict[str, QPushButton] = {}
        group = QButtonGroup(self, exclusive=True)
        bar = QHBoxLayout()
        bar.setContentsMargins(6, 4, 6, 4)
        bar.addWidget(QLabel(tr("ui.interface_files")))
        for key, kind in self.m_kinds.items():
            button = QPushButton(tr(kind.label), checkable=True, toolTip=tr(kind.tip))
            button.clicked.connect(lambda _on=False, k=key: self.pick_kind(k))
            group.addButton(button)
            bar.addWidget(button)
            self.m_buttons[key] = button
        bar.addStretch(1)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.m_stack, 1)
        self.setWindowTitle(tr("ui.ui_editor"))

    def menu_window(self) -> QMainWindow | None:
        """The editor in front: the window whose menus the suite's menu bar shows."""
        return self.m_pages.get(self.m_current)

    def page_of(self, kind: str) -> QMainWindow:
        """The editor of a kind, made when it is not yet; it is held as a page of this window."""
        if kind not in self.m_pages:
            page = self.m_kinds[kind].make()
            page.setWindowFlags(Qt.WindowType.Widget)
            page.windowTitleChanged.connect(lambda _t, k=kind: self._title(k))
            self.m_pages[kind] = page
            self.m_stack.addWidget(page)
        return self.m_pages[kind]

    def kind_of(self, game: str) -> str:
        """The kind of page a game's interface files need (``kind_of``)."""
        return kind_of(tuple(self.m_kinds.values()), game)

    def kind(self, key: str | None) -> SPageKind | None:
        """The kind of a key, None for none."""
        return self.m_kinds.get(key) if key else None

    def game(self) -> str:
        """The game of the page in front; "" while that page has none open."""
        return self._game_of(self.m_current)

    def _game_of(self, key: str | None) -> str:
        kind = self.kind(key)
        if kind is None:
            return ""
        if not kind.does_take_game:
            return kind.games[0]
        open_game = getattr(self.m_pages.get(kind.key), "game", None)
        return (open_game.m_key or "") if open_game is not None else ""

    def pick_kind(self, kind: str) -> None:
        """A click on the switcher: the page comes to the front and the suite's other apps follow its game; a
        question cancelled in one of them leaves the page in front where it is."""
        game = self._game_of(kind)
        if game and not gamesync.may_switch(self, game):
            if self.m_current:
                self.m_buttons[self.m_current].setChecked(True)
            return
        self.show_kind(kind)

    def show_kind(self, kind: str) -> QMainWindow:
        page = self.page_of(kind)
        self.m_current = kind
        self.m_stack.setCurrentWidget(page)
        self.m_buttons[kind].setChecked(True)
        self.settings.apps.setdefault(APP, {})["kind"] = kind
        self._title(kind)
        self.menus_changed.emit()
        return page

    def open_game(self, game: str, *opened) -> None:
        """Open an installed game in the page of its kind (``opened``: what that page takes after the game)."""
        kind = self.m_kinds[self.kind_of(game)]
        page = self.show_kind(kind.key)
        if kind.does_take_game and game in kind.games:
            page.open_game(game, *opened)

    def show_last(self) -> None:
        """The kind and game open last; the first kind where none is kept."""
        last = self.settings.apps.get(APP, {})
        kind = self.kind(last.get("kind")) or next(iter(self.m_kinds.values()))
        page = self.show_kind(kind.key)
        game = (last.get(kind.setting) if kind.setting else None) or kind.default_game
        if kind.does_take_game and game in kind.games:
            page.open_game(game)

    def _title(self, kind: str) -> None:
        if kind == self.m_current:
            self.setWindowTitle(self.m_pages[kind].windowTitle())

    def close(self) -> bool:
        """Close every page (each asks about its unsaved work); False when one stays open."""
        for page in self.m_pages.values():
            if not page.close():
                if (shown := self.menu_window()) is not None:
                    shown.show()  # a page that agreed before this one refused was hidden by its close
                return False
        return super().close()
