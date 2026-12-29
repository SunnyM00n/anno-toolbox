"""The navigation rail down the window's left side (Qt): Home first, then the apps, and at the foot Project, the apps that
open a window of their own, Manage apps and Settings. The rail shows icon and label, or only the icon when it is
collapsed (the choice is kept in the app's settings under ``SETTING``).

``build(window, apps, window_apps, key_of)`` makes the tool bar and returns ``SRail``, whose actions the window wires
(``show_app``, ``open_project`` ...); the rail holds no logic of its own. The apps' keys (Ctrl+1 and on) are the
window's (``shell.app_shortcut``); Home has none, it is the first entry and Alt+Home. docs/ux-design.md, "The shell".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt
from PySide6.QtGui import QAction, QActionGroup, QIcon, QKeySequence
from PySide6.QtWidgets import QSizePolicy, QStyle, QStyleOptionToolButton, QStylePainter, QToolBar, QToolButton, QWidget

from ...infra.i18n import tr
from ..apps.extspecs import SAppSpec
from ..widgets import icons

HOME = "home"  # the Home page's key, beside the apps'
PROJECT = "project"  # the Project page's key: a page of the window, shown from the rail's foot
SETTINGS = "settings"  # the Settings page's key, likewise
SETTING = "rail_collapsed"  # in the settings' ``apps["shell"]``
ICON_PX = 24
LEFT_PX = 6  # the space left of a button's icon


@dataclass
class SRail:
    """The rail's tool bar and every action on it; the window connects the ones that are not apps."""

    toolbar: QToolBar
    home: QAction
    project: QAction
    manage: QAction
    settings: QAction
    collapse: QAction
    apps: dict[str, QAction] = field(default_factory=dict)
    windows: dict[str, QAction] = field(default_factory=dict)
    painter: CLeftAligned | None = None  # draws the buttons' content at the left


def style_of(is_collapsed: bool) -> Qt.ToolButtonStyle:
    return Qt.ToolButtonStyle.ToolButtonIconOnly if is_collapsed else Qt.ToolButtonStyle.ToolButtonTextBesideIcon


def _option_of(button: QToolButton) -> QStyleOptionToolButton:
    """What the style needs to draw ``button`` (``QToolButton.initStyleOption`` is not callable from outside)."""
    option = QStyleOptionToolButton()
    option.initFrom(button)
    option.text, option.icon, option.iconSize = button.text(), button.icon(), button.iconSize()
    option.toolButtonStyle, option.arrowType = button.toolButtonStyle(), Qt.ArrowType.NoArrow
    option.subControls = QStyle.SubControl.SC_ToolButton
    option.features = QStyleOptionToolButton.ToolButtonFeature.None_
    if button.autoRaise():
        option.state |= QStyle.StateFlag.State_AutoRaise
    option.state |= QStyle.StateFlag.State_On if button.isChecked() else QStyle.StateFlag.State_Raised
    if button.isDown():
        option.state |= QStyle.StateFlag.State_Sunken
    return option


class CLeftAligned(QObject):
    """Draws the rail's buttons with the icon and the label at the left edge: a tool button centres them, so the icons
    of entries with labels of different lengths would not line up. The look draws the background and the content."""

    def eventFilter(self, watched, event) -> bool:
        if (
            event.type() != QEvent.Type.Paint
            or not isinstance(watched, QToolButton)
            or watched.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        ):
            return False
        option = _option_of(watched)
        painter = QStylePainter(watched)
        panel = QStyleOptionToolButton(option)
        panel.text, panel.icon = "", QIcon()
        painter.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, panel)
        label = QStyleOptionToolButton(option)  # a label centred in just its own width stands at the left
        label.rect = QRect(LEFT_PX, 0, min(watched.sizeHint().width(), watched.width() - LEFT_PX), watched.height())
        painter.drawControl(QStyle.ControlElement.CE_ToolButtonLabel, label)
        return True


