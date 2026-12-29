"""The Toolbox's one window: an app switcher down the left side and the open app beside it, on the shared settings
and theme. An app is an ``SAppSpec`` whose page is made the first time it is shown (its modules load then), so the
window opens as fast as its first app; every app keeps its own command as well (``desktop`` for the islands).

``CSuiteWindow(apps, settings, path, parts, deliveries)`` is the window, ``run(apps, start)`` the program (``smoke``: every app
opened once and closed, for a check); ``suite.apps.apps`` lists the apps and their parts of a project's mod (``Project``,
under the switcher). Plan: ``docs/tool-suite.md`` section 7, C1 and C4.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Collection
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, cast

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ...infra.i18n import english, tr
from ..apps import gamesync
from ..apps.extspecs import SAppSpec, SIslandStart, SSettingsRows
from ..background import collect_on_gui_thread, emitter
from ..link import linkclient, linkhandover, linkroute, links, livelink
from ..link.console import debugcommands as dc
from ..look import behaviour, theme
from ..settings import CSettings, settings_file
from ..update import installevents, oldinstall, updatenotice
from ..widgets import icons, notify, widgets, windowkit
from . import (
    cachestatus,
    centralmenu,
    commandbar,
    commands,
    homepage,
    navrail,
    palette,
    palettewindow,
    settingsdialog,
    setupchoices,
    setuppage,
    shaderbar,
    shadercleanup,
    splash,
)
from .help import linuxnotice

if TYPE_CHECKING:
    from ..link.linkpalette import CPaletteWindow
    from ..project.projectpanel import CProjectDialog

TITLE = splash.NAME  # the Toolbox's name (2026-11-09)
FAILED = "appFailed"  # the object name of the page shown for an app that could not start
LAST_DIGIT = 9  # the apps that get a Ctrl+digit shortcut


SINGLE_SETTINGS = "shell_single"  # the settings key of an app run alone (``run(is_single=True)``)
STATUS_MS = 8000  # how long a transient result stays in the status bar


def app_shortcut(position: int) -> str:
    """The key of the n-th app (from 1): Ctrl+1 to Ctrl+9, "" past those. Ctrl+0 is the views' reset zoom and
    Ctrl+Shift+digit stays free (docs/ux-design.md C.3); the later apps are reached from the rail or the palette.
    ``docs/start/suite.md`` "Keys of the Toolbox"."""
    return commands.APP_SWITCH.format(n=position) if 1 <= position <= LAST_DIGIT else ""


class CSuiteWindow(QMainWindow):
    """The window: the switcher (a tool bar of the apps) and a stack with one page per app shown so far."""

    link_status = Signal(object)  # the live link's status changed (from any thread)
    link_event = Signal(object, object)  # (handler, payload) of a game event, to run on this thread
    game_changed = Signal(str)  # the game every app is on changed (``gamesync``; suite.md "One game for every app")

    def __init__(
        self, apps: list[SAppSpec], settings: CSettings, settings_path: Path, parts=None, deliveries=None
    ) -> None:
        super().__init__()
        self.m_island_start: SIslandStart | None = None  # until the Islands app's page takes it
        self.m_apps = {app.key: app for app in apps if not app.window}
        self.m_window_apps = {app.key: app for app in apps if app.window}  # apps that open a window of their own
        self.m_aliases = aliases_of(apps)  # an older app key: (the app that holds it now, its mode)
        self.m_asked_mode: tuple[str, str] = ("", "")  # the app and the mode its next showing is on (``show_app``)
        self.m_settings, self.m_settings_path = settings, settings_path
        self.m_deliveries = dict(
            deliveries or {}
        )  # how the older games take a project (``suite.project.project.SDelivery``)
        self.m_parts = list(parts or [])  # the apps' shares of a project's mod (``suite.project.project.SPart``)
        self.m_pages: dict[str, QWidget] = {}
        self.m_own_windows: dict[str, QWidget] = {}  # the palette, the link panel and Project, while each is kept
        self.m_current: str | None = None  # an app's key, or ``navrail.HOME``
        self.m_before_project = navrail.HOME  # the page the Project page was opened from
        self.m_before_settings = navrail.HOME  # the page the Settings page was opened from: kept as the last one used
        self.m_home: homepage.CHomePage | None = None
        self.m_is_single = False  # `set_single`: an app run alone
        self.m_opening: tuple[str, tuple[str, ...]] = ("", ())  # the app and what the command line asked it to open
        self.m_stack = QStackedWidget()
        self.m_notices = notify.CNotices(self)  # InfoBars, the transient line and the history (D4)
        self.m_tasks = windowkit.tasks_of(self)  # the running jobs, shown at the right of the status bar
        self.setCentralWidget(self._body())
        self._attach_notices()
        self._make_switcher([app for app in apps if not app.window])
        self.m_central = centralmenu.CCentralMenus(self)  # the one menu bar; the front app's menus join it
        self.resize(1600, 980)
        self.apply_theme()
        self._m_follow_system_scheme = lambda _s: self.m_settings.theme == "system" and self.apply_theme()
        hints = QGuiApplication.styleHints()
        if hints is not None:
            hints.colorSchemeChanged.connect(self._m_follow_system_scheme)
        self.m_provided = self._provide_links()
        self._attach_game_link()
        self.m_updates = updatenotice.attach(self)  # None in a build without a release page
        self.m_game_sync = gamesync.CGameSync(self)

    def _body(self) -> QWidget:
        """The central area: the InfoBars of the window above the stack of pages."""
        body = QWidget()
        column = QVBoxLayout(body)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self.m_command_bar = commandbar.CCommandBar()
        column.addWidget(self.m_command_bar)
        column.addWidget(notify.CInfoBarRegion(self.m_notices))
        column.addWidget(self.m_stack, 1)
        return body

    def _attach_notices(self) -> None:
        """A transient result goes to the status bar; the running jobs have their place there too."""
        self.m_notices.said.connect(lambda text: self.statusBar().showMessage(text, STATUS_MS))
        self.m_output = QDockWidget(tr("notify.output"), self)
        self.m_output.setObjectName("outputDock")
        self.m_output.setWidget(notify.COutputPanel(self.m_notices))
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.m_output)
        self.m_output.hide()

    def take_island_start(self) -> SIslandStart | None:
        """What the program's start asks of the Islands app, given once: to the page that is made first."""
        start, self.m_island_start = self.m_island_start, None
        return start

    def _make_switcher(self, apps: list[SAppSpec]) -> None:
        """The navigation rail (``navrail``) and what its entries do."""
        is_collapsed = bool(self.m_settings.apps.get("shell", {}).get(navrail.SETTING))
        rail = navrail.build(self, apps, self.m_window_apps, app_shortcut, is_collapsed)
        self.m_rail = rail
        self.m_switcher, self.m_switch_actions, self.m_window_actions = rail.toolbar, rail.apps, rail.windows
        self.m_project_action, self.m_manage_action = rail.project, rail.manage
        for key, action in rail.apps.items():
            action.triggered.connect(lambda _on=False, key=key: self.show_app(key))
        for key, action in rail.windows.items():
            action.triggered.connect(lambda _c=False, key=key: self.open_app_window(key))
        rail.home.triggered.connect(lambda _c=False: self.show_app(navrail.HOME))
        rail.project.triggered.connect(lambda _c=False: self.open_project())
        rail.manage.triggered.connect(lambda _c=False: self.open_apps_manager())
        rail.settings.triggered.connect(lambda _c=False: self.edit_settings())

    def _home(self) -> homepage.CHomePage:
        """The Home page, made when it is first shown (it is not an app: no game sync, no links, no settings page)."""
        if self.m_home is None:
            self.m_home = homepage.CHomePage(list(self.m_apps.values()), self.m_window_apps, self.m_settings)
            self.m_home.app_asked.connect(self.show_app)
            self.m_home.window_asked.connect(self.open_app_window)
            self.m_home.project_asked.connect(lambda: self.open_project())
            self.m_home.settings_asked.connect(lambda: self.edit_settings())
            self.m_home.project_picked.connect(self.open_project_folder)
            self.m_home.settings_changed.connect(self.folders_changed)
            behaviour.tag_surfaces(self.m_home)
            self.m_stack.addWidget(self.m_home)
        return self.m_home

    def _provide_links(self) -> list[tuple[str, object]]:
        """Every app's links (``SAppSpec.links``) answered by this window: for an action the app's page made and brought
        to the front; a quiet link (a query) gets the page only when it is made already, else None."""
        out = []
        for app in self.m_apps.values():
            for name, handler in app.links.items():
                quiet = name in app.quiet_links

                def follow(*arguments, key=app.key, handler=handler, quiet=quiet):
                    if quiet:
                        return handler(self.m_pages.get(key), *arguments)
                    page = self.show_app(key)
                    return None if page is None or page.objectName() == FAILED else handler(page, *arguments)

                links.provide(name, follow)
                out.append((name, follow))
        return out

    def _attach_game_link(self) -> None:
        """The status indicator of the live link and the game to editor routing (``livelink``, ``linkroute``)."""
        windowkit.progress_place(self)  # running jobs stand left of the shaders and the link: made first
        self.m_shader_bar = shaderbar.attach(self)  # the game look's shader compiles, left of the link
        self.m_link_label = QPushButton(flat=True)  # the status; a click opens the live link panel
        self.m_link_label.clicked.connect(lambda _c=False: self.open_link_panel())
        self.statusBar().addPermanentWidget(self.m_link_label)
        self.m_console_button = QPushButton(tr("common.debug_commands"), flat=True)
        self.m_console_button.setToolTip(tr("common.tip.games_debug_commands_sent_over"))
        self.m_console_button.clicked.connect(lambda _c=False: self.open_palette())
        self.m_console_button.setVisible(livelink.current().connected)  # only while a game is linked
        self.statusBar().addPermanentWidget(self.m_console_button)
        self.link_status.connect(lambda _status: self.m_console_button.setVisible(livelink.current().connected))
        self.link_status.connect(lambda status: self.m_link_label.setText(status.text))
        self.link_event.connect(lambda handler, payload: handler(payload))
        self.m_link_label.setToolTip(tr("common.tip.live_link_running_game_click"))
        self._m_link_removers = [
            livelink.on("status", emitter(self, "link_status")),
            linkroute.attach(emitter(self, "link_event")),
        ]
        self.m_link_label.setText(livelink.current().status().text)
        if not linkclient.supported():  # the link is Windows only: say so where the status is
            self.m_link_label.setText(tr("common.live_link_windows_only"))
            self.m_link_label.setToolTip(tr("common.live_link_windows_only_why"))
        self._m_link_search = linkclient.autoconnect()  # finds a game that starts later, and one that comes back
        self._m_handover = (
            linkhandover.CWatcher().start() if self._m_link_search else None
        )  # Anno 1800's open in editor

    def command_registry(self) -> commands.CRegistry:
        """Every command a person can run from here, with what each does: the key map, the front app's menu entries
        and, while a game is linked, its console commands. The person's own keys lie over the map's."""
        registry = commands.standard_registry()
        registry.apply_user_keys(self.m_settings.apps.get(commands.SETTINGS_KEYS))
        for number, key in enumerate(self.m_switch_actions, 1):
            if number <= LAST_DIGIT and not self.m_is_single:
                registry.bind(f"app.switch{number}", lambda found=key: self.show_app(found))
        registry.bind("shell.palette", self.open_command_palette)
        registry.bind("shell.settings", lambda: self.edit_settings())
        registry.bind("shell.quit", self.close)
        registry.bind("shell.full_screen", self.m_central.toggle_full_screen)
        registry.bind("shell.goto", self.go_to_front, lambda: self._front_window() is not None)
        registry.bind(palette.CONSOLE_OPEN, self.open_palette)
        link = livelink.current()
        if link.connected:
            for command in palette.console_commands(link.status().game or dc.GAME, self.open_console):
                registry.add(command)
        front = self._front_window()
        if front is not None and self.m_current:
            for command in centralmenu.adopt(front, self.m_current):
                registry.add(command)
        return registry

    def _front_window(self) -> QMainWindow | None:
        return centralmenu.menu_window(self.m_pages.get(self.m_current or ""))

    def open_command_palette(self) -> bool:
        """The command palette (Ctrl+Shift+P): ask for a command and run it; the ones used last are kept."""
        state = self.m_settings.apps.setdefault("commandpalette", {})
        return palettewindow.ask(self, self.command_registry(), self.m_current or "", state, self.save_settings)

    def go_to_front(self) -> None:
        """The front app's Go to (every app that has one binds it to the one key)."""
        front = self._front_window()
        if front is not None:
            centralmenu.trigger_key(front, windowkit.GO_TO_KEY)

    def open_console(self, command_id: str = ""):
        """The Game console on ``command_id`` (all of them when it is empty); returns the window."""
        window = self.open_palette()
        if command_id:
            window.show_command(command_id)
        return window

    def open_palette(self) -> CPaletteWindow:
        """The Game console (``linkpalette``); its history and favourites live in the settings."""
        from ..link.linkpalette import CPaletteWindow

        state = self.m_settings.apps.setdefault("palette", {})
        # a save that fails is said, not raised
        window = cast(
            "CPaletteWindow", self._own_window("palette", lambda: CPaletteWindow(self, state, self.save_settings))
        )
        self.m_debug_palette = window  # not ``palette``: that is the window's own colours (QWidget.palette)
        return window

    def open_link_panel(self):
        """The live link panel (``linkpanel``); returns it."""
        from ..link.linkpanel import CLinkDialog

        self.m_link_panel = self._own_window("link", lambda: CLinkDialog(self))
        return self.m_link_panel

    def _own_window(self, key: str, make, should_show: bool = True):
        """The window ``key``: the open one brought to the front, else a new one from ``make`` (shown, or left to the
        caller). The closed one before it is deleted (it would stay, hidden, a child of this window) unless its work
        still runs."""
        old = self.m_own_windows.pop(key, None)
        if old is not None and old.isVisible():
            self.m_own_windows[key] = old
            old.raise_()
            old.activateWindow()
            return old
        busy = getattr(getattr(old, "m_background", None), "busy", None)  # an app's own window may run no jobs
        if old is not None and not (busy and busy()):
            old.deleteLater()
        window = self.m_own_windows[key] = make()
        behaviour.tag_surfaces(window)  # one place tags a new window's layers, whichever look is in use
        if should_show:
            window.show()
        return window

    def apply_theme(self) -> None:
        """The look and scheme of the settings on this window, and on each page that carries a sheet of its own."""
        theme.apply_size(self.m_settings.interface_size)  # first: the look's sheet names sizes
        theme.apply(self, self.m_settings.theme, has_backdrop=True)
        for page in self.m_pages.values():
            if page.styleSheet():
                theme.apply(page, self.m_settings.theme)
        icons.set_foreground(theme.colors()["icon"])
        for key, act in self.m_switch_actions.items():
            act.setIcon(icons.icon(self.m_apps[key].icon))
        if hasattr(self, "m_project_action"):
            self.m_project_action.setIcon(icons.icon("project"))
        for key, action in getattr(self, "m_window_actions", {}).items():
            action.setIcon(icons.icon(self.m_window_apps[key].icon))
        if hasattr(self, "m_manage_action"):
            self.m_manage_action.setIcon(icons.icon("app_external"))
        rail = getattr(self, "m_rail", None)
        if rail is not None:
            for action, name in ((rail.home, "home"), (rail.settings, "settings"), (rail.collapse, "menu")):
                action.setIcon(icons.icon(name))
            navrail.equalize(rail.toolbar)  # the look and the size change the buttons' widths

    def add_window_app(self, app: SAppSpec) -> None:
        """An app that opens a window of its own, added to the running switcher (an optional app switched on in Manage
        apps); one already there is left alone."""
        if app.key in self.m_window_apps or app.key in self.m_apps:
            return
        self.m_window_apps[app.key] = app
        action = QAction(icons.icon(app.icon), tr(app.title), self, toolTip=tr(app.summary))
        action.triggered.connect(lambda _c=False, key=app.key: self.open_app_window(key))
        self.m_switcher.insertAction(self.m_manage_action, action)
        if self.m_rail.painter is not None:
            navrail.align_left(self.m_switcher, action, self.m_rail.painter)
            navrail.equalize(self.m_switcher)
        self.m_window_actions[app.key] = action
        self.m_central.add_window_app(action)

    def open_apps_manager(self):
        """The Manage apps window (``appmanage``): the apps other people added; returns it."""
        from ..apps.appmanage import CManageDialog

        dialog = self._own_window("apps", lambda: CManageDialog(self), should_show=False)
        theme.apply(dialog, self.m_settings.theme, has_backdrop=True)
        dialog.show()
        return dialog

    def open_app_window(self, key: str):
        """The window of an app that has one of its own (``SAppSpec.window``), made once and brought to the front;
        returns it, None (the reason said) when the app could not make it."""
        app = self.m_window_apps[key]
        try:
            window = self._own_window(f"app:{key}", lambda: app.make(self), should_show=False)
        except Exception as exc:  # the app's own code: the Toolbox and the other apps stay usable
            QMessageBox.warning(
                self, TITLE, tr("common.could_not_start", title=tr(app.title), error=f"{type(exc).__name__}: {exc}")
            )
            return None
        theme.apply(window, self.m_settings.theme)  # a window of its own: the palette is not inherited
        window.show()
        window.raise_()
        return window

    def settings_pages(self) -> tuple[SSettingsRows, ...]:
        """The apps' pages of the settings window (``SAppSpec.settings``), each under its app's key and title unless
        it names its own."""
        return tuple(
            replace(found, key=found.key or app.key, title=found.title or app.title)
            for app in self.m_apps.values()
            if app.settings is not None
            for found in (app.settings(),)
        )

    def edit_settings(self, page: str = "") -> bool:
        """File > Settings: the settings page (``settingsdialog``) in front, on ``page`` (a page's key) or else on the
        front app's page when it has one. An app run alone has no rail to leave a page by: it gets the window with Save
        and Cancel, and False says it was cancelled."""
        if not self.m_is_single:
            self.open_settings(page)
            return True
        dialog = settingsdialog.CSettingsDialog(
            self.m_settings, self, rows=self.settings_pages(), current=page or self.m_current or ""
        )
        theme.dress(dialog)  # its title bar and corners; its content is the layer's
        if not dialog.exec():
            return False
        values = dialog.values()
        for name, value in values.items():
            if self.m_settings.accepts(name, value):
                self.m_settings.set_value(name, value)
        settingsdialog.applied(values)
        self.settings_applied(values)
        return True

    def open_settings(self, page: str = ""):
        """The Settings page: a page of this window, made again at each showing (it shows the settings as they are
        now); each change on it applies at once. Returns it."""
        old = cast("settingsdialog.CSettingsPage | None", self.m_own_windows.pop(navrail.SETTINGS, None))
        here = old.page_key() if old is not None else ""  # shown again while it is in front: on the tab it was on
        asked = page or (here if self.m_current == navrail.SETTINGS else self.m_current) or ""
        if old is not None:
            self.m_stack.removeWidget(old)
            old.deleteLater()
        found = settingsdialog.CSettingsPage(self.m_settings, self, rows=self.settings_pages(), current=asked)
        found.changed.connect(self.settings_applied)
        behaviour.tag_surfaces(found)
        self.m_own_windows[navrail.SETTINGS] = found
        self.m_stack.addWidget(found)
        if self.m_current != navrail.SETTINGS:
            self.m_before_settings = self.m_current or navrail.HOME
        self.m_current = navrail.SETTINGS
        self.m_stack.setCurrentWidget(found)
        self.m_central.show_page(found)
        self.m_rail.settings.setChecked(True)
        self.setWindowTitle(f"{tr('nav.settings')} · {TITLE}")
        self.refill_command_bar()
        return found

    def settings_applied(self, values: dict) -> None:
        """Settings were changed and are written already (the Settings page, Home's folders): saved, the look and size
        taken, and the island editor, when made, reads its lists again."""
        self.save_settings()
        if any(name in values for name in (*settingsdialog.LOOK, "theme", "interface_size")):
            self.apply_theme()
        changed = getattr(self.m_pages.get("islands"), "settings_changed", None)
        if changed is not None:
            changed()

    def folders_changed(self) -> None:
        """A game folder was set in place (Home): saved, and the island editor reads its lists again."""
        self.settings_applied({})

    def open_project_folder(self, folder: str) -> None:
        """Home's recent project: the Project page, on the project in ``folder``."""
        page = self.open_project()
        if page is not None:
            cast("CProjectDialog", page).use(Path(folder))

    def open_project(self):
        """The Project page (``projectpanel``): a page of this window, kept while the program runs; returns it."""
        from ..project.projectpanel import CProjectDialog

        page = self.m_own_windows.get(navrail.PROJECT)
        if page is None:
            try:
                page = CProjectDialog(self, self.m_parts)
            except ValueError as exc:  # a project file that does not read
                QMessageBox.warning(self, TITLE, str(exc))
                return None
            page.setWindowFlags(Qt.WindowType.Widget)  # held as a page of this window, as an app's own window is
            behaviour.tag_surfaces(page)
            self.m_own_windows[navrail.PROJECT] = page
            self.m_stack.addWidget(page)
        else:
            cast("CProjectDialog", page).show_again()  # what was typed stays; a changed project is read
        if self.m_current != navrail.PROJECT:
            self.m_before_project = self.m_current or navrail.HOME
        self.m_current = navrail.PROJECT
        self.m_stack.setCurrentWidget(page)
        self.m_central.show_page(page)
        self.m_rail.project.setChecked(True)
        self.setWindowTitle(f"{tr('common.project')} · {TITLE}")
        self.refill_command_bar()
        page.show()
        return page

    def leave_project(self) -> None:
        """Esc on the Project page: back to the page it was opened from (Home when that is gone)."""
        before = self.m_before_project
        self.show_app(before if before in self.m_apps else navrail.HOME)

    def show_app(self, key: str) -> QWidget | None:
        """Bring the app ``key`` (or Home) to the front, making its page on its first showing. An older key of an app
        that was merged into another (``SAppSpec.aliases``) brings that app to the front on the mode it stands for."""
        if key == navrail.HOME:
            return self._show_home()
        key, mode = self.resolve(key)
        self.m_asked_mode = (key, mode)
        if self.page_of(key) is None:
            self.m_asked_mode = ("", "")
            return None
        left, self.m_asked_mode = self.m_asked_mode, ("", "")  # a page made just now took it (``take_mode``)
        show_mode = getattr(self.m_pages[key], "show_mode", None)
        if left[1] and show_mode is not None:
            show_mode(left[1])
        self.m_current = key
        self.m_stack.setCurrentWidget(self.m_pages[key])
        self.m_central.show_page(self.m_pages[key])
        self.m_switch_actions[key].setChecked(True)
        self._title(key)
        self.refill_command_bar()
        return self.m_pages[key]

    def resolve(self, key: str) -> tuple[str, str]:
        """(the app, its mode) an app key stands for: an older key of a merged app gives the app that holds it and its
        mode, any other key itself and no mode."""
        return self.m_aliases.get(key, (key, ""))

    def take_mode(self, key: str) -> str:
        """The mode the app ``key`` was asked to show, given once to the page that is being made ("" for none)."""
        asked = self.m_asked_mode
        if asked[0] != key:
            return ""
        self.m_asked_mode = ("", "")
        return asked[1]

    def opening_for(self, key: str) -> tuple[str, ...]:
        """What the command line asked app ``key`` to open (a game, then what to open in it); empty for any other app
        or none asked. The app's page maker opens that instead of the game last open."""
        return self.m_opening[1] if self.m_opening[0] == key else ()

    def set_single(self) -> None:
        """Single-app mode, for an app run alone: the rail and Home are not offered; the window is the app's."""
        self.m_is_single = True
        self.m_switcher.hide()
        self.m_rail.home.setEnabled(False)
        for action in [*self.m_switch_actions.values(), *self.m_window_actions.values()]:
            action.setEnabled(False)  # the keys and Tools > Apps go with the rail
        self.m_central.m_apps.menuAction().setVisible(False)

    def refill_command_bar(self) -> None:
        """The command bar of the front app (Home and the Project page have none)."""
        front = self.m_current in self.m_pages and self._front_window() is not None
        self.m_command_bar.set_commands(self.command_registry() if front else [])

    def _show_home(self) -> QWidget:
        page = self._home()
        page.refresh()  # the game and the project may have changed since it was last shown
        self.m_current = navrail.HOME
        self.m_stack.setCurrentWidget(page)
        self.m_central.show_page(page)
        self.m_rail.home.setChecked(True)
        self.setWindowTitle(f"{tr('nav.home')} · {TITLE}")
        self.refill_command_bar()
        return page

    def page_of(self, key: str) -> QWidget | None:
        """The page of the app ``key``, made (behind the current one) when it is not yet."""
        if key not in self.m_apps:
            return None
        if key not in self.m_pages:
            self.m_game_sync.starting(key)  # it starts on the Toolbox's game when it can show it
            try:
                page = self.m_apps[key].make(self)
            except Exception as exc:  # the reason in the window, the other apps stay usable
                shown = f"{type(exc).__name__}: {exc}"
                page = QLabel(tr("common.could_not_start", title=tr(self.m_apps[key].title), error=shown))
                page.setAlignment(Qt.AlignmentFlag.AlignCenter)
                page.setObjectName(FAILED)
            if isinstance(page, QMainWindow):
                page.setWindowFlags(Qt.WindowType.Widget)  # an app's own window, held as a page of this one
            behaviour.tag_surfaces(page)
            page.windowTitleChanged.connect(lambda _t, k=key: self._title(k))
            self.m_pages[key] = page
            self.m_stack.addWidget(page)
        return self.m_pages[key]

    def app_pages(self) -> list[tuple[str, QWidget]]:
        """The apps that are started: (key, page), without the ones that could not start."""
        return [(key, page) for key, page in self.m_pages.items() if page.objectName() != FAILED]

    def select_game(self, key: str) -> bool:
        """Send every app to the game ``key`` (each asks about its unsaved work first); False when one of the
        questions was cancelled: no app switched."""
        return self.m_game_sync.choose(key)

    def view_file(self, game: str, path: str) -> bool:
        """Show a game file (``game``: ``anno117`` ...) in the Viewer app (``links.VIEW_FILE``); False without one."""
        return links.view_file(game, path)

    def _title(self, key: str) -> None:
        if key == self.m_current:
            own = self.m_pages[key].windowTitle()
            self.setWindowTitle(f"{own} · {TITLE}" if own else f"{tr(self.m_apps[key].title)} · {TITLE}")

    def save_settings(self) -> None:
        collapsed = self.m_rail.collapse.isChecked()
        key = SINGLE_SETTINGS if self.m_is_single else "shell"  # an app run alone leaves the full Toolbox's state be
        last = self.m_before_settings if self.m_current == navrail.SETTINGS else self.m_current
        self.m_settings.apps[key] = {"app": last, navrail.SETTING: collapsed}
        try:
            self.m_settings.save(self.m_settings_path)
        except OSError as exc:
            QMessageBox.warning(self, TITLE, tr("common.could_not_save_settings", error=exc))

    def may_close(self) -> bool:
        """The first step of closing: every page and window of its own that has a ``can_close`` is asked (it asks its
        person about unsaved work and a running job, and releases nothing); one that says no keeps everything open and
        is shown. One without the query agrees."""
        for page in [*self.m_pages.values(), *self.m_own_windows.values()]:
            query = getattr(page, "can_close", None)
            if query is not None and not query():
                if self.m_stack.indexOf(page) >= 0:
                    self.m_stack.setCurrentWidget(page)
                else:
                    page.show()
                    page.raise_()
                return False
        return True

    def closeEvent(self, event) -> None:
        if not self.may_close():
            event.ignore()
            return
        for part in self.m_own_windows.values():  # a job of a window of its own ends at its next step
            getattr(part, "stop_work", lambda: None)()
        for page in self.m_pages.values():  # each app keeps its layout and lets go; the yes it gave is used here
            page.setProperty(widgets.CLOSE_AGREED, hasattr(page, "can_close"))
            is_closed = page.close()
            page.setProperty(widgets.CLOSE_AGREED, False)
            if not is_closed:
                shown = self.m_stack.currentWidget()
                if shown is not None:
                    shown.show()  # a page that agreed before this one refused was hidden by its close
                event.ignore()
                return
        for window in list(self.m_own_windows.values()):  # a window of its own may hold unsaved work (the translation)
            window.setProperty(widgets.CLOSE_AGREED, hasattr(window, "can_close"))
            is_closed = not window.isVisible() or window.close()
            window.setProperty(widgets.CLOSE_AGREED, False)
            if not is_closed:
                window.raise_()
                event.ignore()
                return
        hints = QGuiApplication.styleHints()
        if hints is not None and self._m_follow_system_scheme is not None:
            hints.colorSchemeChanged.disconnect(self._m_follow_system_scheme)
            self._m_follow_system_scheme = None  # a closed window no longer follows the system (nor is closed twice)
        for name, handler in self.m_provided:
            links.withdraw(name, handler)
        for remove in self._m_link_removers:
            remove()
        if self._m_link_search:
            self._m_link_search.stop()
        if self._m_handover:
            self._m_handover.stop()
        self.save_settings()
        super().closeEvent(event)


