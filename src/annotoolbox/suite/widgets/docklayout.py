"""A window's dock layout for every app (Qt): the default arrangement, the one the person left kept between starts
(also from an earlier ``LAYOUT_VERSION``), Window > Reset layout, a tab group closed to its tab strip.

``CKeptLayout(window, read, write, version)``: ``start(arrange)`` runs ``arrange`` when the window is first shown and
lays the kept layout over it; ``remember`` keeps, ``reset`` goes back. ``encode`` and ``restore`` are the two steps;
``CFold`` folds a tab group; ``arrange_kit(window, kind, docks)`` stands an app's docks in the regions of its type
(``docktypes``). docs/tool-suite.md, "The kept dock layout".
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import QByteArray, QEvent, QObject, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QDockWidget, QMainWindow, QMenu, QTabBar

from ...infra.i18n import tr
from ..look import behaviour
from . import docktypes

STATE, GEOMETRY, FOLDED = "state", "geometry", "folded"  # the keys of a kept layout
UNBOUND_PX = 16777215  # Qt's "no maximum" for a widget's size
LEFT_PX = 300  # an app's left region at its first start [I]
RIGHT_PX = 360  # its right region [I]
BOTTOM_PX = 220  # the folded group's height when opened [I]
LAYOUT_VERSION = 2  # 2: the dock kit's regions (``arrange_kit``); a layout of version 1 is restored as it was kept
AREAS = {
    docktypes.LEFT: Qt.DockWidgetArea.LeftDockWidgetArea,
    docktypes.RIGHT: Qt.DockWidgetArea.RightDockWidgetArea,
    docktypes.BOTTOM: Qt.DockWidgetArea.BottomDockWidgetArea,
}


def encode(window: QMainWindow, version: int, geometry: str = "") -> dict:
    """The window's docks as a kept layout (plain text values); its size and place too when it is a window of its
    own, else ``geometry`` as it was kept before (a page of another window has none to give)."""
    if window.isWindow():
        geometry = bytes(window.saveGeometry().toBase64().data()).decode("ascii")
    state = bytes(window.saveState(version).toBase64().data()).decode("ascii")
    return {GEOMETRY: geometry, STATE: state} if geometry else {STATE: state}


def restore(window: QMainWindow, kept: dict, version: int) -> bool:
    """Lay a kept layout over the window; False when it holds none the window can take (another version, docks that
    are gone, text that is no layout): the window stays as it is."""
    geometry, state = kept.get(GEOMETRY), kept.get(STATE)
    if isinstance(geometry, str) and geometry:
        window.restoreGeometry(QByteArray.fromBase64(geometry.encode("ascii", "replace")))
    if not isinstance(state, str) or not state:
        return False
    data = QByteArray.fromBase64(state.encode("ascii", "replace"))
    # a layout kept under an earlier version still carries over: the docks it names are laid out as it left them
    return any(window.restoreState(data, found) for found in range(version, 0, -1))


class CKeptLayout(QObject):
    """One window's kept dock layout. ``read()`` gives what was kept (a dict, empty for none), ``write(layout)``
    keeps one; ``version`` is raised when the docks change, an older kept layout is then left alone."""

    def __init__(
        self, window: QMainWindow, read: Callable[[], dict], write: Callable[[dict], None], version: int
    ) -> None:
        super().__init__(window)
        self.m_window, self.m_read, self.m_write, self.m_version = window, read, write, version
        self.m_is_kept = True  # False: neither read nor written (a test, a picture of the window)
        self.m_default: QByteArray | None = None
        self.m_fold: CFold | None = None  # a tab group that starts folded, kept with the layout
        self._m_arrange: Callable[[], None] | None = None
        self._m_then: Callable[[], None] | None = None

    def start(self, arrange: Callable[[], None], then: Callable[[], None] | None = None) -> None:
        """Arrange the docks by ``arrange`` and lay the kept layout over it: now when the window is shown, else when
        it is first shown; ``then`` runs after it (what the window does with the docks from there)."""
        self._m_arrange, self._m_then = arrange, then
        if self.m_window.isVisible():
            self._begin()
        else:
            self.m_window.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if watched is self.m_window and event.type() == QEvent.Type.Show and self.m_default is None:
            self.m_window.removeEventFilter(self)
            self._begin()
        return False

    def _begin(self) -> None:
        if self._m_arrange is not None:
            self._m_arrange()
        self.m_default = self.m_window.saveState(self.m_version)
        kept = self.m_read() if self.m_is_kept else {}
        if kept:
            restore(self.m_window, kept, self.m_version)
        if self.m_fold is not None:
            self.m_fold.set_folded(bool(kept.get(FOLDED, True)) if kept else True)
        if self._m_then is not None:
            self._m_then()

    def remember(self) -> None:
        """Keep the layout as it is now (nothing before the window was first shown: there is none yet)."""
        if not self.m_is_kept or self.m_default is None:
            return
        fold = self.m_fold
        is_folded = fold is not None and fold.m_is_folded
        if fold is not None:
            fold.set_folded(False)  # the state holds the group's open height
        layout = encode(self.m_window, self.m_version, str(self.m_read().get(GEOMETRY, "")))
        if fold is not None:
            layout[FOLDED] = is_folded
            fold.set_folded(is_folded)
        self.m_write(layout)

    def reset(self) -> None:
        """Window > Reset layout: every dock back where it started, the kept layout forgotten."""
        if self.m_default is None:
            return
        if self.m_fold is not None:
            self.m_fold.set_folded(False)
        self.m_window.restoreState(self.m_default, self.m_version)
        if self._m_arrange is not None:
            self._m_arrange()  # the sizes again: a state holds them in proportion only
        if self.m_fold is not None:
            self.m_fold.set_folded(True)
        if self.m_is_kept:
            self.m_write({})


def for_app(
    window: QMainWindow, settings, app: str, arrange: Callable[[], None], version: int = LAYOUT_VERSION
) -> CKeptLayout:
    """An app window's kept layout, started: it lives under ``layout`` in the app's state of the settings
    (``settings.apps[app]``); ``arrange`` gives the docks their sizes at the first start and after a reset."""
    state = settings.apps.setdefault(app, {})
    kept = CKeptLayout(
        window, lambda: dict(state.get("layout") or {}), lambda new: state.__setitem__("layout", new), version
    )
    kept.start(arrange)
    return kept


def arrange_kit(window: QMainWindow, kind: str, docks: dict[str, QDockWidget]) -> CFold | None:
    """Put an app's docks where its type has them (``docktypes``): each region's docks tabbed in the plan's order,
    the first in front, their contents on the content layer. ``docks`` holds the docks by role; a role the type has
    no place for is a mistake, a role the app lacks is left out. Returns the bottom group's fold (None without one);
    the caller hands it to ``CKeptLayout.m_fold`` and arranges the sizes with ``size_kit``."""
    plan = docktypes.plan_of(kind)
    for role in docks:
        docktypes.region_of(kind, role)  # a role the type does not have raises
    for region in docktypes.REGIONS:
        held = [docks[role] for role in plan.in_region(region) if role in docks]
        for dock in held:
            window.addDockWidget(AREAS[region], dock)
            behaviour.mark(dock, behaviour.CONTENT)
        for first, second in zip(held, held[1:], strict=False):
            window.tabifyDockWidget(first, second)
        if held:
            held[0].raise_()
    bottom = [docks[role] for role in plan.bottom if role in docks]
    return CFold(window, bottom, BOTTOM_PX) if bottom else None


def size_kit(window: QMainWindow, kind: str, docks: dict[str, QDockWidget]) -> None:
    """The regions' first sizes (the arrange step of a kept layout): the left and the right one, side by side."""
    plan = docktypes.plan_of(kind)
    sides = [
        (docks[roles[0]], px)
        for roles, px in ((plan.left, LEFT_PX), (plan.right, RIGHT_PX))
        if roles[:1] and roles[0] in docks
    ]
    if sides:
        window.resizeDocks([dock for dock, _px in sides], [px for _dock, px in sides], Qt.Orientation.Horizontal)


