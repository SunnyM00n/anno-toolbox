"""What the window does about the Toolbox's kept data (docs/build-cache.md, "The window's part"): the start-up
housekeeping (the move out of the workspace, what an earlier removal left, the pictures' cap), the look at the games for an
update with the status line while indexes are rebuilt, and the offer to remove what is unused.

``attach(window, settings)`` is the entry (``suite.shell.shell``). Everything slow runs off the window's thread, and nothing
is deleted before the person says so in the window (the cap on pictures excepted: it only drops what can be made again).
"""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMessageBox

from ... import __version__
from ...infra import keptclean, keptinfo, keptplace, keptservice, keptwatch
from ...infra.i18n import N_, tr
from ...othergames import installs
from ...sources import gamewatch
from ..background import emit_named
from ..carry import keptmove
from ..widgets import widgets, windowkit
from . import centralmenu

SETTING = "cachecleanup"  # Settings.apps' entry: what the person answered to the offer
SETTLE_RECHECK_MS = 30_000  # [I] how long to wait before looking again at a game that was just being written
SIZE_MB = 1e6
WHY = {
    "older build": N_("common.cache_why_older_build"),
    "install gone": N_("common.cache_why_install_gone"),
    "old lists": N_("common.cache_why_old_lists"),
    "small source folder": N_("common.cache_why_small_source_folder"),
    "old copy": N_("common.cache_why_old_copy"),
}  # ``keptclean.SUnused.why`` -> the id of how the offer names it


def size_text(size_bytes: int) -> str:
    """A size as the offer and the Storage page show it."""
    if size_bytes >= 1e9:
        return f"{size_bytes / 1e9:,.1f} GB"
    return f"{size_bytes / SIZE_MB:,.0f} MB" if size_bytes >= SIZE_MB else f"{size_bytes / 1e3:,.0f} kB"


def games_in_use(settings) -> dict[str, Path]:
    """The installed games the settings name that are there: key -> folder."""
    found: dict[str, Path] = {}
    for key in installs.GAMES:
        folder = str(getattr(settings, key, "") or "").strip()
        if folder and Path(folder).is_dir():
            found[key] = Path(folder)
    return found


def current_builds(settings) -> dict[tuple[str, str], str]:
    """Each game in use: (game, install) -> the folder name of its build now, so the cleanup never offers it."""
    out: dict[tuple[str, str], str] = {}
    for key, folder in games_in_use(settings).items():
        place = installs.GAMES[key].place(folder)
        if place is not None:
            out[key, place.install] = keptplace.folder_name(place.build)
    return out


def housekeeping(settings) -> None:
    """The start-up work: finish an earlier removal, move a game's index sets out of the workspace once, and hold the
    pictures under their cap. Plain functions of the store; the window runs this on a thread."""
    workspace = getattr(settings, "workspace", "") or None
    keptclean.retry_pending(workspace)
    for key in games_in_use(settings):
        keptmove.migrate_game(settings.old_index_dir(key), settings.index_dir(key))
    editor = [Path(workspace) / keptinfo.EDITOR_CACHE] if workspace else []
    keptclean.prune_pictures(max(int(getattr(settings, "cache_cap_gb", 10)), 1) * 1024**3, editor)


