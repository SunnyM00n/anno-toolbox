"""The translation window (Qt): the Toolbox's interface strings, one row per text and a column for each language you
choose to show, all editable in place at the same time, with checks as you type, one undo history, and every changed
language file saved at once (the checkout's language files, or the user's override files).

``LangWindow(shell=None, settings=None)`` is the window; the suite opens it from the switcher ("Translate").
The cell table is ``langmodel`` and ``langtable``, the files are ``langfiles``, the jump into the running Toolbox is
``showin``. docs/apps/translate.md is the user's guide.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QUndoStack
from PySide6.QtWidgets import (
    QComboBox,
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..infra import i18n
from ..infra.i18n import N_, tr
from ..suite import widgets
from ..suite.background import CBackground
from ..textedit.checks import ERROR, HINT
from . import langcheck, langfiles, showin
from .langdoc import ALL, CHANGED, FILTERS, MISSING, PROBLEMS, SAME, TOO_LONG, UNUSED, LangDoc
from .langmodel import LangModel
from .langtable import CCellEdit, CLangTable
from .locate import Index

TITLE = langfiles.TITLE
FILTER_NAMES = {
    ALL: N_("translate.filter_all"),
    MISSING: N_("translate.filter_missing"),
    SAME: N_("translate.filter_same"),
    TOO_LONG: N_("translate.filter_long"),
    CHANGED: N_("translate.filter_changed"),
    PROBLEMS: N_("translate.filter_problems"),
    UNUSED: N_("translate.filter_unused"),
}
MARKS = {ERROR: "✗", "warning": "!", HINT: "·"}
STATE = "translate"  # the window's remembered choices, in the settings file under the apps' entries


def default_shown(doc: LangDoc) -> list[str]:
    """The languages to show first: English, then the interface's own when it is not English, else the first other."""
    others = [code for code in doc.codes() if code != i18n.DEFAULT]
    return [i18n.DEFAULT, *([i18n.current()] if i18n.current() in others else others[:1])]


