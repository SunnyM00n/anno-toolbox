"""The island editor's View menu (Rendering, Layers and what the view shows) and the 117 island's Save as choice, built
on the window's actions (``desktoptools.make_actions``; the items' homes are in ``toolitems``). Plan:
``docs/apps/island-editor.md`` ("Layout").
"""

from __future__ import annotations

from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QMenu

from ...infra.i18n import N_, tr
from ...suite.widgets import qualitydialog
from ..toolitems import ITEMS, MENU, SItem
from .desktopeditor import LOOKS, set_shipped

LAYER_IDS = tuple(item.id for item in ITEMS if item.home == MENU and item.at == ("view", "layers"))
SHOWN_IDS = (*LAYER_IDS, "", "foliage", "show_hidden")  # the view's "Show" menu; "" is a separator
BASICS = (
    ("shadows", N_("islands.shadows"), N_("islands.sun_shadows_following_camera")),
    ("particles", N_("islands.particles"), N_("islands.particle_effects_models_steam_smoke")),
    ("particles_frozen", N_("islands.freeze_particles"), N_("islands.hold_particle_effects_they")),
)


def view_menu(window) -> QMenu:
    """View: Rendering (the looks, the quality and the Performance switches), Layers, what else the view shows and
    Focus on the selection. The window keeps the look actions (``m_look_actions``) for ``sync``."""
    view = window.menuBar().addMenu(tr("common.menu.view"))
    rendering = view.addMenu(tr("common.menu.rendering"))
    _looks(window, rendering)
    layers = view.addMenu(tr("islands.layers"))
    layers.addActions([window.m_actions[id] for id in LAYER_IDS if id in window.m_actions])
    view.addSeparator()
    view.addActions([window.m_actions[id] for id in ("foliage", "show_hidden", "focus") if id in window.m_actions])
    return view


def _looks(window, rendering: QMenu) -> None:
    window.m_look_actions = {}
    window.m_look_tips = {}
    looks = LOOKS if window.m_app.m_games is None else ()  # the rules and looks are 117's and 2070's
    for key, label, tip in (*BASICS, *looks):
        if key == "shadows" and "perf_shadows" in window.m_actions:  # the Performance switch of that name is this entry
            action = window.m_actions["perf_shadows"]
            rendering.addAction(action)
        else:
            action = rendering.addAction(tr(label))
            action.setCheckable(True)
            action.triggered.connect(
                lambda is_checked, key=key: window.m_doc and window.m_doc.set_look(key, is_checked)
            )
        action.setToolTip(tr(tip))
        window.m_look_actions[key] = action
        window.m_look_tips[key] = action.toolTip()
        if key == "particles_frozen":
            rendering.addSeparator()
    window.m_shipped_action = rendering.addAction(tr("islands.shipped_shaders"))
    window.m_shipped_action.setCheckable(True)
    window.m_shipped_action.triggered.connect(lambda is_checked: set_shipped(window, is_checked))
    quality = rendering.addMenu(tr("islands.menu.rendering_quality"))
    quality.setToolTip(tr("islands.tip.how_much_view_draws_117"))
    window.m_quality_actions = qualitydialog.add_actions(quality, window.set_quality)
    performance = [id for id in window.m_actions if id.startswith("perf_") and id != "perf_shadows"]
    if performance:
        menu = rendering.addMenu(tr("islands.menu.performance"))
        for id in performance:
            menu.addAction(window.m_actions[id])


def target_menu(window, file: QMenu, item: SItem | None) -> None:
    """File > Save 117 island as: replaces the original, or a new island (``window.m_target_actions``, by choice);
    ``item``: the ``target`` item, None where the window's games have no such island."""
    window.m_target_actions = []
    if item is None:
        return
    menu = file.addMenu(tr("islands.menu.save_as"))
    menu.setToolTip(tr(item.tip))
    group = QActionGroup(menu)
    for k, choice in enumerate(item.choices):
        action = menu.addAction(tr(choice))
        action.setCheckable(True)
        action.setActionGroup(group)
        action.triggered.connect(lambda _checked=False, k=k: window.target_picked(k))
        window.m_target_actions.append(action)
