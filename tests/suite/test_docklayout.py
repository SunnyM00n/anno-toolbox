"""The core's dock layout (``suite.docklayout``), offscreen: the default arrangement applied when the window is first
shown, the layout kept between starts and reset, a kept layout the window cannot take, and a tab group folded to its
tab strip."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDockWidget, QMainWindow, QTabBar, QTextEdit, QTreeWidget

from annotoolbox.suite import docklayout
from annotoolbox.suite.docklayout import CFold, CKeptLayout

VERSION = 3


def _window(kept: dict, is_folding: bool = False):
    """A window with a dock on the left and a tab group of three below; its kept layout lives in ``kept``."""
    window = QMainWindow()
    window.setCentralWidget(QTextEdit())
    docks = {}
    for name, area in (("Left", Qt.DockWidgetArea.LeftDockWidgetArea), ("A", Qt.DockWidgetArea.BottomDockWidgetArea),
                       ("B", Qt.DockWidgetArea.BottomDockWidgetArea), ("C", Qt.DockWidgetArea.BottomDockWidgetArea)):  # fmt: skip
        dock = docks[name] = QDockWidget(name, window, objectName=name)
        inner = QTreeWidget()
        inner.setMinimumSize(120, 90)
        dock.setWidget(inner)
        window.addDockWidget(area, dock)
    window.tabifyDockWidget(docks["A"], docks["B"])
    window.tabifyDockWidget(docks["B"], docks["C"])
    layout = CKeptLayout(window, lambda: dict(kept), lambda new: (kept.clear(), kept.update(new)), VERSION)
    if is_folding:
        layout.m_fold = CFold(window, [docks["A"], docks["B"], docks["C"]], 220)
    window.resize(1200, 800)
    return window, docks, layout


def _arrange(window, docks) -> None:
    window.resizeDocks([docks["Left"]], [300], Qt.Orientation.Horizontal)


def test_the_default_sizes_are_applied_when_the_window_is_first_shown(qt):
    window, docks, layout = _window({})
    asked = []
    layout.start(lambda: (asked.append(window.width()), _arrange(window, docks)), lambda: asked.append("then"))
    assert asked == [] and layout.m_default is None  # not before the window has its size
    layout.remember()  # nothing to keep yet
    window.resize(1600, 900)
    window.show()
    qt.processEvents()
    assert asked == [1600, "then"] and docks["Left"].width() == 300
    window.hide()
    window.show()
    assert asked == [1600, "then"]  # once
    window.close()


def test_a_window_already_shown_is_arranged_at_once(qt):
    window, docks, layout = _window({})
    window.show()
    layout.start(lambda: _arrange(window, docks))
    qt.processEvents()
    assert layout.m_default is not None and docks["Left"].width() == 300
    window.close()


def test_the_layout_is_kept_between_starts_and_reset_forgets_it(qt):
    kept: dict = {}
    window, docks, layout = _window(kept)
    layout.start(lambda: _arrange(window, docks))
    window.show()
    docks["Left"].hide()
    window.resizeDocks([docks["A"]], [300], Qt.Orientation.Vertical)
    layout.remember()
    assert set(kept) == {"geometry", "state"}  # a window of its own keeps its place too
    window.close()
    again, docks, layout = _window(kept)
    layout.start(lambda: _arrange(again, docks))
    again.show()
    qt.processEvents()
    assert docks["Left"].isHidden() and not docks["A"].isHidden()
    layout.reset()
    qt.processEvents()
    assert not docks["Left"].isHidden() and docks["Left"].width() == 300 and kept == {}
    layout.m_is_kept = False
    docks["Left"].hide()
    layout.remember()
    assert kept == {}  # a window that keeps nothing writes nothing
    again.close()


@pytest.mark.parametrize("kept", [{"state": "bm90IGEgc3RhdGU=", "geometry": "!!"}, {"state": 7}, {"state": ""},
                                  {"geometry": "AAAA"}, {"state": "%%%"}])  # fmt: skip
def test_a_kept_layout_the_window_cannot_take_leaves_the_default(qt, kept):
    window, docks, layout = _window(dict(kept))
    assert docklayout.restore(window, kept, VERSION) is False
    layout.start(lambda: _arrange(window, docks))
    window.show()
    qt.processEvents()
    assert not docks["Left"].isHidden() and docks["Left"].width() == 300
    window.close()


def test_a_layout_of_another_version_is_not_taken(qt):
    window, docks, _layout = _window({})
    window.show()
    docks["Left"].hide()
    kept = docklayout.encode(window, VERSION)
    docks["Left"].show()
    assert docklayout.restore(window, kept, VERSION + 1) is False and not docks["Left"].isHidden()
    assert docklayout.restore(window, kept, VERSION) is True and docks["Left"].isHidden()
    page = docklayout.encode(window, VERSION, "kept-before")
    assert "geometry" in page and page["geometry"] != "kept-before"  # a window of its own gives its own place
    window.close()


def test_a_tab_group_starts_folded_to_its_tab_strip_and_a_click_opens_and_closes_it(qt):
    kept: dict = {}
    window, docks, layout = _window(kept, is_folding=True)
    layout.start(lambda: _arrange(window, docks))
    window.show()
    qt.processEvents()
    fold = layout.m_fold
    assert fold.m_is_folded and all(not docks[name].widget().isVisible() for name in "ABC")
    low = docks["C"].height()
    assert low < 40 and not docks["Left"].widget().isHidden()  # the title's height; the other docks are untouched
    bar = next(bar for bar in window.findChildren(QTabBar) if bar.parent() is window)
    front = bar.currentIndex()
    bar.tabBarClicked.emit((front + 1) % 3)  # a tab of the folded group: it opens
    qt.processEvents()
    open_px = max(docks[name].height() for name in "ABC")
    assert not fold.m_is_folded and open_px == 220 - bar.height()  # the group's height, its tab strip in it
    bar.tabBarClicked.emit((bar.currentIndex() + 1) % 3)  # another tab of the open group: only switches
    assert not fold.m_is_folded
    bar.tabBarClicked.emit(bar.currentIndex())  # the one in front: closed again
    assert fold.m_is_folded
    bar.tabBarClicked.emit(-1)  # beside the tabs: nothing
    assert fold.m_is_folded
    fold.show(docks["B"])
    assert not fold.m_is_folded and not docks["B"].isHidden()
    layout.remember()
    assert kept["folded"] is False and not fold.m_is_folded
    fold.set_folded(True)
    layout.remember()
    assert kept["folded"] is True and fold.m_is_folded  # kept as it stands, and left as it stands
    window.close()
    again, docks, layout = _window({**kept, "folded": False}, is_folding=True)
    layout.start(lambda: _arrange(again, docks))
    again.show()
    assert not layout.m_fold.m_is_folded  # the group was left open: it starts open
    layout.reset()
    assert layout.m_fold.m_is_folded  # the default is folded
    again.close()


def test_a_dock_made_a_window_of_its_own_is_not_folded(qt):
    window, docks, layout = _window({}, is_folding=True)
    layout.start(lambda: _arrange(window, docks))
    window.show()
    layout.m_fold.set_folded(False)
    docks["A"].setFloating(True)
    layout.m_fold.set_folded(True)
    assert docks["A"].widget().isVisible() and not docks["B"].widget().isVisible()
    window.close()


def test_an_apps_layout_lives_in_its_state_of_the_settings_and_its_window_menu_resets_it(qt):
    from types import SimpleNamespace

    from PySide6.QtWidgets import QMenu

    settings = SimpleNamespace(apps={})
    window, docks, _unused = _window({})
    layout = docklayout.for_app(window, settings, "viewer", lambda: _arrange(window, docks), VERSION)
    menu = QMenu(window)
    reset = docklayout.add_reset(menu, layout)
    window.show()
    qt.processEvents()
    assert docks["Left"].width() == 300 and settings.apps == {"viewer": {}}  # nothing kept before the window closes
    docks["Left"].hide()
    layout.remember()
    assert set(settings.apps["viewer"]["layout"]) == {"geometry", "state"}
    window.close()
    again, docks, _unused = _window({})
    docklayout.for_app(again, settings, "viewer", lambda: _arrange(again, docks), VERSION)
    again.show()
    qt.processEvents()
    assert docks["Left"].isHidden()
    again.close()
    reset.trigger()
    assert settings.apps["viewer"]["layout"] == {} and menu.actions()[-1] is reset and menu.actions()[0].isSeparator()
    assert (docklayout.LEFT_PX, docklayout.RIGHT_PX) == (300, 360)
