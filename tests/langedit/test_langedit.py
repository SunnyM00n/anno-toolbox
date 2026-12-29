"""The translation window's core and window, on synthetic language files: the checks, the filters, the save in a
checkout and in an installed program, the override read by ``i18n``, a new language, and the jump to a text on screen and
back."""

from __future__ import annotations

import pytest

from annotoolbox.infra import i18n
from annotoolbox.infra.i18n import trn
from annotoolbox.langedit import langcheck, langdoc
from annotoolbox.langedit.locate import Index

EN = {
    "meta": {"name": "English"},
    "a": {
        "a.open": "&Open",
        "a.saved": "Saved {name}",
        "a.islands": ["{n} island", "{n} islands"],
        "a.only_en": "Only English",
    },
}
DE = {
    "meta": {"name": "Deutsch"},
    "a": {"a.open": "&Öffnen", "a.saved": "{name} gespeichert", "a.islands": ["{n} Insel", "{n} Inseln"]},
}
SITES = {"a.open": ["m:1"], "a.saved": ["m:2"], "a.islands": ["m:3"]}  # a.only_en is unused


@pytest.fixture
def folders(tmp_path, monkeypatch):
    lang, over = tmp_path / "lang", tmp_path / "over"
    lang.mkdir()
    (lang / "en.json").write_text(i18n.dump_file(EN), encoding="utf-8")
    (lang / "de.json").write_text(i18n.dump_file(DE), encoding="utf-8")
    monkeypatch.setattr(i18n, "LANG_DIR", lang)
    monkeypatch.setenv(i18n.OVERRIDE_ENV, str(over))
    i18n.use("en")
    yield lang, over
    i18n.use("en")


def doc_of(folders, mode):
    lang, over = folders
    return langdoc.LangDoc(lang, over, mode, SITES)


def kinds(english, text):
    return {(p.severity, p.kind) for p in langcheck.check(english, text)}


def test_checks_places_access_keys_and_spaces():
    assert langcheck.check("Saved {name}", "{name} gespeichert") == []
    assert ("error", "place") in kinds("Saved {name}", "gespeichert")
    assert ("error", "place") in kinds("Saved {name}", "{name} {other}")
    assert ("error", "format") in kinds("Saved {name}", "{name gespeichert")
    assert ("warning", "access") in kinds("&Open", "Öffnen")
    assert ("warning", "access") in kinds("&Open", "&Ö&ffnen")
    assert langcheck.access_keys("A && B &C") == 1
    assert ("warning", "space") in kinds("Open", "Öffnen ")
    assert ("error", "shape") in kinds(["{n} a", "{n} b"], "{n} a")
    assert langcheck.check(["{n} a", "{n} b"], ["{n} x", "{n} y"]) == []
    assert langcheck.check("Open", None) == []


def test_preview_fills_places_and_underlines_the_access_key():
    assert langcheck.preview("&Save {name}") == "<u>S</u>ave <i>‹name›</i>"
    assert "&amp;" in langcheck.preview("A && B")


def test_filters_and_search(folders):
    doc = doc_of(folders, langdoc.CHECKOUT)
    assert doc.rows(["de"], flag=langdoc.MISSING) == ["a.only_en"]
    assert doc.rows(["de"], flag=langdoc.UNUSED) == ["a.only_en"]
    assert doc.rows(["de"], query="insel") == ["a.islands"]
    assert doc.rows(["de"], query="a.sav") == ["a.saved"]
    doc.set_text("de", "a.saved", "gespeichert")
    assert doc.rows(["de"], flag=langdoc.PROBLEMS) == ["a.saved"]
    assert doc.rows(["de"], flag=langdoc.CHANGED) == ["a.saved"]
    assert doc.used_at("a.open") == ["m:1"]
    doc.revert("de", "a.saved")
    assert doc.rows(["de"], flag=langdoc.CHANGED) == []


