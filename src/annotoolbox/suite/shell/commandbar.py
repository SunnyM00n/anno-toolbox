"""The command bar (Qt): the front app's primary commands in one row under the menu bar, the same in every app.

A command asks for a place with ``SCommand.bar`` (1 is the first); the others of the app's commands that carry one of
``PRIMARY_KEYS`` (new, open, save, undo, redo, export, build, run) follow in that order, so an app that has not placed
anything still shows its basics. At most ``LIMIT`` buttons; the rest stay in the menus and the palette. The bar is
hidden when the front app has none. ``CCommandBar.set_commands`` takes the commands (``shell.command_registry``),
``refresh`` reads the enabled state again (a timer does it while the bar is shown). docs/ux-design.md, "The shell".
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QToolBar

from ...infra.i18n import tr
from ..widgets import icons
from . import commands

PRIMARY_KEYS = ("Ctrl+N", "Ctrl+O", "Ctrl+S", "Ctrl+Z", "Ctrl+Y", "Ctrl+E", "Ctrl+Shift+B", "F5")
LIMIT = 10
POLL_MS = 400
ICON_PX = 16


def primary(found: Iterable[commands.SCommand]) -> list[commands.SCommand]:
    """The commands of the bar, in order: the ones that placed themselves, then the app's commands by ``PRIMARY_KEYS``."""
    runnable = [command for command in found if command.run is not None and command.app]
    placed = sorted((command for command in runnable if command.bar > 0), key=lambda command: command.bar)
    taken = {command.id for command in placed}
    by_key: list[commands.SCommand] = []
    for key in PRIMARY_KEYS:
        wanted = commands.normalize_key(key)
        for command in runnable:
            if command.id not in taken and wanted in command.keys:
                by_key.append(command)
                taken.add(command.id)
                break
    return [*placed, *by_key][:LIMIT]


class CCommandBar(QToolBar):
    """The bar: one text button (and its icon, when the command has one) per command."""

    def __init__(self, parent=None) -> None:
        super().__init__(tr("common.command_bar"), parent)
        self.setObjectName("commandBar")
        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(ICON_PX, ICON_PX))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setAccessibleName(tr("common.command_bar"))
        self.m_commands: list[commands.SCommand] = []
        self.m_timer = QTimer(self)
        self.m_timer.setInterval(POLL_MS)
        self.m_timer.timeout.connect(self.refresh)
        self.hide()

    def set_commands(self, found: Iterable[commands.SCommand]) -> None:
        """Show the primary commands of ``found`` (none: the bar goes)."""
        self.clear()
        self.m_commands = primary(found)
        for command in self.m_commands:
            action = QAction(command.text(), self)
            if command.icon:
                action.setIcon(icons.icon(command.icon))
            key = command.keys[0] if command.keys else ""
            action.setToolTip(f"{command.text()} ({key})" if key else command.text())
            action.triggered.connect(lambda _checked=False, run=command.run: run() if run is not None else None)
            self.addAction(action)
        self.setVisible(bool(self.m_commands))
        if self.m_commands:
            self.m_timer.start()
        else:
            self.m_timer.stop()
        self.refresh()

    def refresh(self) -> None:
        for action, command in zip(self.actions(), self.m_commands, strict=False):
            action.setEnabled(command.is_enabled())
