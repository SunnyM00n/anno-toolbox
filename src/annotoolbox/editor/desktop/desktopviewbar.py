"""The island editor's viewport bar: the settings of how the view looks and moves - camera mode, field of view, speed,
Go to - and a menu button for what the view shows (the layers). Plan: ``docs/apps/island-editor.md``
("Layout").
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QLabel, QLineEdit, QMenu, QSlider, QToolBar, QToolButton

from ...infra.i18n import tr
from ...islandkit.view import flycamera
from ..modes import available
from ..toolitems import SItem

FOV_RANGE = (20, 90)
SPEED_RANGE = (0.25, 4.0)


class CViewportBar(QToolBar):
    """Camera mode, FOV, Speed and Go to; ``shown`` is the menu button's menu (the layers). ``fieldChanged(id, value)``
    for Go to, ``modeChanged(mode)``, ``fovChanged(degrees)`` and ``speedChanged(value)`` for the camera."""

    fieldChanged = Signal(str, object)
    modeChanged = Signal(str)
    fovChanged = Signal(int)
    speedChanged = Signal(float)

    def __init__(self, goto: SItem | None, shown: QMenu, parent=None) -> None:
        super().__init__(tr("islands.viewport_bar"), parent)
        self.setObjectName("islandsViewport")
        self.setMovable(False)
        self.setFloatable(False)
        self.setAccessibleName(tr("islands.viewport_bar"))
        self.m_goto_item = goto
        self.m_camera_mode = QComboBox()
        self.m_camera_mode.addItems([tr(label) for label in flycamera.LABELS.values()])
        self.m_camera_mode.setToolTip(tr("islands.tip.orbit_about_pivot_fly_freely"))
        self.m_camera_mode.setAccessibleName(tr("islands.camera"))
        self.m_camera_mode.currentIndexChanged.connect(lambda k: self.modeChanged.emit(flycamera.MODES[k]))
        self.m_fov = QSlider(Qt.Orientation.Horizontal)
        self.m_fov.setRange(*FOV_RANGE)
        self.m_fov.setValue(45)
        self.m_fov.setFixedWidth(110)
        self.m_fov.setAccessibleName(tr("islands.fov"))
        self.m_fov_label = QLabel("45°")
        self.m_fov.valueChanged.connect(self._fov)
        self.m_speed = QDoubleSpinBox(minimum=SPEED_RANGE[0], maximum=SPEED_RANGE[1], singleStep=0.25, value=1.0)
        self.m_speed.setDecimals(2)
        self.m_speed.setAccessibleName(tr("islands.speed"))
        self.m_speed.valueChanged.connect(self.speedChanged.emit)
        for text, widget in (
            (tr("islands.camera"), self.m_camera_mode),
            (tr("islands.fov"), self.m_fov),
            ("", self.m_fov_label),
            (tr("islands.speed"), self.m_speed),
        ):
            if text:
                self.addWidget(QLabel(" " + text + " "))
            self.addWidget(widget)
        self.m_goto = None
        if goto is not None:
            self.addSeparator()
            self.m_goto = QLineEdit(placeholderText=tr(goto.label))
            self.m_goto.setMinimumWidth(190)
            self.m_goto.setToolTip(tr(goto.tip))
            self.m_goto.setAccessibleName(tr("common.go_to_menu").replace("&", ""))
            self.m_goto.returnPressed.connect(lambda field=self.m_goto: self.fieldChanged.emit(goto.id, field.text()))
            self.addWidget(self.m_goto)
        self.addSeparator()
        self.m_shown = QToolButton()
        self.m_shown.setText(tr("islands.menu.show"))
        self.m_shown.setMenu(shown)
        self.m_shown.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.addWidget(self.m_shown)

    def _fov(self, degrees: int) -> None:
        self.m_fov_label.setText(f"{degrees}°")
        self.fovChanged.emit(degrees)

    def apply_state(self, state: dict) -> None:
        """Go to needs an island."""
        if self.m_goto is not None and self.m_goto_item is not None:
            self.m_goto.setEnabled(available(self.m_goto_item.requirement, state))
        self.m_shown.setEnabled(bool(state.get("island")))


def shown_menu(parent, actions: dict[str, QAction], ids: Iterable[str]) -> QMenu:
    """The menu of what the view shows: the layers, then the other view switches (``ids`` in order, "" a separator)."""
    menu = QMenu(tr("islands.menu.show"), parent)
    for id in ids:
        if not id:
            menu.addSeparator()
        elif id in actions:
            menu.addAction(actions[id])
    return menu
