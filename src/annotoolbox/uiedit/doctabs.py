"""The UI editor's document tabs (Qt): one tab above the canvas for every file that is open - the ones opened from
Files and the widget files entered from them - each with its unsaved mark; a middle click closes one, Ctrl+Tab goes
to the next, Alt+Left and Alt+Right go back and forward through the files visited.

``install(window)`` makes the tab strip (``window.doc_tabs``) and the visits; ``refresh`` shows the open files again,
``shown`` notes a file that came to the front, ``close_file`` closes one (asking about unkept edits), ``show_none``
is the window with no file open. docs/apps/ui-editor.md, "The window".
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTabBar

from ..infra.i18n import tr, trn
from ..suite.widgets import widgets
from ..uiengine import galleryentries
from . import designselect, startpage, uidocks
from .uihost import APP

UNSAVED = "● "  # the dot before the name of a file with unkept edits
RECENT = 12  # how many files "Recent files" keeps for a game [I]


class CVisits:
    """The files visited, in order, with a place in them: back and forward as a browser's."""

    def __init__(self) -> None:
        self.m_keys: list[str] = []
        self.m_at = -1

    def current(self) -> str | None:
        return self.m_keys[self.m_at] if 0 <= self.m_at < len(self.m_keys) else None

    def visit(self, key: str) -> None:
        """``key`` came to the front: it follows the current place, what lay ahead of it is dropped; the file a step
        back or forward led to moves nothing."""
        if key == self.current():
            return
        del self.m_keys[self.m_at + 1 :]
        self.m_keys.append(key)
        self.m_at = len(self.m_keys) - 1

    def step(self, by: int) -> str | None:
        """Go back (-1) or forward (1): the file there, None at either end."""
        at = self.m_at + by
        if not 0 <= at < len(self.m_keys):
            return None
        self.m_at = at
        return self.m_keys[at]

    def forget(self, key: str) -> None:
        """A file was closed: it is no place to go back to; two visits of one file that meet become one."""
        kept: list[str] = []
        place = -1
        for index, visited in enumerate(self.m_keys):
            if visited != key and (not kept or kept[-1] != visited):
                kept.append(visited)
            if index == self.m_at:
                place = len(kept) - 1
        self.m_keys, self.m_at = kept, min(place, len(kept) - 1) if kept else -1
        if kept and self.m_at < 0:
            self.m_at = 0


class CDocTabs(QTabBar):
    """The strip of open files; ``picked(key)``: a tab was clicked, ``close_asked(key)``: its cross or the middle
    button."""

    picked = Signal(str)
    close_asked = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setAccessibleName(tr("ui.a11y_open_files"))
        self.setExpanding(False)
        self.setDrawBase(False)
        self.setTabsClosable(True)
        self.setMovable(False)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setUsesScrollButtons(True)
        self.tabBarClicked.connect(lambda index: self.picked.emit(self.tabData(index)) if index >= 0 else None)
        self.tabCloseRequested.connect(lambda index: self.close_asked.emit(self.tabData(index)))

    def keys(self) -> list[str]:
        return [self.tabData(index) for index in range(self.count())]

    def show_files(self, shown: list[tuple[str, str, str, bool]], current: str | None) -> None:
        """The tabs as (key, title, tool tip, has unkept edits), ``current`` in front; nothing is signalled."""
        self.blockSignals(True)
        while self.count() > len(shown):
            self.removeTab(self.count() - 1)
        for index, (key, title, tip, is_dirty) in enumerate(shown):
            if index >= self.count():
                self.addTab("")
            self.setTabText(index, f"{UNSAVED if is_dirty else ''}{title}")
            self.setTabToolTip(index, tip)
            self.setTabData(index, key)
        at = next((index for index, (key, *_rest) in enumerate(shown) if key == current), -1)
        self.setCurrentIndex(at)
        self.setVisible(bool(shown))
        self.blockSignals(False)

    def mouseReleaseEvent(self, event) -> None:
        index = self.tabAt(event.position().toPoint())
        if event.button() == Qt.MouseButton.MiddleButton and index >= 0:
            self.close_asked.emit(self.tabData(index))
            return
        super().mouseReleaseEvent(event)


def install(window) -> None:
    """The tab strip and the visits of ``window``; ``uiframe.build`` puts the strip above the canvas."""
    window.doc_tabs, window.m_visits = CDocTabs(), CVisits()
    window.doc_tabs.hide()
    window.doc_tabs.picked.connect(lambda key: _picked(window, key))
    window.doc_tabs.close_asked.connect(lambda key: _close_asked(window, key))
    window.m_mark_followers.append(lambda: refresh(window))  # after every change of a file's unsaved state


