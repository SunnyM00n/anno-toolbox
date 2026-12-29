"""The UI editor's canvas toolbar (Qt): one row above the canvas with what was deep in the View menu - Select and
Pan, the zoom, Fit, Design and Play, the language of the texts, the window shape, the scene behind, the outlines.
Every entry is an entry of View too; the row only puts them within reach.

``add_view_actions(window, view_menu)`` makes the entries the menu did not have (the two tools, the zoom steps, the
outlines); ``install(window)`` builds the row (``window.canvas_bar``) from the menu's actions, after ``uiframe.menus``.
docs/apps/ui-editor.md, "The window".
"""

from __future__ import annotations

from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QComboBox, QMenu, QToolBar, QToolButton

from ..infra.i18n import N_, tr
from ..suite.shell import accesskeys
from ..suite.widgets import widgets
from ..uiengine import gamelanguages
from .uihost import APP

ZOOMS = (0.25, 0.5, 1.0, 2.0, 4.0)  # the zoom menu's steps [I]


def add_view_actions(window, view_menu) -> QAction:
    """View > Zoom and tools: Select and Pan, the zoom steps and Outlines (kept), the entries the toolbar shows that
    the menu lacked, in a submenu of their own (View has no letters left for that many access keys). Its entry in
    View is returned: the caller gives it a key once the menu is whole."""
    menu = window.tools_menu = view_menu.addMenu(tr("ui.zoom_and_tools"))
    tools = QActionGroup(window)
    for name, text, tip, is_pan in (("select_tool_action", N_("ui.tool_select"), N_("ui.tool_select_tip"), False),
                                    ("pan_tool_action", N_("ui.tool_pan"), N_("ui.tool_pan_tip"), True)):  # fmt: skip
        action = QAction(tr(text), window, checkable=True, checked=not is_pan)
        action.setToolTip(tr(tip))
        action.triggered.connect(lambda _checked=False, is_on=is_pan: setattr(window.preview, "m_is_pan_tool", is_on))
        tools.addAction(action)
        menu.addAction(action)
        setattr(window, name, action)
    menu.addSeparator()
    window.zoom_menu = QMenu(window)  # the toolbar's zoom button opens the same steps
    for zoom in ZOOMS:
        step = menu.addAction(zoom_text(zoom), lambda factor=zoom: window.preview.set_zoom(factor))
        window.zoom_menu.addAction(step)
    menu.addAction(window.fit_action)
    menu.addSeparator()

    def outlines_toggled() -> None:
        window.preview.m_should_show_outlines = window.outlines_action.isChecked()
        window.preview.update()

    window.outlines_action = widgets.kept_switch(window, menu, tr("ui.outlines"), outlines_toggled, (APP, "outlines"))
    window.outlines_action.setToolTip(tr("ui.outlines_tip"))
    clicks = window.preview.m_clicks
    window.click_areas_action = _overlay(window, menu, N_("ui.click_areas"), N_("ui.click_areas_tip"), "click_areas",
                                         lambda is_on: setattr(clicks, "m_shows_clicks", is_on))  # fmt: skip
    window.hidden_widgets_action = _overlay(window, menu, N_("ui.hidden_widgets"), N_("ui.hidden_widgets_tip"), "hidden_widgets",
                                            lambda is_on: setattr(clicks, "m_shows_hidden", is_on))  # fmt: skip
    window.preview.m_should_show_outlines = window.outlines_action.isChecked()
    accesskeys.assign_access_keys(menu.actions(), accesskeys.menu_groups(menu))
    return menu.menuAction()


def _overlay(window, menu, text: str, tip: str, key: str, set_on) -> QAction:
    """A kept switch of the preview's overlays (off until it is asked for): View > Zoom and tools, the toolbar."""

    def toggled() -> None:
        set_on(action.isChecked())
        window.preview.update()

    action = widgets.kept_switch(window, menu, tr(text), toggled, (APP, key), is_checked_by_default=False)
    action.setToolTip(tr(tip))
    set_on(action.isChecked())
    return action


def zoom_text(zoom: float) -> str:
    return f"{round(zoom * 100)} %"  # i18n: ok (a number)


def _menu_button(bar: QToolBar, text: str, menu: QMenu, tip: str = "") -> QToolButton:
    """A button of the row that opens a submenu of View where it stands."""
    button = QToolButton()
    button.setText(text)
    button.setToolTip(tip or text)
    button.setMenu(menu)
    button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    bar.addWidget(button)
    return button


def install(window) -> QToolBar:
    """The row above the canvas, from the actions ``uiframe.menus`` made; the zoom and the language follow the
    preview."""
    bar = window.canvas_bar = QToolBar(tr("ui.canvas_toolbar"))
    bar.setObjectName("uiCanvasBar")
    bar.addAction(window.select_tool_action)
    bar.addAction(window.pan_tool_action)
    bar.addSeparator()
    window.zoom_button = _menu_button(bar, zoom_text(window.preview.m_zoom), window.zoom_menu, tr("ui.zoom"))
    bar.addAction(window.fit_action)
    bar.addSeparator()
    bar.addAction(window.design_mode_action)
    bar.addAction(window.play_mode_action)
    bar.addSeparator()
    box = window.language_box = QComboBox()
    box.setToolTip(tr("ui.preview_language_tip"))
    box.setAccessibleName(tr("ui.preview_language"))
    box.addItem(tr("ui.preview_language_editor"), "")
    for name in gamelanguages.KNOWN:
        box.addItem(gamelanguages.title(name), name)
    box.activated.connect(lambda index: _set_language(window, box.itemData(index)))
    bar.addWidget(box)
    _menu_button(bar, tr("ui.window_shape").replace("&", ""), window.shape_menu)
    _menu_button(bar, tr("ui.backdrop"), window.backdrop_menu, window.backdrop_menu.title().replace("&", ""))
    bar.addAction(window.outlines_action)
    bar.addAction(window.click_areas_action)
    bar.addAction(window.hidden_widgets_action)
    window.preview.view_changed.connect(lambda: follow(window))
    window.canvas_page.layout().insertWidget(1, bar)  # under the document tabs
    follow(window)
    return bar


def _set_language(window, language: str) -> None:
    store = window.preview_panel.m_store
    if store is not None:
        store.set("language", language or None)  # the Preview data's own value: its control follows


def follow(window) -> None:
    """The zoom's number and the language as the preview has them now."""
    window.zoom_button.setText(zoom_text(window.preview.m_zoom))
    store, box = window.preview_panel.m_store, window.language_box
    box.setEnabled(store is not None)
    if store is not None:
        box.setCurrentIndex(max(0, box.findData(store.m_defaults.language or "")))
