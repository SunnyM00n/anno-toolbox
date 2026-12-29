"""The UI editor's docks (Qt): eight docks in three regions - Files and the Gallery over the Outline on the left, the
Inspector, the Preview data and the Data sources on the right, the Bindings, the Animation and the Problems below
(with an extension's Comparison) - their sizes, the layout kept between starts, and what each shows while it is empty.

``build(window, files)`` makes them from the panels ``uiframe.build`` made; ``set_open`` closes them until a game is
open, ``set_empty`` shows each one's hint until a file is open, ``show`` brings one to the front, ``remember`` and
``reset`` are the kept layout's (``suite.widgets.docklayout``). docs/apps/ui-editor.md, "The window".
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QDockWidget, QLabel, QSplitter, QTabBar, QVBoxLayout, QWidget

from ..infra.i18n import N_, tr
from ..suite.widgets import docklayout, emptystate
from . import buildcheck, checkdock, contractdock, previewpanel
from .uihost import APP

LEFT_PX, RIGHT_PX, BOTTOM_PX = 300, 360, 260  # the regions' sizes at the first start [I]
LAYOUT_VERSION = 1  # raise it when the docks change: an older kept layout is then left alone
LEFT, RIGHT, BOTTOM = (Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea,
                       Qt.DockWidgetArea.BottomDockWidgetArea)  # fmt: skip
# what a dock merged from several panels is called from: the panel's old dock -> the dock that holds it now
MERGED = {"Sample values": "Preview data", "Preview settings": "Preview data", "States and events": "Animation",
          "Sequence": "Animation", "Checks": "Problems", "Layout checks": "Problems"}  # fmt: skip


class _CStaleStrips(QObject):
    """Qt keeps the tab strips of tabbed docks in view after the docks were closed before the window's first layout:
    they float over the empty page. While the docks are closed, a strip that holds tabs is hidden again after each
    layout; Qt shows the strips of the docks it lays out when they open."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.m_window = window
        window.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Show, QEvent.Type.Resize):
            QTimer.singleShot(0, self.hide_strips)
        return False

    def hide_strips(self) -> None:
        window = self.m_window
        if window.m_docks_shown is None:
            return  # the docks are open
        for bar in window.findChildren(QTabBar, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if bar.count():
                bar.hide()


def _titled(title: str, widget: QWidget) -> QWidget:
    """A panel under its heading (a part of a merged dock)."""
    part = QWidget()
    column = QVBoxLayout(part)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(2)
    heading = QLabel(tr(title))
    font = heading.font()
    font.setBold(True)
    heading.setFont(font)
    heading.setMargin(3)
    column.addWidget(heading)
    column.addWidget(widget, 1)
    return part


def _merged(orientation: Qt.Orientation, *parts: tuple[str, QWidget]) -> QSplitter:
    """Panels side by side (or one over the other) in one dock, each under its heading, the bar between them movable."""
    split = QSplitter(orientation)
    for title, widget in parts:
        split.addWidget(_titled(title, widget))
    return split


def _hinted(window, key: str, widget: QWidget, text: str) -> emptystate.CHinted:
    window.m_hinted[key] = emptystate.CHinted(widget, tr(text))
    return window.m_hinted[key]


def build(window, files: QWidget) -> None:
    """The docks, tabbed into their regions and closed until a game is open; the sizes follow when the window is
    first shown (``docklayout.CKeptLayout``)."""
    window.m_hinted = {}
    vertical, horizontal = Qt.Orientation.Vertical, Qt.Orientation.Horizontal
    samples = _hinted(window, "Sample values", window.sample_panel, N_("ui.empty_samples"))
    data = _merged(vertical, (previewpanel.TITLE, window.preview_panel), (N_("ui.sample_values"), samples))
    animation = _merged(horizontal, (N_("ui.states_events"), window.states), (N_("common.sequence"), window.sequence))
    problems = _merged(
        horizontal,
        (N_("ui.references"), window.checks),
        (checkdock.TITLE, window.layout_checks),
        (buildcheck.TITLE, window.build_checks),
    )
    made = (("Files", N_("common.files"), files, LEFT),
            ("Gallery", N_("ui.gallery"), window.gallery, LEFT),
            ("Outline", N_("ui.outline"), _hinted(window, "Outline", window.element_tree, N_("ui.empty_outline")), LEFT),
            ("Inspector", N_("ui.inspector"), _hinted(window, "Inspector", window.props_page, N_("ui.empty_inspector")), RIGHT),
            ("Preview data", N_("ui.preview_data"), data, RIGHT),
            ("Data sources", N_("ui.data_sources"), _hinted(window, "Data sources", window.model_tabs, N_("ui.empty_data_sources")), RIGHT),
            ("Bindings", N_("ui.bindings"), _hinted(window, "Bindings", window.graph_pages, N_("ui.empty_bindings")), BOTTOM),
            ("Animation", N_("ui.dock_animation"), _hinted(window, "Animation", animation, N_("ui.empty_animation")), BOTTOM),
            ("Problems", N_("ui.problems"), _hinted(window, "Problems", problems, N_("ui.empty_problems")), BOTTOM),
            ("Contract", N_("ui.contract"), _hinted(window, "Contract", window.contract_tabs, N_("ui.empty_contract")), BOTTOM),
            *((("Comparison", window.compare.title, window.compare_panel, BOTTOM),) if window.compare else ()))  # fmt: skip
    window.docks = {}
    for key, name, widget, area in made:
        # the comparison's title comes from an extension already translated; tr would look it up as an id again
        dock = QDockWidget(name if key == "Comparison" else tr(name), window)
        dock.setObjectName(f"ui{key.replace(' ', '')}")  # fixed: the kept layout finds the dock by it
        dock.setWidget(widget)
        window.addDockWidget(area, dock)
        window.docks[key] = dock
    window.docks["Contract"].visibilityChanged.connect(lambda shown: contractdock.show(window) if shown else None)
    docks = window.docks
    window.splitDockWidget(docks["Files"], docks["Outline"], vertical)
    for group in (("Files", "Gallery"), ("Inspector", "Preview data", "Data sources"),
                  ("Bindings", "Animation", "Problems", "Contract", "Comparison")):  # fmt: skip
        held = [docks[key] for key in group if key in docks]
        for first, second in zip(held, held[1:], strict=False):
            window.tabifyDockWidget(first, second)
        held[0].raise_()
    settings = window.settings.apps.setdefault(APP, {})
    window.m_layout = docklayout.CKeptLayout(
        window,
        lambda: dict(settings.get("layout") or {}),
        lambda kept: settings.__setitem__("layout", kept),
        LAYOUT_VERSION,
    )
    window.m_layout.m_fold = docklayout.CFold(
        window, [dock for dock in docks.values() if window.dockWidgetArea(dock) == BOTTOM], BOTTOM_PX
    )
    window.m_docks_shown = None  # the docks to show again when a game opens; None: they are open
    window.m_stale_strips = _CStaleStrips(window)
    set_empty(window, True)
    set_open(window, False)
    window.m_layout.start(lambda: _arrange(window), lambda: set_open(window, window.game is not None))


def _arrange(window) -> None:
    """The regions' sizes at the first start (and after Reset layout): with the docks shown, or Qt has none to size."""
    set_open(window, True)
    docks = window.docks
    window.resizeDocks([docks["Files"], docks["Inspector"]], [LEFT_PX, RIGHT_PX], Qt.Orientation.Horizontal)
    window.resizeDocks([docks["Bindings"]], [BOTTOM_PX], Qt.Orientation.Vertical)


def set_open(window, is_open: bool) -> None:
    """Close every dock while no game is open, and show the ones that were open again when one is."""
    if is_open and window.m_docks_shown is not None:
        shown, window.m_docks_shown = window.m_docks_shown, None
        for dock in shown:
            dock.show()
    elif not is_open and window.m_docks_shown is None:
        window.m_docks_shown = [dock for dock in window.docks.values() if not dock.isHidden()]
        for dock in window.m_docks_shown:
            dock.hide()


def set_empty(window, is_empty: bool) -> None:
    """No file is open (or one is): each dock that shows a file's content says what fills it instead."""
    for hinted in window.m_hinted.values():
        hinted.set_empty(is_empty)


def show(window, key: str) -> None:
    """Show a dock and bring it to the front of its tab group, the group below opened; a panel that was a dock of
    its own before the merge is found in the dock that holds it."""
    window.m_layout.m_fold.show(window.docks[MERGED.get(key, key)])


def remember(window) -> None:
    """Keep the layout for the next start (not while the docks are closed for want of a game: that is no layout)."""
    if window.m_docks_shown is None:
        window.m_layout.remember()


def reset(window) -> None:
    """Window > Reset layout."""
    window.m_layout.reset()
    set_open(window, window.game is not None)