def aliases_of(apps: Collection[SAppSpec]) -> dict[str, tuple[str, str]]:
    """The older app keys the apps answer to (``SAppSpec.aliases``): key to (app, mode)."""
    return {old: (app.key, mode) for app in apps for old, mode in app.aliases}


def first_apps(
    start: str | None, pages: Collection[str], windows: Collection[str], saved: str | None
) -> tuple[str, str | None]:
    """The page the window opens on and the app window opened over it (None: none) for ``--app start``: a page app
    is the page; an app with a window of its own opens over the page used last (else the first)."""
    page = start if start in pages else saved if saved in pages else next(iter(pages))
    return page, start if start in windows else None


def follow_d3d12_debug(mode: str) -> None:
    """The setting "Direct3D 12 debug layer" into the variable the GPU module reads; a variable set outside wins."""
    from ...render import nativegpu

    if mode in ("1", "gpu") and not os.environ.get(nativegpu.DEBUG_ENV):
        os.environ[nativegpu.DEBUG_ENV] = mode


def opens_on_home(saved: str | None, start: str | None, is_single: bool, is_first: bool) -> bool:
    """Whether the window opens on Home: where it was left, or at a first start (Home then leads with the games); never
    for an app asked for by name or run alone."""
    return (saved == navrail.HOME or is_first) and start is None and not is_single


