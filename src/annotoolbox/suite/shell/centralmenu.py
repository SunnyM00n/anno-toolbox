"""The Toolbox window's one menu bar, in a fixed order: File, Edit, View, the front app's own menus, Tools, Window,
Help. What means the same in every app (Project, Open game, Save, the one Settings entry, Quit, the apps, Help) is
central; the front app's menus are merged in while it is in front (docs/start/suite.md, "The menu bar").

``CCentralMenus(shell)`` builds the menus on the Toolbox window's bar, ``show_page(page)`` takes an app in front. An app
says what is central with ``mark(action_or_menu, slot)`` where it builds its menus (``GAME``, ``QUIT``, ``SETTINGS``
dropped; ``SAVE`` lifted into the central Save); a page may answer ``menu_window()`` and emit ``menus_changed``.
"""

from __future__ import annotations

import re

from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import QMainWindow, QMenu

from ...infra.i18n import tr
from ...sources import gametree
from ..widgets import widgets
from . import accesskeys, commands
from .help import crashreport

SLOT = "centralSlot"  # the property that carries a mark
GAME, SAVE, QUIT, SETTINGS = "game", "save", "quit", "settings"  # entries the central menus answer
FILE, TOOLS, WINDOW, HELP = "file", "tools", "window", "help"  # the menus an app's menu of that name merges into
DROPPED = (GAME, QUIT, SETTINGS)
REACH = "centralReach"  # the property ``reach`` sets on a submenu whose entries are listed
BAR_PLACE, BAR_ICON = "centralBarPlace", "centralBarIcon"  # the properties ``on_bar`` sets
SETTINGS_KEY = "Ctrl+,"  # the one Settings entry's key, in the Toolbox window and in an app's own window


def mark(item: QAction | QMenu, slot: str):
    """Say that ``item`` (an action, or a menu by its action) is the app's version of the central entry ``slot``."""
    action = item.menuAction() if isinstance(item, QMenu) else item
    action.setProperty(SLOT, slot)
    return item


def reach(menu: QMenu) -> QMenu:
    """Say that the entries of the app's submenu ``menu`` are commands of their own: ``adopt`` lists them (the palette,
    the keys) under the submenu's name, where it lists no entry of a submenu otherwise."""
    menu.menuAction().setProperty(REACH, True)
    return menu


def settings_entry(menu: QMenu, run) -> QAction:
    """The Settings entry of an app's own File menu, with the key it has everywhere: marked, so the Toolbox's window
    shows its one entry in its place."""
    action = QAction(tr("common.settings_dots"), menu)
    action.setShortcut(QKeySequence(SETTINGS_KEY))
    action.triggered.connect(lambda _c=False: run())
    menu.addAction(action)
    mark(action, SETTINGS)
    return action


def on_bar(action: QAction | None, place: int, icon: str = "") -> None:
    """Put the app's entry ``action`` on the command bar at ``place`` (1 is the first) with the icon ``icon`` (a key of
    ``widgets.icons.ICONS``); the entry stays in its menu. ``adopt`` reads it."""
    if action is not None:
        action.setProperty(BAR_PLACE, place)
        action.setProperty(BAR_ICON, icon)


def slot_of(action: QAction) -> str:
    return action.property(SLOT) or ""


def plain(text: str) -> str:
    """``text`` without its access key."""
    return text.replace("&&", "\0").replace("&", "").replace("\0", "&&")


def menu_of(window, key: str) -> QMenu:
    """The central menu ``key`` of a suite window; a window without them (a plain one) has one Help menu for all."""
    central = getattr(window, "m_central", None)
    if central is not None:
        return central.menu_of(key)
    title = tr("islands.help")
    found = next((action.menu() for action in window.menuBar().actions() if action.text() == title), None)
    return found or window.menuBar().addMenu(title)


def attach_help_entries(window) -> list[QAction]:
    """The Toolbox window's own entries of the Help menu: Report a crash (``crashreport.show`` for ``window``)."""
    report = QAction(tr("central.crash_report"), window)
    report.triggered.connect(lambda _checked=False: crashreport.show(window))
    menu_of(window, HELP).addAction(report)
    return [report]


