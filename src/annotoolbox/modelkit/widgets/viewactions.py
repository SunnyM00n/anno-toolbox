"""The camera entries of a model window's View menu (Qt): Reset view and the view presets (View from: front, back, left,
right, top). Frame is each window's own.

``add_camera_actions(view_menu, view_of)`` adds them and returns the View from entry and the Reset view entry, so the
window can give them access keys and put Reset view on the Toolbox's command bar; ``view_of`` gives the window's 3D view
when an entry runs (a window may swap its view for another device). docs/apps/viewer.md, "The 3D view".
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu

from ...infra.i18n import N_, tr
from ..modelcamera import CModelCamera

NAMES = {
    "front": N_("viewer.preset.front"),
    "back": N_("viewer.preset.back"),
    "left": N_("viewer.preset.left"),
    "right": N_("viewer.preset.right"),
    "top": N_("viewer.preset.top"),
}
assert set(NAMES) == set(CModelCamera.PRESETS)


def add_camera_actions(view_menu: QMenu, view_of: Callable[[], object]) -> tuple[QAction, QAction]:
    """Add View from (the presets) and Reset view to ``view_menu``: their two entries."""
    presets = view_menu.addMenu(tr("viewer.menu.view_from"))
    for key, text in NAMES.items():
        presets.addAction(tr(text), lambda name=key: view_of().look_from(name))  # type: ignore[attr-defined]
    reset = view_menu.addAction(tr("viewer.reset_view"), lambda: view_of().frame_model())  # type: ignore[attr-defined]
    assert presets is not None and reset is not None
    return presets.menuAction(), reset
