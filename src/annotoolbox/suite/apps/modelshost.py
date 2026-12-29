"""The Models app's window (Qt): one page of the Toolbox that holds the Viewer, the object builder and the particle editor
as three modes, a tab row on top and the mode's own window below it. A mode's window is made the first time it is shown.

``make(shell)`` is the page maker (``suite.apps.apps``), ``CModelsHost`` the page, ``game_side`` how the Toolbox's game
selection reaches it and ``LINKS`` what it answers the other apps. The windows are the three apps' own, unchanged; this
is where they meet the shell: menus, game, links and closing. ``modelsmodes`` is the data; docs/apps/models.md.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMainWindow, QMenu, QStackedWidget, QTabBar, QVBoxLayout, QWidget

from ...infra.i18n import N_, tr
from ...render import rhiview
from ...sources import gametree
from ..link import links
from ..look import behaviour
from ..shell import centralmenu
from ..widgets import widgets
from . import gamesync, modelsmodes
from .modelsmodes import MODES, SMode

SHOW_TEXTS = {  # the entries of the Window menu that bring a mode to the front
    "view": N_("models.show_view"),
    "objects": N_("models.show_objects"),
    "particles": N_("models.show_particles"),
}


class CModelsHost(QWidget):
    """The tab row of the modes on top, the front mode's window below. ``makers`` give each mode's window (``mode key``
    to a function); ``shell`` is the Toolbox's window (None in a test): it holds the settings and the game selection."""

    menus_changed = (
        Signal()
    )  # another mode came to the front: its menus stand for the page (``suite.shell.centralmenu``)

    def __init__(self, settings, makers: Mapping[str, Callable[[], Any]], shell=None) -> None:
        super().__init__()
        self.m_settings, self.m_makers, self.m_shell = settings, dict(makers), shell
        self.m_pages: dict[str, Any] = {}  # each a mode's window: a QMainWindow with the mode's own calls
        self.m_current: str = modelsmodes.mode_of(settings.apps)
        self.m_tabs = QTabBar(self)
        self.m_tabs.setObjectName("modelsModes")
        self.m_tabs.setDrawBase(False)
        self.m_tabs.setExpanding(False)
        self.m_tabs.setAccessibleName(tr("models.modes"))
        self.m_show_actions: dict[str, QAction] = {}
        group = QActionGroup(self)
        for mode in MODES:
            self.m_tabs.addTab(tr(mode.label))
            self.m_tabs.setTabToolTip(self.m_tabs.count() - 1, tr(mode.tip))
            action = QAction(tr(SHOW_TEXTS[mode.key]), self, checkable=True)
            action.triggered.connect(lambda _checked=False, key=mode.key: self.show_mode(key))
            group.addAction(action)
            self.m_show_actions[mode.key] = action
        self.m_tabs.currentChanged.connect(lambda index: self.show_mode(MODES[index].key))
        self.m_stack = QStackedWidget()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.m_tabs)
        column.addWidget(self.m_stack, 1)
        self.setWindowTitle(tr("models.title"))
        if shell is not None:
            shell.game_changed.connect(self._game_changed)

    # the modes
    def menu_window(self) -> QMainWindow | None:
        """The window in front: the one whose menus the Toolbox's menu bar shows."""
        return self.m_pages.get(self.m_current)

    def page_of(self, key: str) -> Any:
        """The window of a mode, made when it is not yet; it is held as a page of this one."""
        if key not in self.m_pages:
            page = self.m_makers[key]()
            page.setWindowFlags(Qt.WindowType.Widget)
            page.windowTitleChanged.connect(lambda _title, k=key: self._title(k))
            self.m_pages[key] = page
            self.m_stack.addWidget(page)
            self._add_show_entries(page)
            behaviour.tag_surfaces(page)
        return self.m_pages[key]

    def show_mode(self, key: str) -> Any:
        """Bring a mode to the front (its window made first) and remember it."""
        key = modelsmodes.mode_by_key(key).key
        self.m_current = key
        self.m_settings.apps.setdefault(modelsmodes.APP, {})[modelsmodes.MODE] = key  # a window made now reads it
        page = self.page_of(key)
        self.m_stack.setCurrentWidget(page)
        index = [mode.key for mode in MODES].index(key)
        self.m_tabs.blockSignals(True)
        self.m_tabs.setCurrentIndex(index)
        self.m_tabs.blockSignals(False)
        self.m_show_actions[key].setChecked(True)
        self._title(key)
        self.menus_changed.emit()
        return page

    def show_last(self) -> Any:
        """The mode left on last (the View mode at the first start)."""
        return self.show_mode(self.m_current)

    def _add_show_entries(self, page: Any) -> None:
        """The three "Show ..." entries at the top of the window's Window menu: the modes in the palette and by keyboard."""
        title = centralmenu.plain(tr("common.menu.window"))
        menu = next(
            (a.menu() for a in page.menuBar().actions() if a.menu() and centralmenu.plain(a.text()) == title), None
        )
        if not isinstance(menu, QMenu) or not menu.actions():
            return
        first = menu.actions()[0]
        for action in self.m_show_actions.values():
            menu.insertAction(first, action)
        menu.insertSeparator(first)

    def _title(self, key: str) -> None:
        if key == self.m_current:
            self.setWindowTitle(self.m_pages[key].windowTitle())

    # the other apps' calls
    def view_file(self, game: str, path: str) -> bool:
        """Show a game file in the View mode (``links.VIEW_FILE``)."""
        self.show_mode("view").open_file(game, path)
        return True

    def export_files(self, game: str, paths: list[str]) -> bool:
        """Export game files from the View mode (``links.EXPORT_FILES``); whether it started."""
        return self.show_mode("view").export_files(game, paths)

    def edit_object(self, game: str, path: str) -> bool:
        """Open a model config in the Objects mode (``links.EDIT_OBJECT``)."""
        self.show_mode("objects").open_file(game, path)
        return True

    def edit_effect(self, game: str, path: str, model: str = "") -> bool:
        """Open an effect in the Particles mode (``links.EDIT_EFFECT``)."""
        self.show_mode("particles").open_effect(game, path, model)
        return True

    # the Toolbox's one game
    def game(self) -> str:
        """The game the window in front shows; "" while it has none open."""
        tree = getattr(self.m_pages.get(self.m_current), "m_tree", None)
        return tree.m_game if tree is not None else ""

    def may_leave(self, _key: str) -> bool:
        """Every made window with unsaved work asked (the Toolbox's game is about to change); False at a Cancel."""
        return all(self._asks(page) for page in self.m_pages.values())

    def peers_may_leave(self, asking: QWidget, _key: str) -> bool:
        """The windows other than ``asking`` asked, for the game one of them is about to open (``gamesync.may_switch``)."""
        return all(self._asks(page) for page in self.m_pages.values() if not _holds(page, asking))

    @staticmethod
    def _asks(page: Any) -> bool:
        question = getattr(page, "confirm_discard", None)
        return question() if question is not None else True

    def open_game(self, key: str) -> None:
        """Every made window to the game ``key`` (the Toolbox's selection changed elsewhere): nothing is asked, that was done."""
        for page in self.m_pages.values():
            with gamesync.following(self):
                page.open_game(key)

    def _game_changed(self, key: str) -> None:
        """A window of this app picked ``key`` itself: the others follow it (the front one is the picker)."""
        sync = getattr(self.m_shell, "m_game_sync", None)
        if sync is None or sync.leader != modelsmodes.APP:
            return
        front = self.m_pages.get(self.m_current)
        for page in self.m_pages.values():
            if page is not front:
                with gamesync.following(self):
                    page.open_game(key)

    # closing
    def can_close(self) -> bool:
        """The Toolbox's first step of closing: every window's question about unsaved work."""
        return all(page.can_close() for page in self.m_pages.values() if hasattr(page, "can_close"))

    def close(self) -> bool:
        """Close every window (each asks about its unsaved work); False when one stays open."""
        if not widgets.may_close(self):
            return False
        for page in self.m_pages.values():
            page.setProperty(widgets.CLOSE_AGREED, hasattr(page, "can_close"))
            is_closed = page.close()
            page.setProperty(widgets.CLOSE_AGREED, False)
            if not is_closed:
                self.m_pages[
                    self.m_current
                ].show()  # a window that agreed before this one refused was hidden by its close
                return False
        return super().close()