def key_of(command_id: str) -> QKeySequence:
    """The key the key map gives a central command (one place says it: ``commands.standard``)."""
    return QKeySequence(commands.standard_registry().get(command_id).keys[0])


def adopt(window: QMainWindow, app: str) -> list[commands.SCommand]:
    """The commands an app's menus carry today, read from ``window``'s menu bar: its entries enter the registry with
    the keys they have (as the app's own, ``legacy`` for the keys the map has no word on), so the clash test and the
    shortcut list see them. The menus themselves stay the app's."""
    found: list[commands.SCommand] = []
    seen: set[str] = set()
    for top in window.menuBar().actions():
        menu = top.menu()
        if not isinstance(menu, QMenu):
            continue
        path = plain(top.text()).lower()
        entries = [a for a in menu.actions() if not a.isSeparator() and not a.menu() and slot_of(a) not in DROPPED]
        for sub in menu.actions():  # the submenus that ask to be listed, after the menu's own entries
            inner = sub.menu()
            if isinstance(inner, QMenu) and sub.property(REACH):
                entries += [a for a in inner.actions() if not a.isSeparator() and not a.menu()]
        for order, action in enumerate(entries):
            slug = re.sub(r"[^a-z0-9]+", "-", plain(action.text()).lower()).strip("-") or "entry"
            command_id = f"{app}.{re.sub(r'[^a-z0-9]+', '-', path).strip('-') or 'menu'}.{slug}"
            while command_id in seen:
                command_id += "-2"
            seen.add(command_id)
            keys = tuple(key.toString() for key in action.shortcuts())
            found.append(
                commands.SCommand(
                    command_id,
                    scope=commands.APP,
                    app=app,
                    menu=(path,),
                    order=order,
                    literal=plain(action.text()),
                    legacy=keys,
                    keys=keys,
                    bar=int(action.property(BAR_PLACE) or 0),
                    icon=str(action.property(BAR_ICON) or ""),
                    is_checkable=action.isCheckable(),
                    enabled_when=action.isEnabled,
                    run=lambda found=action: found.trigger(),
                )  # fmt: skip
            )
    return found


def trigger_key(window: QMainWindow, key: str) -> bool:
    """Run the entry of ``window``'s menus that carries ``key`` (an app's own Go to, for the palette's); False when
    there is none that can run."""
    wanted = QKeySequence(key)
    for action in window.findChildren(QAction):
        if action.isEnabled() and wanted in action.shortcuts():
            action.trigger()
            return True
    return False


def menu_window(page) -> QMainWindow | None:
    """The window whose menus stand for the page: what it answers, else the page when it is a window."""
    pick = getattr(page, "menu_window", None)
    if callable(pick):
        return pick()
    return page if isinstance(page, QMainWindow) else None


