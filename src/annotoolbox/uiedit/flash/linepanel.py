"""The properties' section for a game text a movie names (Qt): the text as written with its placeholders as tokens,
where else the text is used, what is wrong with it, and the buttons that write it, take it back and show it in the
Texts app.

``CLinePanel``; ``show_line(SLineView)`` fills it, ``notes(text)`` is the live check (``gametexts.line_issues`` in
words). docs/apps/flash-ui-editor.md, "Editing a game text".
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ...gamedata.texts import texttokens
from ...gamedata.texttags import STextTags
from ...infra.i18n import N_, tr
from ...suite.look import theme
from ...suite.widgets.tokenbox import CTokenBox, CTokenPicker

BOX_HEIGHT_PX = 110  # [I] room for a few lines of a text in the properties' column
ISSUE_TEXTS = {
    texttokens.MISSING: N_("common.placeholder_gone"),
    texttokens.EXTRA: N_("ui.placeholder_not_in_english"),
    texttokens.UNKNOWN: N_("common.placeholder_unknown"),
    texttokens.MALFORMED: N_("common.placeholder_broken"),
}


@dataclass(frozen=True)
class SLineView:
    """What the section shows of one game text."""

    key: str = ""
    title: str = ""  # the id and the language
    text: str = ""  # as written now: the project's line, else the game's
    reference: str = ""  # what its placeholders are held against: the English text, else the game's own
    is_translation: bool = False  # ``reference`` is another language's text: the same set of placeholders
    note: str = ""  # that it is the game's entry, and where else it is used
    tags: STextTags = STextTags()
    offered: tuple[str, ...] = ()  # the placeholders of the text itself, offered first
    why_not: str = ""  # why the text cannot be written here (no app keeps the project's lines); empty: it can
    is_edited: bool = False  # the project holds a line for it
    can_open: bool = False  # an app shows the text
    has_project_offer: bool = False  # ``why_not`` is the project's: a project can be made or opened from here


def issue_lines(issues: list[texttokens.SIssue]) -> list[str]:
    """The issues of a text's placeholders as sentences."""
    return [tr(ISSUE_TEXTS[issue.kind], token=issue.token) for issue in issues]


def line_issues(view: SLineView, text: str) -> list[texttokens.SIssue]:
    """What is wrong with the placeholders of ``text`` as the text of ``view``'s id: the core's one check; a
    placeholder beyond the reference's counts only for a translation (the source language may gain one)."""
    found = texttokens.issues(view.reference, text, view.tags.known, view.tags.arguments)
    return [issue for issue in found if issue.kind != texttokens.EXTRA or view.is_translation]


class CLinePanel(QWidget):
    applied = Signal(str)  # the text to write for the shown id
    reverted = Signal()
    open_asked = Signal()
    project_asked = Signal(bool)  # make (True) or open (False) a project

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.m_view = SLineView()
        self.m_title, self.m_note, self.m_problems = QLabel(), QLabel(), QLabel()
        for label in (self.m_note, self.m_problems):
            label.setWordWrap(True)
        self.m_title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.m_problems.setStyleSheet(theme.text_style("warning"))
        self.m_box = CTokenBox()
        self.m_box.setTabChangesFocus(True)
        self.m_box.setFixedHeight(BOX_HEIGHT_PX)
        self.m_box.textChanged.connect(self._live)
        self.m_picker = CTokenPicker(tr("common.insert_placeholder"))
        self.m_picker.picked.connect(self.m_box.insert_token)
        self.m_apply = QPushButton(tr("common.apply"))
        self.m_revert = QPushButton(tr("ui.revert_to_game_text"))
        self.m_open = QPushButton(tr("ui.open_in_texts"))
        self.m_apply.clicked.connect(lambda _checked=False: self.applied.emit(self.m_box.toPlainText()))
        self.m_revert.clicked.connect(lambda _checked=False: self.reverted.emit())
        self.m_open.clicked.connect(lambda _checked=False: self.open_asked.emit())
        buttons = QHBoxLayout()
        for button in (self.m_apply, self.m_revert, self.m_open):
            buttons.addWidget(button)
        buttons.addStretch(1)
        self.m_new_project = QPushButton(tr("ui.new_project_dots"))
        self.m_open_project = QPushButton(tr("ui.open_project_dots"))
        self.m_new_project.clicked.connect(lambda _checked=False: self.project_asked.emit(True))
        self.m_open_project.clicked.connect(lambda _checked=False: self.project_asked.emit(False))
        offer = QHBoxLayout()  # beside the note that says why the text is read-only here
        for button in (self.m_new_project, self.m_open_project):
            offer.addWidget(button)
        offer.addStretch(1)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        for widget in (self.m_title, self.m_note):
            column.addWidget(widget)
        column.addLayout(offer)
        for widget in (self.m_box, self.m_picker, self.m_problems):
            column.addWidget(widget)
        column.addLayout(buttons)

    def show_line(self, view: SLineView) -> None:
        self.m_view = view
        self.m_title.setText(view.title)
        self.m_note.setText(view.note + (f"\n{view.why_not}" if view.why_not else ""))
        self.m_box.blockSignals(True)  # one check below, not one while the box is filled
        self.m_box.setPlainText(view.text)
        self.m_box.blockSignals(False)
        self.m_box.setReadOnly(bool(view.why_not))
        self.m_picker.set_tokens(list(view.offered), view.tags.names)
        self.m_picker.setEnabled(not view.why_not and self.m_picker.count() > 1)
        self.m_revert.setEnabled(view.is_edited and not view.why_not)
        self.m_open.setVisible(view.can_open)
        for button in (self.m_new_project, self.m_open_project):
            button.setVisible(view.has_project_offer)
        self._live()

    def notes(self, text: str) -> list[str]:
        """What is wrong with the placeholders of ``text``, as sentences (none: nothing)."""
        return issue_lines(line_issues(self.m_view, text))

    def _live(self) -> None:
        text = self.m_box.toPlainText()
        found = line_issues(self.m_view, text)
        self.m_box.set_flagged([issue.token for issue in found if issue.kind != texttokens.MISSING])
        self.m_problems.setText("\n".join(issue_lines(found)))
        self.m_problems.setVisible(bool(found))
        self.m_apply.setEnabled(not self.m_view.why_not and text != self.m_view.text)
