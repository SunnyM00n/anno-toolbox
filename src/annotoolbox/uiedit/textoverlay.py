"""The editor a label's text is changed in, laid over its box in the preview (Qt), and the note shown instead where
the text is none a file holds.

``CTextEditor(parent, text, chip, is_wrapping)`` emits ``committed(text)`` once (Enter on a one-line label, Ctrl+Enter
on a wrapping one, a click outside) or ``cancelled`` (Esc) and then removes itself; ``CBoundNote`` offers the two ways
on from a text a binding writes. ``place`` puts either over a rectangle of the preview. docs/apps/ui-editor.md, "Editing
a text in place".
"""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from ..infra.i18n import tr
from ..suite.widgets.tokenbox import CTokenBox

MIN_WIDTH_PX, MIN_HEIGHT_PX = 160, 26  # [I] the least an editor needs to be typed in, whatever the label's box


class _CBox(CTokenBox):
    """The text field: it tells its editor of the keys that end the edit and of the focus leaving. A placeholder
    of the text is one token in it (``suite.widgets.tokenbox``)."""

    def __init__(self, owner: CTextEditor, text: str) -> None:
        super().__init__(text)
        self.m_owner = owner

    def keyPressEvent(self, event) -> None:
        is_enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        has_ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if event.key() == Qt.Key.Key_Escape:
            self.m_owner.cancel()
        elif is_enter and (has_ctrl or not self.m_owner.m_is_wrapping):
            self.m_owner.commit()
        else:
            super().keyPressEvent(event)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.m_owner.commit()  # a click outside keeps what was typed


class CTextEditor(QWidget):
    """A label's text being typed over its box; ``chip`` (may be empty) says what the edit writes."""

    committed = Signal(str)
    cancelled = Signal()

    def __init__(self, parent: QWidget, text: str, chip: str = "", is_wrapping: bool = False) -> None:
        super().__init__(parent)
        self.m_is_wrapping, self.m_is_done = is_wrapping, False
        self.m_box = _CBox(self, text)
        self.m_box.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if is_wrapping else QPlainTextEdit.LineWrapMode.NoWrap
        )
        self.m_box.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.m_box.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.m_chip = QLabel(chip)
        self.m_chip.setObjectName("hud")
        self.m_chip.setVisible(bool(chip))
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(1)
        column.addWidget(self.m_box, 1)
        column.addWidget(self.m_chip)

    def start(self) -> None:
        """Show it with the whole text selected and the keyboard in it."""
        self.show()
        self.m_box.setFocus()
        self.m_box.selectAll()

    def text(self) -> str:
        return self.m_box.toPlainText()

    def commit(self) -> None:
        if self._finish():
            self.committed.emit(self.text())

    def cancel(self) -> None:
        if self._finish():
            self.cancelled.emit()

    def _finish(self) -> bool:
        """End the edit once (the focus leaves as the widget goes): whether this call ended it."""
        if self.m_is_done:
            return False
        self.m_is_done = True
        self.hide()
        self.deleteLater()
        return True


class CBoundNote(QFrame):
    """What is said where a label's text is written by a binding: no file of a mod holds it; two ways on."""

    sample_asked = Signal()
    binding_asked = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("boundNote")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setAutoFillBackground(True)
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 4, 6, 4)
        column.addWidget(QLabel(tr("ui.text_from_game_data")))
        row = QHBoxLayout()
        for text, signal in ((tr("ui.change_sample_value"), self.sample_asked),
                             (tr("ui.show_binding"), self.binding_asked)):  # fmt: skip
            button = QPushButton(text)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # the note keeps the focus: losing it closes the note
            button.clicked.connect(lambda _checked=False, asked=signal: (asked.emit(), self.close_note()))
            row.addWidget(button)
        row.addStretch(1)
        column.addLayout(row)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def start(self) -> None:
        self.adjustSize()
        self.show()
        self.setFocus()

    def close_note(self) -> None:
        self.hide()
        self.deleteLater()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_note()
        else:
            super().keyPressEvent(event)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.close_note()  # a click outside


def place(widget: QWidget, box: QRect, room: QRect) -> None:
    """Put ``widget`` over ``box`` (a label's rectangle in its parent's pixels): at least large enough to type in,
    as large as it asks to be, and inside ``room``."""
    hint = widget.sizeHint()
    width = max(box.width(), MIN_WIDTH_PX, hint.width() if isinstance(widget, CBoundNote) else 0)
    extra = widget.m_chip.sizeHint().height() + 1 if isinstance(widget, CTextEditor) and widget.m_chip.text() else 0
    height = max(box.height(), MIN_HEIGHT_PX) + extra if isinstance(widget, CTextEditor) else hint.height()
    width, height = min(width, room.width()), min(height, room.height())
    x = max(room.left(), min(box.left(), room.right() - width + 1))
    y = max(room.top(), min(box.top(), room.bottom() - height + 1))
    widget.setGeometry(x, y, width, height)
