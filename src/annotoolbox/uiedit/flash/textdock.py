"""The Flash UI editor's game texts and game data in its window (Qt): read when a movie opens, shown on the stage,
listed in the *Game data* dock, edited as lines of the project's text edits.

``CGameTextTools(window, host)`` owns the language box, the *Show placeholders* switch, the dock and the properties'
section; the window tells it of a game, a movie and a selection. Reading runs off the window's thread
(``gametexts.CGameTexts``), a line is written through the core (``suite.textlines``) as one undo step.
docs/apps/flash-ui-editor.md, "Game texts and game data".
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import shiboken6
from PySide6.QtCore import QObject, QRect, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QComboBox, QDockWidget, QTabWidget, QTreeWidget, QTreeWidgetItem

from ...flashui import gametexts, textcheck
from ...flashui.gametexts import GAME
from ...flashui.textpick import SStageLines, STextArea
from ...gamedata.texts import texttable, texttokens
from ...infra.i18n import tr
from ...othergames import texts2205
from ...suite import textlines
from ...suite.background import CLatest, emit_named
from ...suite.document.undo import SCommand
from ...suite.link import links
from ...suite.project import project
from .. import textoverlay
from . import linepanel

LANGUAGE_KEY = "text_language"


@dataclass(frozen=True)
class SHost:
    """What the Toolbox's window gives the editor: the open project's folder, asked each time (its text edits are
    written there, and another project may be opened meanwhile), the place the editor's choices are kept
    (``kept``: ``apps["ui"]["flash"]`` of the settings, saved with ``save``) and the Toolbox's own ways to make or open a project. Alone, the editor has
    none of them."""

    project_folder: Callable[[], Path] | None = None
    kept: dict | None = None
    save: Callable[[], None] | None = None
    new_project: Callable[[str], None] | None = None  # (game): a new project for that game
    open_project: Callable[[], None] | None = None


class CGameTextTools(QObject):
    def __init__(self, window, host: SHost | None = None) -> None:
        super().__init__(window)
        self.m_window, self.m_host = window, host or SHost()
        self.m_store: gametexts.CGameTexts | None = None
        self.m_texts: gametexts.SMovieTexts | None = None  # the open movie's, None until they are read
        self.m_lines: dict[str, dict[str, str]] = {}  # the project's lines: language -> text id -> text
        self.m_picked = ""  # the text id picked in the dock, shown in the properties
        self.m_panel: linepanel.CLinePanel | None = None
        self._m_latest = CLatest(window.m_background)
        self._m_is_indexing = False
        self._build()
        textlines.listen(self._line_written)

    def _build(self) -> None:
        window = self.m_window
        self.m_language = QComboBox()
        self.m_language.setToolTip(tr("ui.game_text_language_tip"))
        self.m_language.currentIndexChanged.connect(lambda _index: self._language_chosen())
        window.statusBar().addPermanentWidget(self.m_language)
        self.m_raw_action = QAction(tr("ui.show_placeholders"), window, checkable=True)
        self.m_raw_action.setToolTip(tr("ui.show_placeholders_tip"))
        self.m_raw_action.toggled.connect(lambda _on: window._draw())
        window.menuBar().addMenu(tr("common.menu.view")).addAction(self.m_raw_action)
        self.m_line_list, self.m_field_list = QTreeWidget(), QTreeWidget()
        self.m_line_list.setHeaderLabels(
            [tr("ui.id"), tr("ui.game_text_used_for"), tr("ui.game_text_instance"), tr("ui.text")]
        )
        self.m_field_list.setHeaderLabels(
            [tr("ui.field"), tr("ui.field_kind"), tr("ui.type"), tr("ui.field_default"), tr("ui.field_read_by")]
        )
        for listing in (self.m_line_list, self.m_field_list):
            listing.setRootIsDecorated(False)
            listing.setUniformRowHeights(True)
        self.m_line_list.currentItemChanged.connect(self._row_picked)
        self.m_tabs = QTabWidget()
        self.m_tabs.addTab(self.m_line_list, tr("ui.texts"))
        self.m_tabs.addTab(self.m_field_list, tr("ui.data_fields"))
        self.m_dock = QDockWidget(tr("ui.game_data"))
        self.m_dock.setObjectName("gamedata")
        self.m_dock.setWidget(self.m_tabs)
        window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.m_dock)
        checks = window.findChild(QDockWidget, "checks")
        if checks is not None:
            window.tabifyDockWidget(checks, self.m_dock)
            checks.raise_()  # the checks stay in front, as before

    def close(self) -> None:
        """The window closes: it no longer hears of the lines."""
        textlines.unlisten(self._line_written)

    # the game, the language
    def game_opened(self, folder: Path) -> None:
        """A game folder was opened: its store (kept in the Toolbox's folder for the installed build) and its
        languages."""
        self.m_store = gametexts.store_for(self.m_window.m_ui, folder)
        self.m_texts = None
        wanted = self._kept_language()
        self.m_language.blockSignals(True)
        self.m_language.clear()
        for name in self.m_store.m_table.languages():
            self.m_language.addItem(texttable.language_title(name), name)  # i18n: ok (a language's name)
        self.m_language.setCurrentIndex(max(self.m_language.findData(wanted), 0))
        self.m_language.blockSignals(False)

    def _kept_language(self) -> str:
        return str(self.m_window.settings.value(LANGUAGE_KEY, "") or texts2205.SOURCE)

    def language(self) -> str:
        return str(self.m_language.currentData() or texts2205.SOURCE)

    def _language_chosen(self) -> None:
        self.m_window.remember(LANGUAGE_KEY, self.language())
        self.movie_opened()

    # reading
    def movie_closed(self) -> None:
        self._m_latest.cancel()
        self.m_texts, self.m_picked = None, ""
        self._fill_lists()

    def movie_opened(self) -> None:
        """Read what the open movie takes from the game, off the window's thread; the stage shows the fields' own
        texts until it is there."""
        window, store = self.m_window, self.m_store
        self.m_texts, self.m_picked = None, ""
        self._fill_lists()
        if window.doc is None or store is None:
            return
        path, language = window.doc.m_path, self.language()
        # a movie the edit file changed is read as the editor has it, and what it names is not kept
        movie = window.doc.m_movie if gametexts.is_changed(window.m_project, path) else None
        window.statusBar().showMessage(tr("ui.reading_game_texts", language=texttable.language_title(language)))
        self._m_latest.run(lambda: store.load(path, language, movie), self._loaded, window.is_synchronous)

    def _loaded(self, result) -> None:
        window = self.m_window
        if not shiboken6.isValid(window):
            return
        if isinstance(result, Exception):  # the movie shows as before: its fields' own texts
            window.statusBar().showMessage(tr("ui.game_texts_not_read", error=result))
            return
        self.m_texts = result
        self._read_lines()
        self._fill_lists()
        window._fill_props()
        window._draw()
        window.statusBar().showMessage(
            tr(
                "ui.game_texts_read",
                texts=len(result.needs.keys()),
                fields=len(result.fields),
                missing=len(result.missing),
                language=texttable.language_title(result.language),
            )
        )
        self._index_users()

    def _index_users(self) -> None:
        """Look through the other movies for the texts they name, once per installed build, in the background."""
        store, window = self.m_store, self.m_window
        if store is None or self._m_is_indexing or store.is_indexed():
            return
        self._m_is_indexing = True

        def say(done: int, count: int) -> None:
            emit_named(window, "progress_text", tr("ui.indexing_movie_texts", done=done, count=count))

        def finished(_result) -> None:
            self._m_is_indexing = False
            if shiboken6.isValid(window):
                window.statusBar().showMessage(tr("ui.movie_texts_indexed"), 5000)
                self._refresh_panel()

        window.m_background.run(lambda: store.index_users(say), finished, window.is_synchronous)

    # the project's lines
    def _project(self):
        """The open project, None where the editor runs alone or the project's file does not read."""
        if self.m_host.project_folder is None:
            return None
        try:
            return project.CProject.open(self.m_host.project_folder())
        except ValueError as error:
            self.m_window.statusBar().showMessage(str(error))
            return None

    def _read_lines(self) -> None:
        found = self._project()
        self.m_lines = {}
        if found is None or self.why_not(found):  # another game's project holds no line of this game's
            return
        try:
            self.m_lines = textlines.lines(found, GAME)
        except textlines.CTextLineError as error:
            self.m_window.statusBar().showMessage(str(error))

    def _line_written(self, game: str, _language: str, _key: str) -> None:
        """A line of the project was written (here or in the Texts app): the stage, the list and the section follow."""
        if game != GAME or self.m_texts is None or not shiboken6.isValid(self.m_window):
            return
        self._read_lines()
        self._fill_lists()
        self._refresh_panel()
        self.m_window._draw()

    def shown(self, key: str) -> str | None:
        """The text of an id as it is now: the project's line, else the game's; None where neither has one."""
        return textcheck.shown(self.m_texts, self.m_lines, key)

    def why_not(self, found=None) -> str:
        """Why a game text cannot be written here; empty where it can. A line of this game's texts is kept by a
        project for this game only: the build of another game's project would never write it. ``found``: the
        open project where the caller has read it."""
        has_host = self.m_host.project_folder is not None
        return textcheck.why_not(
            GAME, has_host, textlines.available(), found or (self._project() if has_host else None)
        )

    def can_offer_project(self) -> bool:
        """Whether the editor can offer to make or open a project (the Toolbox's window is there)."""
        return self.m_host.new_project is not None and self.m_host.open_project is not None

    def ask_project(self, is_new: bool) -> None:
        """The Toolbox's own *New* or *Open* of a project; what the editor shows follows the project after it."""
        host = self.m_host
        if is_new and host.new_project is not None:
            host.new_project(GAME)  # made for this game: nothing to change in the Project window
        elif not is_new and host.open_project is not None:
            host.open_project()
        else:
            return
        if self.m_texts is not None and shiboken6.isValid(self.m_window):
            self._read_lines()
            self._fill_lists()
            self.m_window._fill_props()
            self.m_window._draw()

    def write(self, key: str, text: str | None) -> bool:
        """Write ``text`` as the project's line of the id ``key`` in the shown language (None, or the game's own
        text: the project's line goes), as one undo step of the open movie; whether it was written."""
        window, found = self.m_window, self._project()
        reason = self.why_not(found)
        if self.m_texts is None or window.doc is None or found is None or reason:
            window.statusBar().showMessage(reason or tr("ui.game_text_needs_texts_app"))
            return False
        language = self.m_texts.language
        wanted = None if text is None or text == self.m_texts.texts.get(key) else text

        def put(value: str | None) -> str | None:
            try:
                return textlines.write(found, GAME, language, key, value)
            except textlines.CTextLineError as error:
                window.statusBar().showMessage(str(error))
                raise

        try:
            before = put(wanted)
        except textlines.CTextLineError:
            return False
        if before == wanted:
            return True

        def step(value: str | None) -> None:  # an undo that cannot write says so (``put``) and leaves the line
            try:
                put(value)
            except textlines.CTextLineError:
                pass

        label = tr("ui.undo_text_line", id=key)
        window.doc.m_history.push(SCommand(label, lambda: step(before), lambda: step(wanted), is_neutral=True))
        window._enable_history()
        notes = linepanel.issue_lines(linepanel.line_issues(self._view(key), wanted)) if wanted is not None else []
        said = tr("ui.text_line_written", id=key, language=texttable.language_title(language))
        window.statusBar().showMessage(f"{said}  {tr('common.warning')}: {'; '.join(notes)}" if notes else said)
        return True

    # the stage
    def _instance(self, node) -> tuple[int, str] | None:
        """(timeline, instance name) of a placement's tree row, None for another row."""
        return gametexts.instance_of(self.m_window.doc, node)

    def line_of(self, node) -> str:
        """The id of the game text the instance of a tree row shows, empty for a row without one."""
        place = self._instance(node)
        if self.m_texts is None or place is None:
            return ""
        return self.m_texts.needs.instances().get(place, "")

    def stage_lines(self, node) -> SStageLines | None:
        """What the stage draws in the text fields (None until the texts are read); ``node``: the selected row,
        whose instance is drawn alone and keeps its text."""
        if self.m_texts is None:
            return None
        built = gametexts.stage_lines(self.m_texts, self.shown, self.m_raw_action.isChecked())
        place = self._instance(node)
        return dataclasses.replace(built, first=built.by_instance.get(place) if place else None)

    def begin(self, area: STextArea) -> bool:
        """Open the editor over a text field that shows a game text; whether it did (False: say why)."""
        window, key = self.m_window, area.line
        current, reason = self.shown(key), self.why_not()
        if current is None or reason:
            window.statusBar().showMessage(reason or tr("ui.no_text_here"))
            if current is not None:  # the properties show the text read-only, with what can be done
                self.m_picked = key
                window._fill_props()
            return False
        view = window.m_preview
        left, top = view.picture_offset()
        chip = (
            tr("ui.text_line_chip", id=key, language=texttable.language_title(self.language()))
            + "  "
            + self.used_note(key)
        )
        editor = textoverlay.CTextEditor(view, current, chip, area.is_wrapping)
        box = QRect(round(left + area.left), round(top + area.top), round(area.width), round(area.height))
        textoverlay.place(editor, box, view.rect())
        editor.committed.connect(lambda text: text != current and self.write(key, text))
        editor.start()
        return True

    # the notes, the section
    def used_note(self, key: str) -> str:
        """Where else the text ``key`` is used, as far as the editor knows."""
        return textcheck.used_note(self.m_store, self.m_texts, key)

    def _view(self, key: str) -> linepanel.SLineView:
        """What the section shows of the text ``key`` (asked for while a movie's texts are read)."""
        texts, store, language = self.m_texts, self.m_store, self.language()
        if texts is None or store is None:
            return linepanel.SLineView()
        game_text = texts.texts.get(key)
        is_translation = language != texts2205.SOURCE and key in texts.source
        reference = texts.source[key] if is_translation else (game_text or "")
        offered = dict.fromkeys(texttokens.placeholders(game_text or "") + texttokens.placeholders(reference))
        note = f"{tr('ui.game_text_entry_note')} {self.used_note(key)} {tr('ui.game_text_places_unknown')}"
        return linepanel.SLineView(
            key,
            tr("ui.game_text_title", id=key, language=texttable.language_title(language)),
            self.shown(key) or "",
            reference,
            is_translation,
            note,
            store.m_table.tags(),
            tuple(offered),
            self.why_not(),
            key in self.m_lines.get(language, {}),
            links.available(links.SHOW_TEXT_LINE),
            bool(self.why_not()) and textlines.available() and self.can_offer_project(),
        )

    def add_props(self, form) -> None:
        """The section *Game text* in the properties, for the picked row of the dock or the selected instance."""
        self.m_panel = None
        key = self.m_picked or self.line_of(self.m_window.m_node)
        if not key or self.m_texts is None or self.shown(key) is None:
            return
        panel = self.m_panel = linepanel.CLinePanel()
        panel.applied.connect(lambda text: self.write(key, text))
        panel.reverted.connect(lambda: self.write(key, None))
        panel.open_asked.connect(lambda: links.show_text_line(GAME, key))
        panel.project_asked.connect(self.ask_project)
        panel.show_line(self._view(key))
        form.addRow(panel)

    def _refresh_panel(self) -> None:
        panel = self.m_panel
        if panel is not None and shiboken6.isValid(panel) and panel.m_view.key and self.m_texts is not None:
            panel.show_line(self._view(panel.m_view.key))

    # the dock
    def _row_picked(self, item: QTreeWidgetItem | None, _old=None) -> None:
        self.m_picked = str(item.data(0, Qt.ItemDataRole.UserRole) or "") if item is not None else ""
        if self.m_picked:
            self.m_window._fill_props()

    def selection_changed(self) -> None:
        """Another element was selected in the tree: the dock's pick no longer decides the properties."""
        self.m_picked = ""

    def _fill_lists(self) -> None:
        texts = self.m_texts
        for listing in (self.m_line_list, self.m_field_list):
            listing.blockSignals(True)
            listing.clear()
        for row, listing in ((textcheck.line_rows(texts, self.m_lines), self.m_line_list),
                             (textcheck.field_rows(texts), self.m_field_list)):  # fmt: skip
            for found in row:
                item = QTreeWidgetItem(list(found.cells))
                if listing is self.m_line_list:
                    item.setData(0, Qt.ItemDataRole.UserRole, found.picks)
                listing.addTopLevelItem(item)
        for listing in (self.m_line_list, self.m_field_list):
            listing.blockSignals(False)
        self.m_tabs.setTabText(0, f"{tr('ui.texts')} ({self.m_line_list.topLevelItemCount()})")
        self.m_tabs.setTabText(1, f"{tr('ui.data_fields')} ({self.m_field_list.topLevelItemCount()})")