def run(
    apps: list[SAppSpec],
    start: str | None = None,
    settings_path: Path | None = None,
    parts=None,
    deliveries=None,
    has_smoke: bool = False,
    island_start: SIslandStart | None = None,
    is_single: bool = False,
    opening: tuple[str, ...] = (),
) -> int:
    """The program: the window on the app ``start`` (else the one last used, else the first; an app with a window of
    its own opens that over the last used one), ``island_start`` handed to the Islands app. ``opening``: a game and
    what to open in it on the front app (``CSuiteWindow.opening_for``: its page maker opens it instead of the last game). ``has_smoke``: open every
    app once, say which started, close without saving the settings; 1 when one failed, 2 for an unknown ``start``."""
    aliases = aliases_of(apps)
    if start and start not in (keys := [app.key for app in apps]) and start not in aliases:
        print(f"error: no app {start!r} (the apps: {', '.join(keys)})", file=sys.stderr)
        return 2
    splash.status(tr("common.preparing_graphics"))
    for app in apps:
        if app.prepare is not None:
            app.prepare()
    application = QApplication.instance() or QApplication([sys.argv[0]])
    application.setApplicationName(TITLE)
    collect_on_gui_thread(application)
    path = settings_path or settings_file()
    splash.status(tr("common.reading_settings"))
    settings_existed = path.is_file()  # the setup page asks a person who never had one
    carried = oldinstall.carried_shortcuts(oldinstall.CWinRegistry())  # read before the old install's record is removed
    settings = CSettings.load(path)
    # Qt's style under the look, before the window is made
    theme.use_look(settings.look, settings.backdrop, settings.acrylic)
    from ...render.nativelook import apply_hardware

    apply_hardware(settings.hardware)  # "Hardware acceleration": read when the window makes its 3D device
    from ...render import nativegpu

    nativegpu.want(settings.native_shaders)  # before the start-up stage: it follows the native phases
    follow_d3d12_debug(settings.d3d12_debug)  # before the process's first device
    later = None
    if not has_smoke:  # the game look's shaders, once per game build: what an island needs first (render.shaderstart)
        from ...render import shaderstart

        later = shaderstart.on_start(settings.anno117, settings.renderer, settings.hardware, splash.status,
                                     splash.detail)  # fmt: skip
    splash.status(tr("common.opening_window"))
    window = CSuiteWindow(apps, settings, path, parts, deliveries)
    window.m_island_start = island_start
    if is_single and start:
        window.set_single()
    if has_smoke:
        return smoke_test(application, window)
    saved = window.m_settings.apps.get("shell", {}).get("app")
    start_app = window.resolve(start)[0] if start else start
    first, over = first_apps(
        start_app, window.m_apps, window.m_window_apps, window.resolve(saved)[0] if saved else saved
    )
    is_first = setupchoices.pending(settings, installevents.first_run_pending(), settings_existed)
    at_home = opens_on_home(saved, start, window.m_is_single, is_first)
    splash.status(tr("common.starting_app", app=tr(window.m_apps[first].title)))
    window.m_opening = (first, opening)  # before the page is made: its maker reads it
    window.show_app(navrail.HOME if at_home else start if start and start_app == first else first)  # an alias: its mode
    window.m_opening = ("", ())  # used once: a page made again opens the last game
    window.show()
    if settings.is_read_only:  # a later Toolbox's file, or one that could not be set aside: left untouched
        reason = tr("common.settings_read_only", reason=settings.read_only_reason)
        window.m_notices.post(notify.SNote("settings-read-only", "warning", reason))
    if over is not None:
        window.open_app_window(over)
    window.setup = setuppage.attach(window)
    centralmenu.attach_help_entries(window)
    linuxnotice.attach(window)  # About: the last entry of Help
    if window.m_updates:
        window.m_updates.check_at_start()
    setuppage.first_start(window, settings_existed, carried)
    if later is not None:  # the model variants, in the background (render.shaderstart.CLater)
        later.start()  # its progress is the shader bar's (``shaderbar``)
        application.aboutToQuit.connect(later.stop)
    window.shader_cleanup = shadercleanup.attach(window, settings.anno117)  # compiles a native phase left unused
    attach_cache(window, settings)  # the kept data: its status line, "Remove unused" (the window owns the object)
    return application.exec()


def attach_cache(window, settings, should_start: bool = True):
    """The kept data's part of the window (``cachestatus``): Tools > Remove unused files, and its rebuild as a
    running job of the window (`notify`). ``should_start`` False: no start-up work (a test's)."""
    status = cachestatus.attach(window, settings, should_start)
    return status


def smoke_test(application: QApplication, window: CSuiteWindow) -> int:
    """Every app's page made and shown once, the Project window opened; prints one line per app."""
    failed = []
    window.show()
    for key, app in window.m_apps.items():
        page = window.show_app(key)
        application.processEvents()
        started = page is not None and page.objectName() != FAILED
        print(
            f"{english(app.title)}: {'started' if started else page.text() if isinstance(page, QLabel) else 'no page'}"
        )
        if not started:
            failed.append(key)
    dialog = window.open_project()
    print(f"Project: {'opened' if dialog is not None else 'did not open'}")
    if dialog is not None:
        dialog.close()
    for page in window.m_pages.values():
        page.close()
    window.hide()
    window.deleteLater()
    return 1 if failed or dialog is None else 0