def _picked(window, key: str) -> None:
    from . import modeltab

    if key and modeltab.is_tab(key):
        modeltab.show(window, key)
    elif key:
        window.open_file(key)


def _close_asked(window, key: str) -> None:
    from . import modeltab

    if modeltab.is_tab(key):
        modeltab.close(window, key)
    else:
        close_file(window, key)


def refresh(window) -> None:
    """The tabs of the files open now, each with its mark; the open file's in front."""
    if window.game is None:
        window.doc_tabs.show_files([], None)
        return
    files = window.game.m_files
    shown = []
    for key, doc in window.m_docs.items():
        entry = files.m_entries.get(key)
        shown.append((key, files.title(key), entry.path if entry else key, doc.dirty))
    from . import modeltab

    front = window.m_model_front or (window.doc.m_key if window.doc is not None else None)
    window.doc_tabs.show_files([*shown, *modeltab.tabs(window)], front)


def shown(window, key: str) -> None:
    """A file came to the front: the visits and the game's recent files note it, the canvas and the docks show it."""
    window.m_visits.visit(key)
    kept = window.settings.apps.setdefault(APP, {}).setdefault("recent_files", {})
    recent = kept.get(window.game.m_key)
    kept[window.game.m_key] = galleryentries.used_last(recent if isinstance(recent, list) else [], key, RECENT)
    from . import modeltab

    modeltab.leave(window)
    window.centre.setCurrentWidget(window.canvas_page)
    uidocks.set_empty(window, False)


def go(window, by: int) -> None:
    """View > Back / Forward: the file visited before or after this one (files closed meanwhile are passed over)."""
    key = window.m_visits.step(by)
    while key is not None and (window.game is None or key not in window.game.m_files.m_entries):
        key = window.m_visits.step(by)
    if key is None:
        window.statusBar().showMessage(tr("ui.no_file_back") if by < 0 else tr("ui.no_file_forward"), 4000)
    else:
        window.open_file(key)


def step(window, by: int) -> None:
    """Ctrl+Tab and Ctrl+Shift+Tab: the next or the previous tab, round the ends."""
    keys = window.doc_tabs.keys()
    if len(keys) > 1 and window.doc is not None and window.doc.m_key in keys:
        window.open_file(keys[(keys.index(window.doc.m_key) + by) % len(keys)])


def close_file(window, key: str | None = None) -> None:
    """Close an open file (None: the one in front): its unkept edits are asked about first, then the game's or the
    project's file is what the other files place again. After a running layout, which reads it."""
    key = key or (window.doc.m_key if window.doc is not None else None)
    doc = window.m_docs.get(key) if key else None
    if doc is None or key is None:
        return
    name = window.game.m_files.title(key)
    text = trn("ui.file_edits_not_kept_project", 1) + "\n" + name
    if doc.dirty and not widgets.ask_keep(window, tr("ui.dialog_title"), text, lambda: window._keep(doc)):
        return
    window._when_idle(lambda: _closed(window, key))


def _closed(window, key: str) -> None:
    doc = window.m_docs.pop(key, None)
    if doc is None:
        return
    window.game.m_files.m_live.pop(key, None)
    if window.m_ctx is not None:
        window.m_ctx.forget_file(key)  # what the other files placed of its edited tree goes with it
    window.m_entered.discard(key)
    window.m_visits.forget(key)
    from . import modeltab

    modeltab.forget(window, key)
    if doc is not window.doc:
        window._redraw()  # the open file may place it
        designselect.refresh(window)  # the selection may stand in it: found again, its file decoded again
        return
    window.doc = None
    last = window.m_visits.current()
    follower = last if last in window.m_docs else next(reversed(window.m_docs), None)
    if follower is not None:
        window.open_file(follower)
    else:
        show_none(window)


def show_none(window) -> None:
    """No file is open (a game was just opened, the last file closed): nothing stays to be picked or saved, the
    docks say what fills them, and the canvas gives way to the game's start page."""
    window.doc, window._m_opening = None, None
    window.m_top = window.m_selected = window.m_frame = None
    designselect.reset(window)
    window.element_tree.clear()
    window.preview.show_frame(None, None)
    designselect.frame_shown(window)
    designselect.show_marks(window)
    window.setWindowTitle(tr("ui.ui_editor"))
    uidocks.set_empty(window, True)
    startpage.show(window)