def align_left(bar: QToolBar, action: QAction, painter: CLeftAligned) -> None:
    """Draw the content of the button of ``action`` at the left."""
    button = bar.widgetForAction(action)
    if isinstance(button, QToolButton):  # not the spacer, a widget
        button.installEventFilter(painter)


def equalize(bar: QToolBar) -> None:
    """Give every button of the bar the width of the widest, so the left edges line up (a vertical tool bar centres
    buttons of different widths). Called again where a width changes: collapsing, the look, the interface size."""
    buttons = [found for action in bar.actions() if isinstance(found := bar.widgetForAction(action), QToolButton)]
    for button in buttons:
        button.setMinimumWidth(0)
    width = max((button.sizeHint().width() for button in buttons), default=0) + LEFT_PX
    for button in buttons:
        button.setMinimumWidth(width)


def build(
    window,
    apps: list[SAppSpec],
    window_apps: dict[str, SAppSpec],
    key_of: Callable[[int], str],
    is_collapsed: bool = False,
) -> SRail:
    """The rail of ``window``'s apps: ``key_of(n)`` is the shortcut of the n-th app (from 1)."""
    bar = QToolBar(tr("common.apps"), window)
    bar.setMovable(False)
    bar.setFloatable(False)
    bar.setObjectName("appSwitcher")
    bar.setIconSize(QSize(ICON_PX, ICON_PX))
    bar.setToolButtonStyle(style_of(is_collapsed))
    window.addToolBar(Qt.ToolBarArea.LeftToolBarArea, bar)
    group = QActionGroup(window)
    group.setExclusive(True)
    collapse = QAction(icons.icon("menu"), tr("nav.collapse"), window, toolTip=tr("nav.collapse_tip"))
    collapse.setCheckable(True)
    collapse.setChecked(is_collapsed)
    collapse.toggled.connect(lambda collapsed: bar.setToolButtonStyle(style_of(collapsed)))
    home = QAction(icons.icon("home"), tr("nav.home"), window, checkable=True, toolTip=tr("nav.home_tip"))
    home.setShortcut(QKeySequence("Alt+Home"))
    group.addAction(home)
    project = QAction(
        icons.icon("project"),
        tr("common.project"),
        window,
        checkable=True,
        toolTip=tr("common.tip.open_project_mod_every_app"),
    )
    group.addAction(project)
    manage = QAction(icons.icon("app_external"), tr("appapi.manage_apps"), window, toolTip=tr("appapi.manage_apps_tip"))
    settings = QAction(
        icons.icon("settings"), tr("nav.settings"), window, checkable=True, toolTip=tr("nav.settings_tip")
    )
    group.addAction(settings)  # a page of the window, as Project is
    rail = SRail(bar, home, project, manage, settings, collapse)
    bar.addAction(collapse)
    bar.addAction(home)
    for number, app in enumerate(apps, 1):
        key = key_of(number)
        tooltip = f"{tr(app.summary)} ({key})" if key else tr(app.summary)
        action = QAction(icons.icon(app.icon), tr(app.title), window, checkable=True, toolTip=tooltip)
        if key:
            action.setShortcut(QKeySequence(key))
        group.addAction(action)
        bar.addAction(action)
        rail.apps[app.key] = action
    spacer = QWidget()
    spacer.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
    bar.addWidget(spacer)
    bar.addAction(project)
    for key, app in window_apps.items():
        action = QAction(icons.icon(app.icon), tr(app.title), window, toolTip=tr(app.summary))
        bar.addAction(action)
        rail.windows[key] = action
    bar.addAction(manage)
    bar.addAction(settings)
    painter = CLeftAligned(bar)
    for action in bar.actions():
        if action is not collapse:  # the collapse button is the rail's top, drawn as it is
            align_left(bar, action, painter)
    rail.painter = painter
    equalize(bar)
    collapse.toggled.connect(lambda _collapsed: equalize(bar))
    return rail