class CCentralMenus:
    """The menus of one suite window (``shell``) and the front app's merged into them."""

    def __init__(self, shell) -> None:
        self.m_shell = shell
        self.m_bar = shell.menuBar()
        self.m_base: dict[QAction, str] = {}  # a central entry's text without its access key
        self.m_added: list[tuple[object, QAction]] = []  # (menu or bar, action) of the front app, to take away again
        self.m_watched: set[int] = set()  # the pages whose ``menus_changed`` is followed
        self.m_front = None  # the page whose menus are shown
        self.m_menus: dict[str, QMenu] = {}
        self._file()
        self._tools()
        self._window()
        self._help()
        for menu in self.m_menus.values():
            menu.aboutToShow.connect(self.rekey)

    def _make(self, key: str, title: str) -> QMenu:
        menu = self.m_bar.addMenu(plain(title))
        self.m_menus[key] = menu
        return menu

    def _file(self) -> None:
        shell = self.m_shell
        file = self._make(FILE, tr("common.menu.file"))
        file.addAction(tr("central.project"), shell.open_project)
        self.m_games = file.addMenu(plain(tr("common.menu.open_game")))
        group = QActionGroup(self.m_games)
        group.setExclusive(True)
        self.m_game_actions: dict[str, QAction] = {}
        for key, name in gametree.GAMES.items():
            act = self.m_games.addAction(name, lambda _c=False, k=key: shell.select_game(k))
            act.setCheckable(True)
            group.addAction(act)
            self.m_game_actions[key] = act
        self.m_games.aboutToShow.connect(self.enable_games)
        file.addSeparator()
        self.m_save_slot = file.addAction(tr("central.save"))
        widgets.enable_unless(self.m_save_slot, tr("central.no_document"))
        self.m_file_tail = file.addSeparator()
        self.m_settings_entry = file.addAction(
            tr("common.settings_dots"), lambda _c=False: shell.edit_settings(), QKeySequence(SETTINGS_KEY)
        )
        file.addSeparator()
        file.addAction(tr("islands.quit"), shell.close, key_of("shell.quit"))

    def _tools(self) -> None:
        """Tools: the front app's own tools, then the apps, the live link and the console commands; what looks after
        the kept data is added below them (``menu_of(window, TOOLS)``)."""
        shell = self.m_shell
        tools = self._make(TOOLS, tr("common.menu.tools"))
        self.m_tools_anchor = tools.addSeparator()  # the front app's entries go above it
        self.m_tools_anchor.setVisible(False)
        self.m_apps = tools.addMenu(plain(tr("common.apps")))
        for act in shell.m_switch_actions.values():  # the switcher's own actions: their keys stay theirs
            self.m_apps.addAction(act)
        self.m_apps.addSeparator()
        for act in shell.m_window_actions.values():  # the apps with a window of their own, as the switcher has them
            self.m_apps.addAction(act)
        self.m_apps.addSeparator()
        self.m_apps.addAction(tr("central.manage_apps"), shell.open_apps_manager)
        tools.addAction(tr("central.game_link"), shell.open_link_panel)
        tools.addAction(tr("central.cmd_command_palette"), shell.open_command_palette, key_of("shell.palette"))
        tools.addAction(tr("central.debug_commands"), shell.open_palette)
        tools.addAction(shell.m_output.toggleViewAction())  # the Output: the notes' history
        tools.addSeparator()

    def add_window_app(self, action: QAction) -> None:
        """An app with a window of its own that was switched on while the Toolbox runs: in Tools > Apps after the other
        such apps, above Manage apps."""
        self.m_apps.insertAction(self.m_apps.actions()[-2], action)

    def _window(self) -> None:
        window = self._make(WINDOW, tr("common.menu.window"))
        self.m_full_screen = QAction(tr("central.full_screen"), window)
        self.m_full_screen.setShortcut(key_of("shell.full_screen"))
        self.m_full_screen.triggered.connect(self.toggle_full_screen)
        window.addAction(self.m_full_screen)
        self.m_full_screen.setCheckable(True)
        self.m_window_anchor = window.addSeparator()
        self.m_window_anchor.setVisible(False)
        window.aboutToShow.connect(lambda: self.m_full_screen.setChecked(self.m_shell.isFullScreen()))

    def _help(self) -> None:
        help_ = self._make(HELP, tr("islands.help"))
        self.m_help_anchor = help_.addSeparator()  # the front app's entries go above it
        self.m_help_anchor.setVisible(False)

    def toggle_full_screen(self) -> None:
        if self.m_shell.isFullScreen():
            self.m_shell.showNormal()
        else:
            self.m_shell.showFullScreen()

    def menu_of(self, key: str) -> QMenu:
        return self.m_menus[key]

    def enable_games(self) -> None:
        """Open game: the selected game ticked, a game without a folder greyed with the reason."""
        settings = self.m_shell.m_settings
        for key, act in self.m_game_actions.items():
            folder = getattr(settings, key, "")
            act.setChecked(settings.game == key)
            why = "" if folder else tr("central.no_game_folder", game=gametree.GAMES[key])
            widgets.enable_unless(act, why)

    # the front app
    def show_page(self, page) -> None:
        """The menus of the app ``page`` shown in the bar, the menus of the app before it taken away."""
        self.clear()
        self.m_front = page
        changed = getattr(page, "menus_changed", None)
        if changed is not None and id(page) not in self.m_watched:
            self.m_watched.add(id(page))
            changed.connect(lambda: self.m_front is page and self.menus_changed(page))
        window = menu_window(page)
        if window is not None:
            window.menuBar().hide()  # the one bar is this window's
            self._merge(window)
        self.rekey()

    def menus_changed(self, page) -> None:
        """The front app made other menus (its mode changed): the bar's menus and the command bar follow."""
        self.show_page(page)
        self.m_shell.refill_command_bar()

    def clear(self) -> None:
        for holder, action in self.m_added:
            holder.removeAction(action)
        self.m_added.clear()
        self.m_save_slot.setVisible(True)
        self.m_tools_anchor.setVisible(False)
        self.m_window_anchor.setVisible(False)
        self.m_help_anchor.setVisible(False)

    def _target(self, action: QAction) -> str:
        found = slot_of(action)
        if found:
            return found
        title = plain(action.text())
        titles = {
            plain(tr("common.menu.file")): FILE,
            plain(tr("common.menu.tools")): TOOLS,
            plain(tr("common.menu.window")): WINDOW,
            plain(tr("islands.help")): HELP,
        }
        return titles.get(title, "")

    def _merge(self, window: QMainWindow) -> None:
        """The app's menus into the bar: one named as a central menu joins it, the others stand between File and
        Tools with Edit and View first, then in the app's order."""
        first = [plain(tr("common.menu.edit")), plain(tr("common.menu.view"))]
        own: list[QAction] = []
        for action in window.menuBar().actions():
            menu = action.menu()
            if menu is None:
                continue
            target = self._target(action)
            if target in self.m_menus:
                self._into(target, menu)
            else:
                own.append(action)
        own.sort(key=lambda action: first.index(plain(action.text())) if plain(action.text()) in first else len(first))
        for action in own:
            self.m_bar.insertAction(self.m_menus[TOOLS].menuAction(), action)
            self.m_added.append((self.m_bar, action))

    def _into(self, target: str, menu: QMenu) -> None:
        """The entries of an app's menu in the central menu ``target``: the dropped ones left out, the Save lifted."""
        central = self.m_menus[target]
        entries: list[QAction] = []
        for act in menu.actions():
            slot = slot_of(act)
            if slot == SAVE and self.m_save_slot.isVisible():
                self.m_save_slot.setVisible(False)
                self._add(central, act, self.m_save_slot)
            elif slot in DROPPED or (act.isSeparator() and (not entries or entries[-1].isSeparator())):
                continue
            else:
                entries.append(act)
        while entries and entries[-1].isSeparator():
            entries.pop()
        if not entries:
            return
        before = {FILE: self.m_file_tail, TOOLS: self.m_tools_anchor, HELP: self.m_help_anchor}.get(target)
        anchor = {TOOLS: self.m_tools_anchor, WINDOW: self.m_window_anchor, HELP: self.m_help_anchor}.get(target)
        if anchor is not None:
            anchor.setVisible(True)
        for act in entries:
            self._add(central, act, before)

    def _add(self, menu: QMenu, action: QAction, before: QAction | None) -> None:
        menu.insertAction(before, action)
        self.m_added.append((menu, action))

    # access keys
    def rekey(self) -> None:
        """Every central entry and title gets an access key that the front app's entries in the same place do not
        carry (the app's own keys stay): redone at each switch and each time a central menu opens."""
        shown = {action for _holder, action in self.m_added}
        away = accesskeys.access_letters(action.text() for holder, action in self.m_added if holder is self.m_bar)
        titles = [self.m_menus[k].menuAction() for k in self.m_menus]
        for act, text in zip(
            titles, accesskeys.access_keys([plain(action.text()) for action in titles], away), strict=True
        ):
            act.setText(text)
        for menu in (*self.m_menus.values(), self.m_games):
            mine = [
                action
                for action in menu.actions()
                if action not in shown and not action.isSeparator() and action.isVisible()
            ]
            for action in mine:
                action.setText(self.m_base.setdefault(action, plain(action.text())))
            entries = [action for action in menu.actions() if not action.isSeparator()]
            accesskeys.assign_access_keys(mine, [entries])
