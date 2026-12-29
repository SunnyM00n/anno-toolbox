"""The translation window's cells: several languages side by side, edited in place, the states of a cell, the filters,
the next untranslated text, one undo history, Enter and Tab, the guard before a save and before leaving, and the
remembered choices. Offscreen; what the table looks like on a screen is not seen here."""

from __future__ import annotations

import pytest

from annotoolbox.infra import i18n
from annotoolbox.langedit import langcheck, langdoc

EN = {
    "meta": {"name": "English"},
    "a": {
        "a.open": "&Open",
        "a.saved": "Saved {name}",
        "a.islands": ["{n} island", "{n} islands"],
        "a.short": "Go",
        "a.count": "%s files",
    },
}
DE = {
    "meta": {"name": "Deutsch"},
    "a": {"a.open": "&Öffnen", "a.saved": "{name} gespeichert", "a.short": "Go", "a.count": "%s Dateien"},
}
FR = {"meta": {"name": "Français"}, "a": {"a.open": "&Ouvrir", "a.short": "Aller à l'endroit prévu"}}


@pytest.fixture
def folders(tmp_path, monkeypatch):
    lang, over = tmp_path / "lang", tmp_path / "over"
    lang.mkdir()
    for code, sections in (("en", EN), ("de", DE), ("fr", FR)):
        (lang / f"{code}.json").write_text(i18n.dump_file(sections), encoding="utf-8")
    monkeypatch.setattr(i18n, "LANG_DIR", lang)
    monkeypatch.setenv(i18n.OVERRIDE_ENV, str(over))
    i18n.use("en")
    yield lang, over
    i18n.use("en")


def new_doc(folders):
    return langdoc.LangDoc(folders[0], folders[1], langdoc.INSTALLED, None)


def test_a_cell_has_its_states_against_the_source(folders):
    doc = new_doc(folders)
    assert doc.cell_states("de", "a.open") == []
    assert doc.cell_states("fr", "a.saved") == ["missing"]
    assert doc.cell_states("de", "a.short") == ["same"]
    assert doc.cell_states("fr", "a.short") == ["long"]
    doc.set_text("de", "a.saved", "gespeichert")
    assert doc.cell_states("de", "a.saved") == ["problem", "changed"]
    assert doc.cell_states("en", "a.open") == []  # the source has none


def test_printf_places_are_checked_like_braces():
    assert langcheck.check("%s files", "%s Dateien") == []
    kinds = {(p.severity, p.kind) for p in langcheck.check("%s files", "Dateien")}
    assert ("error", "place") in kinds
    assert ("error", "place") in {(p.severity, p.kind) for p in langcheck.check("files", "%d Dateien")}
    assert langcheck.check("100%% sure", "100%% sicher") == []


def test_rows_filter_by_what_is_shown(folders):
    doc = new_doc(folders)
    assert doc.rows(["en", "de", "fr"], flag=langdoc.MISSING) == ["a.count", "a.islands", "a.saved"]
    assert doc.rows(["en", "de"], flag=langdoc.MISSING) == ["a.islands"]
    assert doc.rows(["en", "de", "fr"], flag=langdoc.SAME) == ["a.short"]
    assert doc.rows(["en", "fr"], flag=langdoc.TOO_LONG) == ["a.short"]
    assert doc.rows(["en", "de"], query="gespeichert") == ["a.saved"]
    assert doc.rows(["en", "de"], query="ouvrir") == []  # French is not shown
    assert doc.rows(["en", "de", "fr"], query="ouvrir") == ["a.open"]


def test_a_line_means_an_entry_and_back(folders):
    doc = new_doc(folders)
    assert doc.entry_of_line("a.islands", "{n} Insel | {n} Inseln") == ["{n} Insel", "{n} Inseln"]
    assert doc.entry_of_line("a.islands", "{n} Insel") == ["{n} Insel", ""]
    doc.set_text("de", "a.open", "Eins\nZwei")
    assert doc.entry_of_line("a.open", doc.text_line("de", "a.open")) == "Eins\nZwei"


def test_next_cell_goes_in_reading_order_and_wraps(folders):
    doc = new_doc(folders)
    ids, codes = ["a.count", "a.islands", "a.saved"], ["en", "de", "fr"]
    assert doc.next_cell(ids, codes, "en", "missing", (-1, -1)) == (0, 2)  # a.count, French
    assert doc.next_cell(ids, codes, "en", "missing", (0, 2)) == (1, 1)  # a.islands, German
    assert doc.next_cell(ids, codes, "en", "missing", (2, 2)) == (0, 2)  # wrapped round
    assert doc.next_cell(["a.open"], codes, "en", "missing", (0, 0)) is None