def test_checkout_save_rewrites_the_files_in_the_checks_layout(folders):
    lang, _ = folders
    doc = doc_of(folders, langdoc.CHECKOUT)
    doc.set_text("de", "a.only_en", "Nur Englisch")
    doc.set_text("de", "a.open", "")  # an empty text takes the entry out
    doc.save()
    written = i18n.read_file("de")
    assert written["a"]["a.only_en"] == "Nur Englisch" and "a.open" not in written["a"]
    assert (lang / "de.json").read_text(encoding="utf-8") == i18n.dump_file(written)
    assert doc.dirty() == []


def test_installed_save_writes_only_the_changes_and_i18n_reads_them(folders):
    lang, over = folders
    shipped = (lang / "de.json").read_text(encoding="utf-8")
    doc = doc_of(folders, langdoc.INSTALLED)
    doc.set_text("de", "a.open", "&Aufmachen")
    doc.save()
    assert (lang / "de.json").read_text(encoding="utf-8") == shipped
    assert i18n.read_path(over / "de.json")["a"] == {"a.open": "&Aufmachen"}
    i18n.use("de")
    assert i18n.tr("a.open") == "&Aufmachen" and i18n.tr("a.saved", name="x") == "x gespeichert"
    doc.set_text("de", "a.open", "&Öffnen")  # back to the shipped text: no override left
    doc.save()
    assert not (over / "de.json").exists()
    assert doc.export_json("de").count("a.open") == 0


def test_a_bad_override_falls_back_to_english_instead_of_failing(folders):
    _, over = folders
    over.mkdir()
    (over / "de.json").write_text(i18n.dump_file({"a": {"a.saved": "{wrong} gespeichert"}}), encoding="utf-8")
    i18n.use("de")
    assert i18n.tr("a.saved", name="x") == "Saved x"


def test_a_new_language_is_offered_once_it_has_entries(folders):
    doc = doc_of(folders, langdoc.INSTALLED)
    assert doc.add_language("Fr", "Français") == "" and doc.add_language("fr", "x") == "exists"
    assert doc.add_language("français", "x") == "code" and doc.add_language("it", " ") == "name"
    assert doc.rows(["fr"], flag=langdoc.MISSING) == doc.all_ids()
    doc.save()
    assert "fr" not in i18n.languages()  # a file with a name only
    doc.set_text("fr", "a.open", "&Ouvrir")
    doc.save()
    assert i18n.languages()["fr"] == "Français"
    i18n.use("fr")
    assert i18n.tr("a.open") == "&Ouvrir" and i18n.tr("a.only_en") == "Only English"
    assert "fr" not in i18n.shipped_languages()


def test_import_rows_apply_to_known_ids_only(folders):
    doc = doc_of(folders, langdoc.CHECKOUT)
    done = doc.apply_rows(
        "de", [("a.only_en", "Nur"), ("zz.none", "x"), ("a.open", ""), ("a.saved", "{name} gespeichert")]
    )
    assert (done.applied, done.unknown, done.empty, done.unchanged) == (1, 1, 1, 1)
    doc.apply_rows("de", [("a.islands", "{n} Eiland | {n} Eilande")])
    assert doc.text("de", "a.islands") == ["{n} Eiland", "{n} Eilande"]


def test_the_index_maps_shown_texts_to_ids_and_back(folders):
    index = Index()
    assert index.ids_for("Open") == ["a.open"]  # the access key is not shown
    assert index.ids_for("Saved Berlin") == ["a.saved"]
    assert index.ids_for("3 islands") == ["a.islands"]
    assert index.ids_for("nothing like it") == []
    assert index.shows("a.saved", "Saved Rome") and not index.shows("a.saved", "Open")


def test_mode_is_a_checkout_only_beside_a_project_file(tmp_path):
    lang = tmp_path / "src" / "pkg" / "infra" / "lang"
    lang.mkdir(parents=True)
    assert langdoc.mode_of(lang) == langdoc.INSTALLED
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    assert langdoc.mode_of(lang) == langdoc.CHECKOUT


# the window
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QPushButton, QTabWidget  # noqa: E402