def _holds(page: QWidget, widget: QWidget) -> bool:
    """Whether ``widget`` is ``page`` or one of its parts."""
    node = widget
    while node is not None:
        if node is page:
            return True
        node = node.parent()
    return False


def _page(shell, mode: SMode, asked: Callable[[], tuple[str, ...]]):
    """A mode's window on the game and file it starts on (``modelsmodes.start_of``), the command line's ask first."""
    from ...objbuild.objwindow import CObjectWindow
    from ...particleedit.particlewindow import CParticleWindow
    from ...viewer.viewerwindow import CViewerWindow

    settings = shell.m_settings
    classes = {"view": CViewerWindow, "objects": CObjectWindow, "particles": CParticleWindow}
    is_gl = rhiview.api_of(rhiview.chosen(settings.renderer)) == "opengl"  # the island view's API, beside it
    page = classes[mode.key](settings, shell.m_settings_path, is_gl_host=is_gl)
    request = asked()
    if request and mode.key == modelsmodes.mode_of(settings.apps):
        game, file = request[0], request[1] if len(request) > 1 else ""
    else:
        folder = getattr(settings, settings.game, "") if settings.game in gametree.GAMES else ""
        last = settings.apps.get(mode.state, {})
        game, file = modelsmodes.start_of(last, settings.game, bool(folder) and Path(folder).is_dir())
    if game:
        page.open_game(game, file)
    return page


def make(shell) -> CModelsHost:
    """The Models page on the mode and games last open (``settings.apps["models"]``), or what the command line asked."""
    makers = {mode.key: partial(_page, shell, mode, lambda: shell.opening_for(modelsmodes.APP)) for mode in MODES}
    host = CModelsHost(shell.m_settings, makers, shell)
    host.show_mode(shell.take_mode(modelsmodes.APP) or host.m_current)
    return host


def games() -> tuple[str, ...]:
    """The games the app can show: every game the Toolbox knows."""
    return tuple(gametree.GAMES)


def game_side() -> gamesync.SAppGame:
    """The app's side of the Toolbox's game selection (``gamesync.SAppGame``): the front window's game; the windows
    follow through ``CModelsHost.open_game`` and, when one of them picked, ``_game_changed``."""
    return gamesync.SAppGame(
        modelsmodes.APP, games, lambda host: host.game(), lambda host, key: host.open_game(key),
        may_leave=lambda host, key: host.may_leave(key), remember=lambda _state, _game: None,
    )  # fmt: skip


LINKS = {
    links.VIEW_FILE: lambda page, game, path: page.view_file(game, path),
    links.EXPORT_FILES: lambda page, game, paths: page.export_files(game, paths),
    links.EDIT_OBJECT: lambda page, game, path: page.edit_object(game, path),
    links.EDIT_EFFECT: lambda page, game, path, model="": page.edit_effect(game, path, model),
}