class LangWindow(QMainWindow):
    def __init__(self, shell=None, settings=None, doc: LangDoc | None = None) -> None:
        super().__init__(shell)
        self.shell, self.settings = shell, settings
        self.setWindowFlag(Qt.WindowType.Window)
        self.background = CBackground(self)
        self.doc = doc or LangDoc.open()
        self.index = Index()
        self.finder = showin.Finder(self.index, self)
        self.picker = showin.Picker(self.finder, self.pick_ids, self)
        self.undo_stack = QUndoStack(self)
        self.model = LangModel(self.doc)
        self.table = CLangTable()
        self.table.setModel(self.model)
        self.source: str = i18n.DEFAULT
        self.shown: list[str] = [i18n.DEFAULT]
        self.filter_box, self.section_box, self.source_box = QComboBox(), QComboBox(), QComboBox()
        self.search = QLineEdit(placeholderText=tr("translate.search"), clearButtonEnabled=True)
        self.timer = QTimer(self, singleShot=True, interval=250)
        self.current = ""  # the id of the current row
        self._is_filling = False
        self._restore_choices()
        self._build()
        self.setWindowTitle(f"{tr(TITLE)}[*]")
        self.resize(1400, 820)
        self._fill_controls()
        self._refilter()
        self.statusBar().showMessage(self._mode_line())
        if self.doc.sites is None and self.doc.mode == "checkout":
            self._scan_sources()

    # layout
    def _build(self) -> None:
        bar = QHBoxLayout()
        bar.addWidget(self.search, 1)
        for label, box in ((N_("translate.show"), self.filter_box), (N_("translate.section"), self.section_box),
                           (N_("translate.source"), self.source_box)):  # fmt: skip
            bar.addWidget(QLabel(tr(label)))
            bar.addWidget(box)
        centre = QWidget()
        layout = QVBoxLayout(centre)
        layout.addLayout(bar)
        layout.addWidget(self.table)
        self.setCentralWidget(centre)
        self.dock = QDockWidget(tr("translate.details"), self)
        self.dock.setObjectName("translateDetails")
        self.dock.setWidget(self._details())
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.dock)
        self._menus()
        widgets.find_key(self, self.search)
        self.search.textChanged.connect(lambda _t: self.timer.start())
        self.timer.timeout.connect(self._refilter)
        for box in (self.filter_box, self.section_box):
            box.currentIndexChanged.connect(lambda _i: self._refilter())
        self.source_box.currentIndexChanged.connect(lambda _i: self._source_picked())
        self.model.edited.connect(self._typed)
        self.table.selectionModel().currentChanged.connect(lambda current, _old: self._moved(current))
        self.undo_stack.cleanChanged.connect(self._marked)

    def _details(self) -> QWidget:
        panel = QWidget()
        self.title = QLabel()
        self.title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.used = QLabel(wordWrap=True)
        self.used.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.source_box_text = QPlainTextEdit(readOnly=True)
        self.source_box_text.setMaximumHeight(70)
        self.problems = QListWidget()
        self.problems.setMaximumHeight(70)
        self.preview = QLabel(wordWrap=True, textFormat=Qt.TextFormat.RichText)
        buttons = QHBoxLayout()
        for text, tip, run in (
            (N_("translate.copy_source"), "", self.copy_source),
            (N_("translate.revert_cell"), "", self.revert_cell),
            (N_("translate.show_in_toolbox"), "", self.show_in_toolbox),
            (N_("translate.pick"), N_("translate.pick_hint"), lambda: self.statusBar().showMessage(tr("translate.pick_hint"))),
        ):  # fmt: skip
            button = QPushButton(tr(text))
            button.setToolTip(tr(tip) if tip else "")
            button.clicked.connect(lambda _c=False, run=run: run())
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout = QVBoxLayout(panel)
        for widget in (self.title, self.used, self.source_box_text, self.preview):
            layout.addWidget(widget)
        layout.addWidget(self.problems)
        layout.addLayout(buttons)
        self.detail = panel
        return panel

    def _menus(self) -> None:
        file = self.menuBar().addMenu(tr("common.menu.file"))
        self.save_action = file.addAction(tr("translate.save_all"), self.save)
        self.save_action.setShortcuts([QKeySequence(QKeySequence.StandardKey.Save), QKeySequence("Ctrl+Shift+S")])
        file.addSeparator()
        file.addAction(tr("translate.new_language"), self.new_language)
        file.addAction(tr("translate.import_file"), self.import_file)
        file.addAction(tr("translate.export_file"), self.export_changes)
        file.addAction(tr("translate.export_table"), self.export_table)
        file.addAction(tr("translate.export_repo"), self.export_repo)
        edit, self.undo_action, self.redo_action = widgets.edit_menu(self, self.undo_stack.undo, self.undo_stack.redo)
        self.undo_stack.canUndoChanged.connect(self._labels)
        self.undo_stack.canRedoChanged.connect(self._labels)
        self.undo_stack.undoTextChanged.connect(self._labels)
        self.undo_stack.redoTextChanged.connect(self._labels)
        edit.addSeparator()
        copy = edit.addAction(tr("translate.copy_source"), self.copy_source, QKeySequence("Ctrl+Shift+C"))
        revert = edit.addAction(tr("translate.revert_cell"), self.revert_cell)
        following = edit.addAction(tr("translate.next_untranslated"), self.next_untranslated, QKeySequence("F3"))
        view = self.menuBar().addMenu(tr("common.menu.view"))
        self.languages_menu = view.addMenu(tr("translate.languages"))
        self.edit_source_action = view.addAction(tr("translate.edit_source"))
        self.edit_source_action.setCheckable(True)
        self.edit_source_action.setChecked(self.model.is_source_editable)
        self.edit_source_action.toggled.connect(self._source_editable)
        if (toggle := self.dock.toggleViewAction()) is not None:
            view.addAction(toggle)
        view.addAction(tr("translate.show_in_toolbox"), self.show_in_toolbox, QKeySequence("F5"))
        bar = widgets.fixed_tool_bar(tr("translate.toolbar"), self, "translateBar")  # each entry is in a menu too
        languages = QToolButton()
        languages.setText(tr("translate.languages"))
        languages.setToolTip(tr("translate.languages_tip"))
        languages.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        languages.setMenu(self.languages_menu)
        for action in (self.save_action, self.undo_action, self.redo_action, following, copy, revert):
            if action is not None:
                bar.addAction(action)
        bar.addWidget(languages)
        self.addToolBar(bar)
        self._labels()

    def _labels(self) -> None:
        """Undo and Redo say what they undo, and are grey when there is nothing."""
        for action, can, text, plain, named in (
            (
                self.undo_action,
                self.undo_stack.canUndo(),
                self.undo_stack.undoText(),
                "common.undo",
                "common.undo_what",
            ),
            (
                self.redo_action,
                self.undo_stack.canRedo(),
                self.undo_stack.redoText(),
                "common.redo",
                "common.redo_what",
            ),
        ):
            action.setEnabled(can)
            action.setText(tr(named, what=text) if can and text else tr(plain))

    # the controls
    def _fill_controls(self) -> None:
        self._is_filling = True
        keep = (self.section_box.currentData(), self.filter_box.currentData())
        for box in (self.filter_box, self.section_box, self.source_box):
            box.clear()
        for flag in FILTERS:
            self.filter_box.addItem(tr(FILTER_NAMES[flag]), flag)
        self.section_box.addItem(tr("translate.every_section"), "")
        for section in self.doc.sections_used():
            self.section_box.addItem(section, section)
        for code in self.doc.codes():
            self.source_box.addItem(self.doc.title(code), code)
        self.source_box.setCurrentIndex(max(0, self.source_box.findData(self.source)))
        self.section_box.setCurrentIndex(max(0, self.section_box.findData(keep[0] or "")))
        self.filter_box.setCurrentIndex(max(0, self.filter_box.findData(keep[1] or "")))
        self.languages_menu.clear()
        for code in self.doc.codes():
            action = self.languages_menu.addAction(self.doc.title(code))
            action.setCheckable(True)
            action.setChecked(code in self.shown)
            action.setData(code)
            action.toggled.connect(lambda _on, code=code: self._language_toggled(code))
        self._is_filling = False

    def _language_toggled(self, code: str) -> None:
        if self._is_filling:
            return
        wanted = {action.data() for action in self.languages_menu.actions() if action.isChecked()}
        self.shown = [c for c in self.doc.codes() if c in wanted or c == self.source]
        self._remember()
        self._refilter()

    def _source_picked(self) -> None:
        if self._is_filling:
            return
        self.source = str(self.source_box.currentData() or i18n.DEFAULT)
        if self.source not in self.shown:
            self.shown.append(self.source)
        self._fill_controls()
        self._language_toggled(self.source)

    def _source_editable(self, is_on: bool) -> None:
        self.model.is_source_editable = is_on
        self._remember()

    def _restore_choices(self) -> None:
        state = self.settings.apps.get(STATE, {}) if self.settings is not None else {}
        codes = self.doc.codes()
        self.source = str(state["source"]) if state.get("source") in codes else i18n.DEFAULT
        wanted = [code for code in state.get("shown", []) if code in codes] or default_shown(self.doc)
        self.shown = [self.source, *(code for code in codes if code in wanted and code != self.source)]
        self.model.is_source_editable = bool(state.get("edit_source"))

    def _remember(self) -> None:
        if self.settings is None:
            return
        self.settings.apps.setdefault(STATE, {}).update(
            shown=self.shown, source=self.source, edit_source=self.model.is_source_editable
        )
        path = getattr(self.shell, "m_settings_path", None)
        if path is not None:
            self.settings.save(path)

    def _mode_line(self) -> str:
        key = N_("translate.mode_checkout") if self.doc.mode == "checkout" else N_("translate.mode_installed")
        folder = self.doc.lang_dir if self.doc.mode == "checkout" else self.doc.override_dir
        return tr(key, folder=folder)

    # rows
    def code(self) -> str:
        """The language the commands of the window work on: the current cell's, else the first one other than the
        source that is shown."""
        index = self.table.currentIndex()
        code = self.model.code_at(index.column()) if index.isValid() else ""
        return code or next((c for c in self.shown if c != self.source), self.source)

    def _refilter(self) -> None:
        if self._is_filling:
            return
        ids = self.doc.rows(
            self.shown, self.source, self.search.text(), self.filter_box.currentData() or ALL,
            self.section_box.currentData() or "",
        )  # fmt: skip
        column = self.table.currentIndex().column()
        self.model.show(self.shown, self.source, ids)
        self._column_widths()
        row = self.model.row_of(self.current)
        if row >= 0:
            self.table.setCurrentIndex(self.model.index(row, max(column, 1)))
        else:
            self._show("")
        self._counts(len(ids))

    def _column_widths(self) -> None:
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        self.table.setColumnWidth(0, 230)
        for column in range(1, self.model.columnCount()):
            header.setSectionResizeMode(column, header.ResizeMode.Stretch)

    def _counts(self, shown: int) -> None:
        counts = self.doc.counts(self.code())
        self.statusBar().showMessage(
            tr("translate.counts", shown=shown, missing=counts[MISSING], unused=counts[UNUSED],
               changed=counts[CHANGED], problems=counts[PROBLEMS])
        )  # fmt: skip

    def select_id(self, ident: str, code: str = "") -> bool:
        """Select an id's cell (in ``code``'s column, else the first language that is not the source); the filters are
        cleared when they hide it."""
        if self.model.row_of(ident) < 0:
            self.search.clear()
            self.filter_box.setCurrentIndex(0)
            self.section_box.setCurrentIndex(0)
            self._refilter()
        row = self.model.row_of(ident)
        if row < 0:
            return False
        column = self.model.column_of(code or self.code())
        index = self.model.index(row, max(column, 1))
        self.table.setCurrentIndex(index)
        self.table.scrollTo(index)
        self._show(ident)
        return True

    def _moved(self, current) -> None:
        self._show(self.model.ident_at(current.row()))

    def _show(self, ident: str) -> None:
        self.current = ident
        source = self.doc.text_line(self.source, ident) if ident else ""
        self.title.setText(ident)
        self.source_box_text.setPlainText(source)
        self.used.setText(self._used_line(ident))
        self.detail.setEnabled(bool(ident))
        self._live()

    def _used_line(self, ident: str) -> str:
        if not ident:
            return ""
        if self.doc.sites is None:
            return tr("translate.no_sources")
        places = self.doc.used_at(ident)
        return (
            tr("translate.used_at", places=", ".join(places[:6]) + (" ..." if len(places) > 6 else ""))
            if places
            else tr("translate.used_none")
        )

    def _live(self) -> None:
        """The checks and the preview of the current cell, below the table."""
        self.problems.clear()
        ident, code = self.current, self.code()
        if not ident or code == self.source:
            self.preview.clear()
            return
        found = self.doc.problems(code, ident)
        self.problems.addItems([f"{MARKS[problem.severity]} {problem.message}" for problem in found])
        states = self.doc.cell_states(code, ident, self.source)
        self.problems.addItems([f"· {self.model.state_line(code, ident)}"] if states else [])
        text = self.doc.text(code, ident)
        self.preview.setText(
            "<br>".join(langcheck.preview(form) for form in langcheck.forms_of(text)) if text is not None else ""
        )

    # editing
    def _typed(self, code: str, ident: str, entry) -> None:
        """A cell was typed: one undo step."""
        self.undo_stack.push(CCellEdit(self.doc, code, ident, entry, tr("translate.undo_edit", id=ident), self._after))

    def _after(self, ident: str) -> None:
        self.model.refresh(ident)
        self.model.refresh_header()
        self._marked()
        if ident == self.current:
            self._live()

    def _marked(self, *_clean) -> None:
        self.setWindowModified(bool(self.doc.dirty()))

    def _set_cell(self, code: str, ident: str, entry, label: str) -> None:
        if entry != self.doc.text(code, ident):
            self.undo_stack.push(CCellEdit(self.doc, code, ident, entry, label, self._after))

    def copy_source(self) -> None:
        """The current cell takes the source's text (to start from it)."""
        ident, code = self.current, self.code()
        entry = self.doc.text(self.source, ident) if ident else None
        if entry is not None and code != self.source:
            self._set_cell(code, ident, entry, tr("translate.undo_copy", id=ident))

    def revert_cell(self) -> None:
        """The current cell goes back to the text on disk."""
        ident, code = self.current, self.code()
        if ident and code != self.source or (ident and self.model.is_source_editable):
            self._set_cell(code, ident, self.doc.saved[code].get(ident), tr("translate.undo_revert", id=ident))

    def apply_as_one_step(self, label: str, code: str, action):
        """Run ``action`` (an edit made straight on the doc, such as an import) and make what it changed one undo step;
        returns what ``action`` returned."""
        before = dict(self.doc.work[code])
        result = action()
        after, self.doc.work[code] = dict(self.doc.work[code]), before
        changed = [ident for ident in {*before, *after} if before.get(ident) != after.get(ident)]
        if not changed:
            return result
        self.undo_stack.beginMacro(label)
        for ident in sorted(changed):
            self.undo_stack.push(CCellEdit(self.doc, code, ident, after.get(ident), label, self._after))
        self.undo_stack.endMacro()
        self._refilter()
        return result

    def next_untranslated(self) -> None:
        """Select the next cell with no text (reading order, wrapping round) and start editing it."""
        index = self.table.currentIndex()
        start = (index.row(), index.column() - 1) if index.isValid() else (-1, -1)
        found = self.doc.next_cell(self.model.ids, self.model.codes, self.source, "missing", start)
        if found is None:
            self.statusBar().showMessage(tr("translate.no_untranslated"))
            return
        target = self.model.index(found[0], found[1] + 1)
        self.table.setCurrentIndex(target)
        self.table.scrollTo(target)
        self.table.setFocus()
        self.table.edit(target)

    # the running Toolbox
    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.picker.install()

    def hideEvent(self, event) -> None:
        self.picker.remove()
        super().hideEvent(event)

    def pick_ids(self, ids: list[str]) -> None:
        """A Ctrl+click on a text of the Toolbox: select its id here."""
        self.raise_()
        self.activateWindow()
        if self.select_id(ids[0]):
            others = ", ".join(ids[1:4])
            self.statusBar().showMessage(
                tr("translate.picked_many", id=ids[0], others=others) if others else tr("translate.picked", id=ids[0])
            )

    def show_in_toolbox(self) -> None:
        """Jump to where the picked string is on screen, or say where the sources use it."""
        ident = self.current
        if not ident:
            return
        self.index = Index()  # the texts the Toolbox shows now (a save may have changed them)
        self.finder.index = self.index
        targets = self.finder.find(ident)
        if targets and not showin.show(targets[0], self.shell):
            self.statusBar().showMessage(tr("translate.shown", id=ident))
            return
        if targets:
            self.statusBar().showMessage(tr("translate.hidden", id=ident))
            return
        places = self.doc.used_at(ident)
        where = tr("translate.where_used", places=", ".join(places[:3])) if places else ""
        self.statusBar().showMessage(tr("translate.not_on_screen", id=ident, where=where))

    def _scan_sources(self) -> None:
        from ..infra import i18nscan

        def done(result) -> None:
            if not isinstance(result, Exception):
                self.doc.sites = result.sites
                self.used.setText(self._used_line(self.current))
                self._refilter()

        self.background.run(lambda: i18nscan.scan_sources(), done)

    # files
    def _confirm_places(self) -> bool:
        """False when the person went to the first text whose places or shape differ from English's instead of saving
        it (the program shows English for such a text)."""
        wrong = self.doc.save_problems()
        if not wrong:
            return True
        first_code, first = wrong[0]
        text = tr("translate.save_bad_places", count=len(wrong), ids=", ".join(ident for _c, ident in wrong[:6]))
        choice = widgets.ask_choice(
            self, tr(TITLE), text,
            [("save", tr("translate.save_anyway"), QMessageBox.ButtonRole.AcceptRole),
             ("fix", tr("translate.go_to_first"), QMessageBox.ButtonRole.RejectRole)],
            "fix", "fix",
        )  # fmt: skip
        if choice == "fix":
            self.select_id(first, first_code)
        return choice == "save"

    def save(self) -> bool:
        """Every language with changes, at once; False when it did not."""
        if not self.doc.dirty():
            self.statusBar().showMessage(tr("translate.nothing_to_save"))
            return True
        if not self._confirm_places():
            return False
        try:
            written = self.doc.save()
        except OSError as error:
            self.statusBar().showMessage(tr("translate.save_failed", error=error))
            return False
        i18n.reload()
        self.index = Index()
        self.finder.index = self.index
        self.undo_stack.setClean()
        self._fill_controls()
        self._refilter()
        self._marked()
        self.statusBar().showMessage(
            tr("translate.saved", files=", ".join(written_file.name for written_file in written) or "-")
        )
        return True

    def may_leave(self) -> bool:
        return not self.doc.dirty() or widgets.ask_keep(self, tr(TITLE), tr("translate.keep_changes"), self.save)

    def can_close(self) -> bool:
        """The Toolbox's first step of closing: the question about unkept translation changes."""
        return self.may_leave()

    def closeEvent(self, event) -> None:
        if widgets.may_close(self):
            event.accept()
        else:
            event.ignore()

    def new_language(self) -> None:
        code = langfiles.new_language(self)
        if not code:
            return
        self.shown.append(code)
        self._fill_controls()
        self._language_toggled(code)
        self.statusBar().showMessage(tr("translate.language_added", name=self.doc.names[code]))

    def export_changes(self) -> None:
        langfiles.export_changes(self, self.code())

    def export_table(self) -> None:
        langfiles.export_table(self, self.code(), list(self.model.ids))

    def export_repo(self) -> None:
        langfiles.export_repo(self, self.code())

    def import_file(self) -> None:
        """A translation file applied to the current cell's language."""
        done = langfiles.import_file(self, self.code())
        if done is not None:
            self.statusBar().showMessage(
                tr("translate.import_done", applied=done.applied, unchanged=done.unchanged, unknown=done.unknown,
                   empty=done.empty)
            )  # fmt: skip