from annotoolbox.langedit import showin  # noqa: E402
from annotoolbox.langedit.langwindow import LangWindow  # noqa: E402


def test_the_window_edits_checks_and_saves(qt, folders):
    window = LangWindow(doc=doc_of(folders, langdoc.INSTALLED))
    assert window.shown == ["en", "de"] and window.select_id("a.saved", "de")
    cell = window.model.index(window.model.row_of("a.saved"), window.model.column_of("de"))
    window.model.setData(cell, "{name} fertig")
    assert window.doc.text("de", "a.saved") == "{name} fertig" and not window.doc.problems("de", "a.saved")
    assert "fertig" in window.preview.text() and window.isWindowModified()
    assert window.save() and i18n.read_path(folders[1] / "de.json")["a"]["a.saved"] == "{name} fertig"
    assert window.may_leave() and not window.isWindowModified()
    window.close()


def test_importing_a_json_file_that_is_no_language_file_is_said_not_raised(qt, folders, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    window = LangWindow(doc=doc_of(folders, langdoc.INSTALLED))
    bad = tmp_path / "list.json"
    bad.write_text("[1, 2]", encoding="utf-8")
    said = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: said.append(a))
    window.import_file()
    assert len(said) == 1
    window.close()


def test_an_export_to_a_folder_that_takes_no_file_is_said_not_raised(qt, folders, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from annotoolbox.langedit import langfiles

    window = LangWindow(doc=doc_of(folders, langdoc.INSTALLED))
    said = []

    def refuse(path, data):
        raise PermissionError("read-only")

    monkeypatch.setattr(langfiles, "write_atomic", refuse)
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: said.append(a))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    for name, export in (
        ("a.json", window.export_changes),
        ("a.csv", window.export_table),
        ("b.json", window.export_repo),
    ):
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, _n=name, **k: (str(tmp_path / _n), ""))
        export()
    assert len(said) == 3 and not list(tmp_path.glob("*.*"))
    window.close()


def test_show_in_the_toolbox_finds_a_label_a_menu_entry_and_a_tab_and_pick_goes_back(qt, folders, monkeypatch):
    ours = []  # this test's windows: other tests' windows in this worker show "3 islands" too

    class OnlyThisTests:
        """QApplication for the finder, its widget list limited to this test's windows (and their menus)."""

        def __getattr__(self, name):
            return getattr(QApplication, name)

        @staticmethod
        def allWidgets():
            return [w for w in QApplication.allWidgets() if any(w.window() is o or o.isAncestorOf(w) for o in ours)]

    monkeypatch.setattr(showin, "QApplication", OnlyThisTests())
    shell = QMainWindow()
    ours.append(shell)
    holder = QTabWidget()
    label, button = QLabel("Saved Berlin"), QPushButton("Open")
    holder.addTab(label, "Only English")
    holder.addTab(button, "tab two")
    shell.setCentralWidget(holder)
    menu = shell.menuBar().addMenu("File")
    entry = menu.addAction("&Open")
    ours.append(menu)  # a menu is a window of its own
    shell.show()
    window = LangWindow(doc=doc_of(folders, langdoc.INSTALLED))
    finder = window.finder
    assert [t.widget for t in finder.find("a.saved")] == [label]
    assert any(t.action is entry for t in finder.find("a.open"))
    assert any(t.tab is not None for t in finder.find("a.only_en"))
    window.select_id("a.saved")
    window.show_in_toolbox()
    assert window.statusBar().currentMessage() == "translate.shown"  # the synthetic files hold no window texts
    window.select_id("a.open")
    window.show_in_toolbox()  # opens the menu and marks the entry
    menu.close()
    assert finder.ids_at(button) == ["a.open"]
    window.pick_ids(["a.islands", "a.open"])
    assert window.current == "a.islands"
    window.select_id("a.islands")  # nothing on screen shows it
    window.show_in_toolbox()
    assert window.statusBar().currentMessage() == "translate.not_on_screen"
    assert "&Open" in showin.widget_texts(entry)
    window.close()
    shell.close()


