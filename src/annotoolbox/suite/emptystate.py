"""What an empty area of an app shows (Qt): a card that says what belongs there with the buttons that fill it, and a
panel that shows a line of text until it has something to show.

``CCard(title, text)`` is the card (``add_button``, ``add_part`` for a list or a grid under the buttons, ``clear``);
``CHinted(widget, text)`` wraps a panel (``set_empty``). docs/tool-suite.md, "Empty states".
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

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
        self._m_added: list[QWidget] = []
        outer = QVBoxLayout(self)
        outer.addStretch(1)
        outer.addWidget(self.m_body, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addStretch(2)

    def set_text(self, title: str, text: str) -> None:
        self.m_title.setText(title)
        self.m_text.setText(text)
        self.m_text.setVisible(bool(text))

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
        return part

    def clear(self) -> None:
        """Take the buttons and parts away (the card is filled anew)."""
        for part in self._m_added:
            self.m_column.removeWidget(part)
            part.deleteLater()
        self._m_added, self.m_buttons = [], []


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
