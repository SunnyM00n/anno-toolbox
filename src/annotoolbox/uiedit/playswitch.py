"""The editor's Design / Play switch (Qt): two checkable actions with F5 and Shift+F5 in a toolbar of their own.

``switch_actions(window, set_active)`` is the entry; each page's Play mode (``playmode`` for the Phoenix files, the
old interface's page) gives it what turning on and off does. It names no engine.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import QToolBar

from ..infra.i18n import N_, tr


def switch_actions(window, set_active: Callable[[bool], None], view_menu=None, has_bar: bool = True) -> QToolBar | None:
    """``window.design_mode_action`` and ``window.play_mode_action``, in ``view_menu`` when given and in a toolbar
    of their own (``has_bar`` False: the window puts them into a row it has)."""
    group = QActionGroup(window)
    bar = None
    if has_bar:
        bar = QToolBar(tr("ui.play_toolbar"), window)
        bar.setObjectName("uiPlayBar")
    for name, text, tip, keys, is_play in (
        ("design_mode_action", N_("ui.play_design_mode"), N_("ui.play_design_mode_tip"), "Shift+F5", False),
        ("play_mode_action", N_("ui.play_play_mode"), N_("ui.play_play_mode_tip"), "F5", True),
    ):
        action = QAction(tr(text), window, checkable=True, checked=not is_play, shortcut=QKeySequence(keys))
        action.setToolTip(tr(tip))
        action.triggered.connect(lambda _checked=False, is_play=is_play: set_active(is_play))
        group.addAction(action)
        if view_menu is not None:
            view_menu.addAction(action)
        if bar is not None:
            bar.addAction(action)
        setattr(window, name, action)
    if bar is not None:
        window.addToolBar(bar)
    return bar