@pytest.fixture
def said(monkeypatch):
    """``tr`` as the key and its values, so a test sees which message the document chose."""
    monkeypatch.setattr(langdoc, "tr", lambda key, **values: key + "".join(f" {k}={v}" for k, v in values.items()))


def test_undo_and_redo_say_what_they_undo_only_when_there_is_something(said):
    assert langdoc.undo_label(False, "edit", "common.undo", "common.undo_what") == "common.undo"
    assert langdoc.undo_label(True, "", "common.undo", "common.undo_what") == "common.undo"
    assert langdoc.undo_label(True, "edit", "common.undo", "common.undo_what") == "common.undo_what what=edit"


def test_the_counts_line_lists_the_rows_shown_and_the_cells_of_one_language(folders, said):
    doc = doc_of(folders, langdoc.CHECKOUT)
    line = "translate.counts shown=3 missing=1 unused=1 changed=0 problems=0"
    assert doc.counts_line("de", 3) == line
    doc.set_text("de", "a.only_en", "Nur Englisch")
    assert doc.counts_line("de", 3) == "translate.counts shown=3 missing=0 unused=1 changed=1 problems=0"


def test_a_go_to_list_labels_each_id_with_the_start_of_its_source_text(folders):
    doc = doc_of(folders, langdoc.CHECKOUT)
    labels = doc.id_labels("en", ["a.open", "a.saved"])
    assert labels == [("a.open  &Open", "a.open"), ("a.saved  Saved {name}", "a.saved")]
    assert doc.id_labels("en", []) == []


def test_the_question_before_a_bad_save_names_the_count_and_the_first_six_ids(folders, said):
    doc = doc_of(folders, langdoc.CHECKOUT)
    wrong = [("de", f"a.id{k}") for k in range(8)]
    text = doc.places_prompt(wrong)
    assert text == trn("translate.save_bad_places", 8, ids=", ".join(f"a.id{k}" for k in range(6)))


def test_a_save_says_what_it_wrote_reloads_the_texts_and_reports_a_folder_it_cannot_write(folders, said, monkeypatch):
    doc = doc_of(folders, langdoc.CHECKOUT)
    doc.set_text("de", "a.only_en", "Nur Englisch")
    saved = doc.save_all()
    assert saved.is_saved and [p.name for p in saved.written] == ["de.json"]
    assert saved.message == "translate.saved files=de.json"
    assert doc.save_all().message == "translate.saved files=-"  # nothing left to write
    doc.set_text("de", "a.only_en", "Anders")

    def refuse(code):
        raise OSError("disk full")

    monkeypatch.setattr(doc, "target_path", refuse)
    failed = doc.save_all()
    assert failed.is_saved is False and failed.written == [] and "disk full" in failed.message
    assert doc.dirty() == ["de"]  # the edit is still there


def test_the_repository_file_is_the_merged_whole_file_in_the_checks_layout(folders):
    lang, over = folders
    doc = doc_of(folders, langdoc.INSTALLED)
    doc.set_text("de", "a.only_en", "Nur Englisch")
    doc.set_text("de", "a.saved", "{oops} gespeichert")
    doc.save()  # the override file holds the two changes
    doc = doc_of(folders, langdoc.INSTALLED)
    text, wrong, missing = doc.repo_file("de")
    assert wrong == ["a.saved"] and missing == []
    sections = i18n.read_file("de") | {}
    merged = i18n.dump_file(
        {**sections, "a": {**sections["a"], "a.only_en": "Nur Englisch", "a.saved": "{oops} gespeichert"}}
    )
    assert text == merged  # sorted, sections, meta: byte for byte what check_i18n compares with
    doc.set_text("de", "a.saved", "{name} gespeichert")
    doc.set_text("de", "a.islands", "")
    text, wrong, missing = doc.repo_file("de")
    assert wrong == [] and missing == ["a.islands"]
    (lang / "fr.json").write_text(text, encoding="utf-8")  # dropped into the folder as a new language
    assert text == i18n.dump_file(i18n.read_path(lang / "fr.json"))