def add_reset(menu: QMenu, kept: CKeptLayout) -> QAction:
    """Window > Reset layout for ``kept``, after the docks' entries; the entry (the caller keys it)."""
    menu.addSeparator()
    return menu.addAction(tr("islands.reset_layout"), kept.reset)


class CFold(QObject):
    """A tab group of docks that closes to its title and tab strip: folded, the docks' contents are hidden and the
    group is as low as its title; a click on a tab opens it, a click on the tab in front closes it again."""

    def __init__(self, window: QMainWindow, docks: Sequence[QDockWidget], open_px: int) -> None:
        super().__init__(window)
        self.m_window, self.m_docks, self.m_open_px = window, list(docks), open_px
        self.m_is_folded = False
        self._m_bars: list[QTabBar] = []
        for dock in self.m_docks:
            dock.dockLocationChanged.connect(lambda _area: self.watch())
            dock.topLevelChanged.connect(lambda _floating: self.watch())

    def _grouped(self) -> list[QDockWidget]:
        """The docks still docked in the window (one made a window of its own is left alone)."""
        return [dock for dock in self.m_docks if not dock.isFloating() and dock.widget() is not None]

    def set_folded(self, is_folded: bool) -> None:
        if is_folded == self.m_is_folded:
            return
        docks = self._grouped()
        self.m_is_folded = is_folded
        for dock in self.m_docks:
            is_closed = is_folded and dock in docks
            dock.widget().setVisible(not is_closed)
            dock.setMaximumHeight(dock.minimumSizeHint().height() if is_closed else UNBOUND_PX)
        if not is_folded and docks:
            self.m_window.resizeDocks(docks[:1], [self.m_open_px], Qt.Orientation.Vertical)
        self.watch()

    def show(self, dock: QDockWidget) -> None:
        """Bring ``dock`` to the front, the group open."""
        dock.show()
        dock.raise_()
        if dock in self.m_docks:
            self.set_folded(False)

    def watch(self) -> None:
        """Listen to the tab strips the window has now (Qt makes them anew when docks move)."""
        for bar in self.m_window.findChildren(QTabBar):
            if bar.parent() is not self.m_window or bar in self._m_bars:
                continue
            self._m_bars.append(bar)
            bar.destroyed.connect(lambda _gone=None, old=bar: self._m_bars.remove(old) if old in self._m_bars else None)
            bar.tabBarClicked.connect(lambda index, clicked=bar: self._clicked(clicked, index))

    def _clicked(self, bar: QTabBar, index: int) -> None:
        """A tab of the window clicked (before it comes to the front): one of this group opens it, the one in front
        of the open group closes it."""
        ours = {dock.windowTitle() for dock in self._grouped()}
        if index < 0 or bar.tabText(index) not in ours:
            return
        if self.m_is_folded:
            self.set_folded(False)
        elif index == bar.currentIndex():
            shown = [dock.height() for dock in self._grouped() if dock.isVisible()]
            self.m_open_px = max(shown, default=self.m_open_px)  # it opens again as high as the person left it
            self.set_folded(True)