pytest.importorskip("PySide6")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QLineEdit, QMessageBox  # noqa: E402

from annotoolbox.langedit.langwindow import LangWindow  # noqa: E402
from annotoolbox.suite.settings import CSettings  # noqa: E402


@pytest.fixture
def window(qt, folders):
    made = LangWindow(doc=new_doc(folders))
    made.show()
    made.shown = ["en", "de", "fr"]
    made._fill_controls()
    made._refilter()
    yield made
    made.doc.work = {code: dict(entries) for code, entries in made.doc.saved.items()}  # nothing left to ask about
    made.close()


def cell(window, ident, code):
    return window.model.index(window.model.row_of(ident), window.model.column_of(code))


def submit(window, editor, hint: str) -> None:
    """Commit an open editor and close it with the hint the delegate gives for Enter or Tab (a key sent to an editor
    does not reach the delegate's filter offscreen)."""
    window.table.commitData(editor)
    window.table.closeEditor(editor, getattr(window.table.itemDelegate().EndEditHint, hint))


def test_languages_stand_side_by_side_and_the_source_is_read_only(window):
    assert [window.model.code_at(c) for c in range(1, window.model.columnCount())] == ["en", "de", "fr"]
    flags = {
        code: bool(cell(window, "a.open", code).flags() & Qt.ItemFlag.ItemIsEditable) for code in ("en", "de", "fr")
    }
    assert flags == {"en": False, "de": True, "fr": True}
    window.edit_source_action.setChecked(True)  # by choice the source can be edited too
    assert cell(window, "a.open", "en").flags() & Qt.ItemFlag.ItemIsEditable
    assert window.model.headerData(1, Qt.Orientation.Horizontal) == "translate.col_source"
    assert window.model.headerData(2, Qt.Orientation.Horizontal) == "Deutsch (de)"
    assert window.model.headerData(0, Qt.Orientation.Horizontal) == "translate.col_id"


def test_every_cell_edit_is_one_undo_step_across_languages(window):
    window.model.setData(cell(window, "a.open", "de"), "&Aufmachen")
    window.model.setData(cell(window, "a.open", "fr"), "&Ouvrez")
    assert window.doc.text("de", "a.open") == "&Aufmachen" and window.isWindowModified()
    assert window.undo_action.text() == "common.undo_what" and window.undo_stack.count() == 2
    window.undo_stack.undo()
    assert window.doc.text("fr", "a.open") == "&Ouvrir"
    window.undo_stack.undo()
    assert window.doc.text("de", "a.open") == "&Öffnen"
    window.undo_stack.redo()
    assert window.doc.text("de", "a.open") == "&Aufmachen"
    window.model.setData(cell(window, "a.open", "de"), "&Aufmachen")  # the same text: no step
    assert window.undo_stack.count() == 2


def test_an_empty_cell_takes_the_text_out_and_undo_brings_it_back(window):
    window.model.setData(cell(window, "a.open", "de"), "")
    assert window.doc.text("de", "a.open") is None
    assert "missing" in window.doc.cell_states("de", "a.open")
    window.undo_stack.undo()
    assert window.doc.text("de", "a.open") == "&Öffnen"


def test_the_cell_shows_its_state_as_a_mark_and_a_tool_tip(window):
    window.model.setData(cell(window, "a.saved", "de"), "gespeichert")
    index = cell(window, "a.saved", "de")
    assert window.model.data(index, Qt.ItemDataRole.DecorationRole) is not None
    assert window.model.data(index, Qt.ItemDataRole.BackgroundRole) is not None
    tip = window.model.data(index, Qt.ItemDataRole.ToolTipRole)
    assert "translate.state_problem" in tip and "translate.missing_place" in tip
    assert window.model.data(cell(window, "a.open", "en"), Qt.ItemDataRole.DecorationRole) is None


def test_next_untranslated_selects_and_opens_the_cell(window):
    window.next_untranslated()
    index = window.table.currentIndex()
    assert (window.model.ident_at(index.row()), window.model.code_at(index.column())) == ("a.count", "fr")
    assert window.table.state() == window.table.State.EditingState
    editor = window.table.focusWidget()
    assert isinstance(editor, QLineEdit)
    window.table.closeEditor(editor, window.table.itemDelegate().EndEditHint.RevertModelCache)
    window.model.setData(index, "%s fichiers")
    assert window.doc.text("fr", "a.count") == "%s fichiers"
    window.next_untranslated()
    assert window.model.ident_at(window.table.currentIndex().row()) == "a.islands"


