"""The folder row both Home and the Settings page use (Qt): a name, the folder, Browse and, for a game, whether the
folder is that game's installation (Found, Not set, Not found); and the group of game rows with "Find installed games".

``CFolderRow(key, label, text, is_game)`` says ``changed(key, text)`` when the person leaves the field or picks a folder;
it writes nothing itself. ``CGameFolders(settings, keys, labels, is_live)`` lists the games in the order of
``installs.GAMES``; ``find()`` looks for the installed games again and fills the ones not set.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...infra.i18n import tr
from ...othergames import installs
from ..settings import found_text
from . import setupchoices


def is_found(key: str, text: str) -> bool:
    """Whether ``text`` is the install folder of game ``key``."""
    return bool(text.strip()) and not setupchoices.folder_problem(key, text)


def state_of(key: str, text: str) -> tuple[str, str]:
    """The state of the game folder ``text`` as (words, why): Found, Not set or Not found, and the reason for the last."""
    if not text.strip():
        return tr("settings.folder_not_set"), ""
    if is_found(key, text):
        return tr("settings.folder_found"), ""
    return tr("settings.folder_not_found"), setupchoices.folder_problem(key, text)


def caption(text: str) -> QLabel:
    """A line of explanation under a control, in the quiet colour."""
    label = QLabel(text)
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)  # next to its control, not centred
    label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
    label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)  # as tall as its lines, no more
    return label


def align_names(rows) -> None:
    """Give the name column of ``rows`` the width of the longest name, so the fields start at one place."""
    rows = list(rows)
    width = max((row.m_name.sizeHint().width() for row in rows), default=0)
    for row in rows:
        row.m_name.setMinimumWidth(width)


class CFolderRow(QWidget):
    """One folder setting: ``key`` is the settings field. ``is_game``: also shows whether it is that game's install."""

    changed = Signal(str, str)

    def __init__(self, key: str, label: str, text: str = "", is_game: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.m_key, self.m_is_game = key, is_game
        self.m_name = QLabel(label)
        self.m_edit = QLineEdit(text)
        self.m_edit.setAccessibleName(label)
        self.m_pick = QPushButton(tr("islands.browse"))
        self.m_pick.setAccessibleName(tr("settings.browse_for", name=label))
        self.m_state = QLabel()
        self.m_state.setMinimumWidth(self.fontMetrics().averageCharWidth() * 12)
        self.m_state.setVisible(is_game)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        for part, stretch in ((self.m_name, 0), (self.m_edit, 1), (self.m_pick, 0), (self.m_state, 0)):
            row.addWidget(part, stretch)
        self.m_edit.editingFinished.connect(lambda: self.changed.emit(self.m_key, self.text()))
        self.m_edit.textChanged.connect(lambda _text: self._refresh())
        self.m_pick.clicked.connect(lambda _checked=False: self._pick())
        self._refresh()

    def text(self) -> str:
        return self.m_edit.text().strip()

    def set_text(self, text: str) -> None:
        """Show ``text`` without saying it changed (the caller knows)."""
        self.m_edit.setText(text)

    def _refresh(self) -> None:
        text = self.m_edit.text()
        origin = found_text(text.strip())  # off Windows: the launcher's library or prefix it came from
        self.m_edit.setToolTip(origin)
        if self.m_is_game:
            words, why = state_of(self.m_key, text)
            self.m_state.setText(words)
            self.m_state.setToolTip(why or origin)

    def _pick(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("islands.choose_folder"), self.m_edit.text())
        if folder:
            self.m_edit.setText(folder)
            self.changed.emit(self.m_key, self.text())


class CGameFolders(QWidget):
    """The game rows in the order of ``installs.GAMES`` and the button that looks for the installed games.

    ``keys``: the games to list (None: all); ``labels``: a row's name by key (else the game's name); ``is_live`` False
    hides the button (a window that applies nothing before the person saves looks for no games). ``folder_changed`` is
    said for a row the person edited and for a folder the search filled; the owner stores it."""

    folder_changed = Signal(str, str)

    def __init__(self, settings, keys=None, labels=None, is_live: bool = True, parent=None) -> None:
        super().__init__(parent)
        self.m_settings = settings
        wanted = installs.GAMES if keys is None else keys
        self.m_rows: dict[str, CFolderRow] = {}
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        for key in installs.GAMES:  # one order everywhere
            if key not in wanted:
                continue
            name = (labels or {}).get(key) or installs.GAMES[key].name
            row = CFolderRow(key, name, getattr(settings, key, ""), is_game=True)
            row.changed.connect(self.folder_changed)
            self.m_rows[key] = row
            column.addWidget(row)
        align_names(self.m_rows.values())
        self.m_find = QPushButton(tr("home.find_games"))
        self.m_find.clicked.connect(lambda _checked=False: self.find())
        self.m_find.setVisible(is_live)
        self.m_result = caption("")
        self.m_result.hide()
        bottom = QHBoxLayout()
        bottom.addWidget(self.m_find, 0, Qt.AlignmentFlag.AlignLeft)
        bottom.addWidget(self.m_result, 1)
        column.addLayout(bottom)

    def refresh(self) -> None:
        """Show the settings' folders again (they may have changed since)."""
        for key, row in self.m_rows.items():
            row.set_text(getattr(self.m_settings, key, ""))

    def states(self) -> dict[str, str]:
        """The state of each game's folder, by key: the words of ``state_of``."""
        return {key: state_of(key, row.text())[0] for key, row in self.m_rows.items()}

    def find(self) -> list[str]:
        """Look for the installed games and fill the folders not set; returns the keys it filled. It says what it
        found next to the button."""
        before = {key: getattr(self.m_settings, key, "") for key in self.m_rows}
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)  # the registry and the drives can take a moment
        try:
            self.m_settings.find_games()
        finally:
            QApplication.restoreOverrideCursor()
        found = [key for key, was in before.items() if not was and getattr(self.m_settings, key, "")]
        self.refresh()
        names = ", ".join(installs.GAMES[key].name for key in found)
        self.m_result.setText(tr("home.found_games", games=names) if found else tr("home.found_none"))
        self.m_result.show()
        for key in found:
            self.folder_changed.emit(key, getattr(self.m_settings, key))
        return found
