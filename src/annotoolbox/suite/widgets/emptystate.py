"""What an empty area of an app shows (Qt): a card that says what belongs there with the buttons that fill it, and a
panel that shows a line of text until it has something to show.

``CCard(title, text)`` is the card (``add_button``, ``add_part`` for a list or a grid under the buttons, ``clear``);
``CHinted(widget, text)`` wraps a panel (``set_empty``); ``CGated(card, content)`` shows the card until the app has a
document, and ``game_card`` builds the card of an app that opens a game. docs/tool-suite.md, "Empty states".
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget

from ...infra.i18n import tr

CARD_WIDTH_PX = 560  # the card's column of text and buttons [I]


class CCard(QWidget):
    """A centred column: a title, a text, then buttons and parts in the order they are added."""

    def __init__(self, title: str = "", text: str = "") -> None:
        super().__init__()
        self.m_title, self.m_text = QLabel(title), QLabel(text)
        self.m_title.setObjectName("cardTitle")
        font = self.m_title.font()
        font.setBold(True)
        font.setPointSizeF(font.pointSizeF() * 1.3)
        self.m_title.setFont(font)
        self.m_text.setWordWrap(True)
        self.m_buttons: list[QPushButton] = []
        self.m_column = QVBoxLayout()
        self.m_column.addWidget(self.m_title)
        self.m_column.addWidget(self.m_text)
        self.m_body = QWidget()
        self.m_body.setLayout(self.m_column)
        self.m_body.setMaximumWidth(CARD_WIDTH_PX)
        self.m_body.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )  # the full width up to the maximum
        self._m_added: list[QWidget] = []
        self.m_row = row = QHBoxLayout()  # not a centred alignment: that would give the column its unwrapped width
        row.addStretch(1)
        row.addWidget(self.m_body, 100)
        row.addStretch(1)
        self.m_outer = outer = QVBoxLayout(self)
        outer.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(2)

    def _column_width(self, available: int) -> int:
        margins = self.m_outer.contentsMargins()
        gaps = margins.left() + margins.right() + 2 * self.m_row.spacing()  # the stretches sit between
        return max(1, min(CARD_WIDTH_PX, available - gaps))

    def resizeEvent(self, event) -> None:
        """The column takes its width first and the height its wrapped text needs after it: a label that wraps in a
        centred column otherwise gets the height of a wider line and is cut off."""
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        width = self._column_width(self.width())
        self.m_body.setMinimumHeight(self.m_column.totalHeightForWidth(width))
        self.updateGeometry()

    def sizeHint(self) -> QSize:
        """The column at its full width with its text wrapped there, so a parent that sizes to the hint does not cut
        the text off."""
        margins = self.m_outer.contentsMargins()
        height = self.m_column.totalHeightForWidth(CARD_WIDTH_PX) + margins.top() + margins.bottom()
        return QSize(CARD_WIDTH_PX + margins.left() + margins.right() + 2 * self.m_row.spacing(), height)

    def set_text(self, title: str, text: str) -> None:
        self.m_title.setText(title)
        self.m_text.setText(text)
        self.m_text.setVisible(bool(text))
        self._fit()

    def add_button(self, text: str, clicked: Callable[[], object], tip: str = "") -> QPushButton:
        """A button under the text; the first one added is the one Enter presses."""
        button = QPushButton(text)
        button.setToolTip(tip)
        button.clicked.connect(lambda _checked=False: clicked())
        button.setDefault(not self.m_buttons)
        self.m_buttons.append(button)
        return self.add_part(button)

    def add_part(self, part):
        """Any widget under what is there (a heading, a list, a grid); it is returned."""
        self.m_column.addWidget(part)
        self._m_added.append(part)
        self._fit()
        return part

    def clear(self) -> None:
        """Take the buttons and parts away (the card is filled anew)."""
        for part in self._m_added:
            self.m_column.removeWidget(part)
            part.deleteLater()
        self._m_added, self.m_buttons = [], []
        self._fit()


def games_with_folder(settings, games: dict[str, str]) -> list[str]:
    """The games (keys of ``games``) whose install folder is set in the settings and is there."""
    return [key for key in games if getattr(settings, key, "") and Path(getattr(settings, key)).is_dir()]


def can_set_folders(widget: QWidget) -> bool:
    """The window of ``widget`` has the Toolbox's settings (an app run alone has none)."""
    return getattr(widget.window(), "edit_settings", None) is not None