class CCacheStatus(QObject):
    """The status line, the update watch and the offer of one window (module docstring)."""

    progress = Signal(str, int, int, bool)  # game, done, total, is_finished: from the build's thread
    offered = Signal(object, bool)  # (the items to remove or an error, asked by the menu)
    removed = Signal(object)
    settling = Signal()  # a game's newest archive is young: look again later
    started = Signal()  # the start-up housekeeping is done

    def __init__(self, window, settings) -> None:
        super().__init__(window)
        self.m_window, self.m_settings = window, settings
        self.started.connect(self._after_housekeeping)
        self.m_watch = keptwatch.CGameWatch(gamewatch.look)
        self.m_is_busy = False
        self.m_tasks = windowkit.tasks_of(window)  # the rebuild shows as a running job
        self.m_game_tasks: dict[str, int] = {}  # game -> the running job of its rebuild
        self.progress.connect(self._progress)
        self.offered.connect(self._offered)
        self.removed.connect(self._removed)
        self.settling.connect(lambda: QTimer.singleShot(SETTLE_RECHECK_MS, self.look_at_games))
        stop = keptservice.subscribe(keptservice.CACHE_PROGRESS, self._relay)
        self.destroyed.connect(lambda _object=None, stop=stop: stop())

    def _after_housekeeping(self) -> None:
        """The first look at the games and, once per program version, the search for what is unused."""
        self.look_at_games()
        state = self.m_settings.apps.setdefault(SETTING, {})
        if state.get("seen") != __version__:
            state["seen"] = __version__
            self.look_for_unused()

    # the update watch and the status line

    def look_at_games(self) -> None:
        """Look at each game in use (about 40 file stats each); an update that has settled starts a build ahead."""

        def work() -> None:
            for key, folder in games_in_use(self.m_settings).items():
                change = self.m_watch.check(key, folder)
                if change is keptwatch.EChange.CHANGED:
                    keptservice.build_ahead(key, folder)
                elif change is keptwatch.EChange.SETTLING:
                    self._emit("settling")

        threading.Thread(target=work, name="cache-watch", daemon=True).start()

    def _relay(self, game: str, name: str, done: int, total: int, is_finished: bool) -> None:
        self._emit("progress", game, done, total, is_finished)

    def _progress(self, game: str, done: int, total: int, is_finished: bool) -> None:
        if is_finished:
            ended = self.m_game_tasks.pop(game, None)
            if ended is not None:
                self.m_tasks.end(ended)
            return
        title = installs.GAMES[game].name if game in installs.GAMES else game
        text = tr("common.cache_rebuilding", game=title, done=done + 1, total=total)
        if game not in self.m_game_tasks:  # a rebuild of its own per game: one ending does not end the other
            self.m_game_tasks[game] = self.m_tasks.begin(text, in_place_s=0.0)
        self.m_tasks.update(self.m_game_tasks[game], done / total if total else None, text)

    # the offer

    def look_for_unused(self, is_menu: bool = False) -> None:
        """Find what is unused off the window's thread; the question follows (``is_menu``: also say when none)."""
        if self.m_is_busy:
            return
        self.m_is_busy = True
        workspace = getattr(self.m_settings, "workspace", "") or None

        def work() -> None:
            try:
                found = keptclean.plan(current_builds(self.m_settings), workspace)
            except OSError as error:  # a cache folder that cannot be read: nothing offered
                found = error
            self._emit("offered", found, is_menu)

        threading.Thread(target=work, name="cache-unused", daemon=True).start()

    def _offered(self, found, is_menu: bool) -> None:
        self.m_is_busy = False
        state = self.m_settings.apps.setdefault(SETTING, {})
        items = [] if isinstance(found, Exception) else found
        if not items:
            if is_menu:
                QMessageBox.information(
                    self.m_window, tr("common.cache_cleanup_title"), tr("common.cache_cleanup_none")
                )
            return
        if not is_menu and state.get("answer") == "never":
            return
        choice = self.ask(items, is_menu)
        if not is_menu and choice != "later":
            state["answer"] = choice
        if choice == "remove":
            self._remove(items)

    def ask(self, items: list[keptclean.SUnused], is_menu: bool) -> str:
        """The question with the size shown: Remove, Not now and (at the start) Don't ask again."""
        total = sum(item.size_bytes for item in items)
        reasons = sorted({item.why for item in items})
        lines = [tr("common.cache_cleanup_question", count=f"{len(items):,}", size=size_text(total))]
        lines.append(
            tr(
                "common.cache_cleanup_kinds",
                kinds=", ".join(tr(WHY[why]) for why in reasons),
            )
        )
        roles = QMessageBox.ButtonRole
        choices = [
            ("remove", tr("common.cache_cleanup_remove"), roles.AcceptRole),
            ("later", tr("common.cache_cleanup_not_now"), roles.RejectRole),
        ]
        if not is_menu:
            choices.append(("never", tr("common.cache_cleanup_never"), roles.NoRole))
        return widgets.ask_choice(
            self.m_window,
            tr("common.cache_cleanup_title"),
            "\n\n".join(lines),
            choices,
            default="later",
            escape="later",
        )

    def _remove(self, items: list[keptclean.SUnused]) -> None:
        self.m_is_busy = True
        workspace = getattr(self.m_settings, "workspace", "") or None

        def work() -> None:
            self._emit("removed", keptclean.remove(items, workspace))

        threading.Thread(target=work, name="cache-remove", daemon=True).start()

    def _removed(self, done: keptclean.SRemoved) -> None:
        self.m_is_busy = False
        text = tr("common.cache_cleanup_done", count=f"{done.count:,}", size=size_text(done.freed_bytes))
        if done.busy:
            text += "\n" + tr("common.cache_cleanup_busy", count=len(done.busy), first=done.busy[0])
        QMessageBox.information(self.m_window, tr("common.cache_cleanup_title"), text)

    def _emit(self, signal: str, *arguments) -> None:
        """The signal named ``signal``, from a job's thread."""
        emit_named(self, signal, *arguments)


def attach(window, settings, should_start: bool = True) -> CCacheStatus:
    """The Tools menu's "Remove unused files", the start-up housekeeping, the watch for a game update (at the start
    and whenever the application gets the focus again) and, once, the offer of what the older layouts left.
    ``should_start`` False: the menu entry only (a test's)."""
    status = CCacheStatus(window, settings)
    menu = centralmenu.menu_of(window, centralmenu.TOOLS)
    action = QAction(tr("common.cache_cleanup_menu"), window)
    action.triggered.connect(lambda _checked=False: status.look_for_unused(is_menu=True))
    menu.addAction(action)

    if not should_start:
        return status

    def start() -> None:
        housekeeping(settings)
        status._emit("started")

    threading.Thread(target=start, name="cache-start", daemon=True).start()
    application = QApplication.instance()
    if isinstance(application, QApplication):
        application.applicationStateChanged.connect(
            lambda state: status.look_at_games() if state == Qt.ApplicationState.ApplicationActive else None
        )
    return status