def test_enter_commits_and_goes_to_the_cell_below(window):
    window.table.setCurrentIndex(cell(window, "a.count", "de"))
    window.table.edit(window.table.currentIndex())
    editor = window.table.focusWidget()
    assert isinstance(editor, QLineEdit)
    editor.setText("%s Akten")
    submit(window, editor, "SubmitModelCache")  # what the delegate does for Enter
    assert window.doc.text("de", "a.count") == "%s Akten"
    assert window.model.ident_at(window.table.currentIndex().row()) == "a.islands"
    assert window.table.state() == window.table.State.EditingState
    window.table.closeEditor(window.table.focusWidget(), window.table.itemDelegate().EndEditHint.RevertModelCache)


def test_tab_moves_to_the_next_cell_and_passes_what_cannot_be_edited(window):
    window.table.setCurrentIndex(cell(window, "a.open", "fr"))
    window.table.edit(window.table.currentIndex())
    submit(window, window.table.focusWidget(), "EditNextItem")  # what the delegate does for Tab
    here = window.table.currentIndex()
    assert window.model.code_at(here.column()) == "de"  # past the id and the source cells of the next row
    assert window.model.row_of("a.open") < here.row()
    window.table.closeEditor(window.table.focusWidget(), window.table.itemDelegate().EndEditHint.RevertModelCache)


def test_an_import_is_one_undo_step(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    path = tmp_path / "fr.json"
    path.write_text(i18n.dump_file({"a": {"a.saved": "Enregistré {name}", "a.count": "%s fichiers"}}), encoding="utf-8")
    window.table.setCurrentIndex(cell(window, "a.open", "fr"))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    window.import_file()
    assert window.doc.text("fr", "a.saved") == "Enregistré {name}" and window.undo_stack.count() == 1
    window.undo_stack.undo()  # the two imported texts go together
    assert window.doc.text("fr", "a.saved") is None and window.doc.text("fr", "a.count") is None


def test_save_all_writes_every_changed_language_at_once(window, folders):
    window.model.setData(cell(window, "a.islands", "de"), "{n} Insel | {n} Inseln")
    window.model.setData(cell(window, "a.saved", "fr"), "Enregistré {name}")
    assert set(window.doc.dirty()) == {"de", "fr"}
    assert window.save()
    assert i18n.read_path(folders[1] / "de.json")["a"]["a.islands"] == ["{n} Insel", "{n} Inseln"]
    assert i18n.read_path(folders[1] / "fr.json")["a"]["a.saved"] == "Enregistré {name}"
    assert window.doc.dirty() == [] and not window.isWindowModified()


def test_a_save_asks_before_writing_a_text_with_other_places(window, folders, monkeypatch):
    from annotoolbox.suite.widgets import widgets

    window.model.setData(cell(window, "a.saved", "de"), "{wrong} gespeichert")
    asked = []
    monkeypatch.setattr(widgets, "ask_choice", lambda *a, **k: asked.append(a[2]) or "fix")
    assert not window.save() and len(asked) == 1 and not (folders[1] / "de.json").exists()
    assert window.current == "a.saved"  # it went to the cell
    monkeypatch.setattr(widgets, "ask_choice", lambda *a, **k: "save")
    assert window.save() and (folders[1] / "de.json").exists()


def test_leaving_with_unsaved_changes_asks_and_cancel_keeps_the_window(window, folders, monkeypatch):
    window.model.setData(cell(window, "a.open", "de"), "&Aufmachen")
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Cancel)
    assert not window.may_leave() and not window.close() and window.isVisible()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard)
    assert window.may_leave()


def test_the_languages_shown_are_remembered_in_the_settings(qt, folders):
    settings = CSettings()
    first = LangWindow(settings=settings, doc=new_doc(folders))
    first.shown = ["en", "fr"]
    first._remember()
    first.close()
    second = LangWindow(settings=settings, doc=new_doc(folders))
    assert second.shown == ["en", "fr"] and second.source == "en"
    second.close()


def test_the_filters_cover_the_new_states(window):
    for flag, expected in ((langdoc.SAME, ["a.short"]), (langdoc.TOO_LONG, ["a.short"])):
        window.filter_box.setCurrentIndex(window.filter_box.findData(flag))
        assert window.model.ids == expected
    window.filter_box.setCurrentIndex(0)
    window.search.setText("ouvrir")
    window._refilter()
    assert window.model.ids == ["a.open"]