def set_folders(widget: QWidget, then: Callable[[], object] | None = None) -> None:
    """Open the Toolbox's settings on their Games and folders page, then call ``then`` (the card fills itself anew)."""
    from ..shell import settingsdialog  # the page's key; the shell is not a dependency of the widgets otherwise

    edit = getattr(widget.window(), "edit_settings", None)
    if edit is None:
        return
    edit(settingsdialog.GAMES)
    if then is not None:
        then()


class CGameCard(CCard):
    """The card of an app that edits an installed game: ``title`` and ``text`` say what belongs here, one button per
    game of ``games`` (key to name) whose folder is set calls ``open_game(key)``. With no folder set it offers "Set the
    game folders..." (the settings' Games and folders page) instead; ``refresh`` fills it anew, and it does so when
    it is shown, so a folder set meanwhile is there. ``show_files`` takes the buttons away while a game is open and
    nothing of it is; an empty text brings them back."""

    def __init__(self, title: str, text: str, games: dict[str, str], settings, open_game: Callable[[str], object]):
        super().__init__(title, text)
        self.m_title_text, self.m_hint_text, self.m_files_text = title, text, ""
        self.m_games, self.m_settings, self.m_open_game = games, settings, open_game
        self.refresh()

    def show_files(self, text: str) -> None:
        """A game is open and nothing of it yet: ``text`` says what to select in the app's files (no buttons)."""
        self.m_files_text = text
        self.refresh()

    def refresh(self) -> None:
        self.clear()
        if self.m_files_text:
            self.set_text(self.m_title_text, self.m_files_text)
            return
        found = games_with_folder(self.m_settings, self.m_games)
        self.set_text(self.m_title_text, self.m_hint_text if found else tr("common.card_no_folder"))
        for key in found:
            self.add_button(self.m_games[key], lambda chosen=key: self.m_open_game(chosen))
        if not found and can_set_folders(self):
            self.add_button(tr("common.card_set_folders"), lambda: set_folders(self, self.refresh))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()


def game_card(title: str, text: str, games: dict[str, str], settings, open_game: Callable[[str], object]) -> CGameCard:
    """``CGameCard`` for the card of an app that opens one game of ``games``."""
    return CGameCard(title, text, games, settings, open_game)


class CGated(QStackedWidget):
    """``card`` until the app has something to show, then ``content`` (``show_content``, ``show_card``)."""

    def __init__(self, card: QWidget, content: QWidget) -> None:
        super().__init__()
        self.m_card, self.m_content = card, content
        self.addWidget(card)
        self.addWidget(content)

    def show_content(self) -> None:
        self.setCurrentWidget(self.m_content)

    def show_card(self) -> None:
        self.setCurrentWidget(self.m_card)

    def is_card_shown(self) -> bool:
        return self.currentWidget() is self.m_card


class CHinted(QStackedWidget):
    """``widget`` or, while it has nothing to show, a line that says what fills it."""

    def __init__(self, widget: QWidget, text: str) -> None:
        super().__init__()
        self.m_widget = widget
        self.m_hint = QLabel(text, alignment=Qt.AlignmentFlag.AlignCenter)
        self.m_hint.setWordWrap(True)
        self.m_hint.setMargin(12)
        self.m_hint.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.addWidget(widget)
        self.addWidget(self.m_hint)

    def set_empty(self, is_empty: bool) -> None:
        self.setCurrentWidget(self.m_hint if is_empty else self.m_widget)

    def is_empty(self) -> bool:
        return self.currentWidget() is self.m_hint
