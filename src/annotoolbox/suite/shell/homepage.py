"""The Home page (Qt): where the Toolbox starts a person who has not chosen an app yet: the games (each found, not set or
not found, with a button that looks for the installed ones and the folders picked in place), the project the apps are on and
the ones opened last, a hint for the command palette and Go to, and a card for every app that opens it, grouped by task.

``CHomePage(apps, window_apps, settings)`` takes the apps as the window has them and answers with signals: ``app_asked``
(a key of ``apps``), ``window_asked`` (an app that opens a window of its own), ``project_asked``, ``project_picked`` (a
recent project's folder), ``settings_asked`` and ``settings_changed`` (a game folder was set: the window saves). It holds no
state of its own; ``refresh`` reads the games and the project again. docs/ux-design.md, "Home".
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...infra.i18n import N_, tr
from ...othergames import installs
from ..apps.extspecs import SAppSpec
from ..project import project
from ..widgets import icons
from . import folderrow

COLUMNS = 3  # cards in a row
CARD_ICON_PX = 32
RECENT_SHOWN = 5  # the projects listed under "Recent projects"
GROUPS = (  # (heading, the apps in it): an app none names stands under "More apps"
    (N_("home.group_edit"), ("islands", "assets", "ui", "maps", "texts", "sound", "saves")),
    (N_("home.group_models"), ("models",)),
    (N_("home.group_mods"), ("mods", "moddiff", "converter")),
)
MORE = N_("home.group_more")


def game_line(game: str) -> str:
    """What the page says about the game every app is on."""
    found = installs.GAMES.get(game)
    return tr("home.game", game=found.name) if found is not None else tr("home.no_game_yet")


def project_line(settings) -> str:
    """What the page says about the open project: its name, or that none is open."""
    if not settings.project:  # the workspace is the project: none was chosen
        return tr("home.no_project")
    try:
        found = project.current(settings)
    except (OSError, ValueError):
        return tr("home.no_project")
    label = found.name or found.mod_id
    return tr("home.project", project=label) if label else tr("home.no_project")


def is_first_run(settings) -> bool:
    """Whether no game is set up yet (a folder that is that game's install): Home then leads with the games."""
    return not any(folderrow.is_found(key, getattr(settings, key, "")) for key in installs.GAMES)


def recent_projects(settings, limit: int = RECENT_SHOWN) -> list[Path]:
    """The project folders opened or saved last that are still there, newest first."""
    out = []
    for folder in reversed(settings.known_projects):
        path = Path(folder)
        if (path / project.FILE).is_file():
            out.append(path)
        if len(out) == limit:
            break
    return out


def grouped(apps: list[SAppSpec]) -> list[tuple[str, list[SAppSpec]]]:
    """The apps under their task headings, each in the order ``GROUPS`` names; the rest under "More apps"."""
    by_key = {app.key: app for app in apps}
    out = [(title, [by_key[key] for key in keys if key in by_key]) for title, keys in GROUPS]
    named = {key for _title, keys in GROUPS for key in keys}
    out.append((MORE, [app for app in apps if app.key not in named]))
    return [(title, found) for title, found in out if found]


class _CCard(QFrame):
    """One app: its icon and title as a button that opens it, its summary under it."""

    def __init__(self, app: SAppSpec, asked) -> None:
        super().__init__()
        self.m_button = QToolButton()
        self.m_button.setText(tr(app.title))
        self.m_button.setIcon(icons.icon(app.icon))
        self.m_button.setIconSize(QSize(CARD_ICON_PX, CARD_ICON_PX))
        self.m_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.m_button.setAutoRaise(True)
        self.m_button.setAccessibleName(tr(app.title))
        self.m_button.clicked.connect(lambda _checked=False: asked(app.key))
        font = self.m_button.font()
        font.setBold(True)
        self.m_button.setFont(font)
        summary = QLabel(tr(app.summary))
        summary.setWordWrap(True)
        column = QVBoxLayout(self)
        column.addWidget(self.m_button, 0, Qt.AlignmentFlag.AlignLeft)
        column.addWidget(summary)
        column.addStretch(1)


def _heading(text: str, scale: float = 1.2) -> QLabel:
    label = QLabel(text)
    font = QFont(label.font())
    font.setPointSizeF(font.pointSizeF() * scale)
    font.setBold(True)
    label.setFont(font)
    return label


class CHomePage(QWidget):
    app_asked = Signal(str)
    window_asked = Signal(str)
    project_asked = Signal()
    project_picked = Signal(str)
    settings_asked = Signal()
    settings_changed = Signal()

    def __init__(self, apps: list[SAppSpec], window_apps: dict[str, SAppSpec], settings) -> None:
        super().__init__()
        self.m_settings = settings
        self.setObjectName("homePage")
        self.setWindowTitle(tr("nav.home"))
        title = _heading(tr("home.title"), 1.6)
        self.m_game, self.m_project = QLabel(), QLabel()
        self.m_games_title = _heading("")
        self.m_folders = folderrow.CGameFolders(settings)
        self.m_folders.folder_changed.connect(self._folder_changed)
        self.m_recent_box = QVBoxLayout()
        self.m_open_project = QPushButton(tr("common.project"))
        self.m_open_project.clicked.connect(lambda _checked=False: self.project_asked.emit())
        self.m_open_settings = QPushButton(tr("nav.settings"))
        self.m_open_settings.clicked.connect(lambda _checked=False: self.settings_asked.emit())
        actions = QHBoxLayout()
        actions.addWidget(self.m_open_project)
        actions.addWidget(self.m_open_settings)
        actions.addStretch(1)
        self.m_keys_hint = folderrow.caption(tr("home.hint_keys"))
        body = QWidget()
        column = QVBoxLayout(body)
        for part in (title, self.m_game, self.m_project):
            column.addWidget(part)
        column.addLayout(actions)
        column.addWidget(self.m_keys_hint)
        column.addSpacing(8)
        column.addWidget(self.m_games_title)
        column.addWidget(folderrow.caption(tr("home.games_hint")))
        column.addWidget(self.m_folders)
        column.addSpacing(8)
        column.addWidget(_heading(tr("home.recent_title")))
        column.addLayout(self.m_recent_box)
        self.m_cards: dict[str, _CCard] = {}
        for heading, found in grouped([*apps, *window_apps.values()]):
            column.addSpacing(8)
            column.addWidget(_heading(tr(heading)))
            grid = QGridLayout()
            for number, app in enumerate(found):
                card = _CCard(app, self.window_asked.emit if app.key in window_apps else self.app_asked.emit)
                self.m_cards[app.key] = card
                grid.addWidget(card, number // COLUMNS, number % COLUMNS)
            column.addLayout(grid)
        column.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(body)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.refresh()

    def _folder_changed(self, key: str, text: str) -> None:
        self.m_settings.set_value(key, text)
        self.refresh_state()
        self.settings_changed.emit()

    def refresh_state(self) -> None:
        """Say which game and project the apps are on and whether the first start's games are still to choose."""
        self.m_game.setText(game_line(self.m_settings.game))
        self.m_project.setText(project_line(self.m_settings))
        self.m_games_title.setText(
            tr("home.games_first_run") if is_first_run(self.m_settings) else tr("home.games_title")
        )

    def refresh(self) -> None:
        """Read the games, the project and the recent projects again (they may have changed since the page was shown)."""
        self.m_folders.refresh()
        self.refresh_state()
        while (item := self.m_recent_box.takeAt(0)) is not None:
            if (old := item.widget()) is not None:
                old.deleteLater()
        recent = recent_projects(self.m_settings)
        if not recent:
            self.m_recent_box.addWidget(folderrow.caption(tr("home.recent_none")))
        for folder in recent:
            button = QPushButton(folder.name or str(folder))
            button.setFlat(True)
            button.setToolTip(str(folder))
            button.clicked.connect(lambda _checked=False, text=str(folder): self.project_picked.emit(text))
            self.m_recent_box.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
