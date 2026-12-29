"""Saved balancing views (assetedit/views.py) and the balancing panel's use of them, the game's own value of a changed
cell, and the printed report and word counts of an asset (assetedit/report.py)."""

from __future__ import annotations

import json

import pytest
from tests.sources.sourcesfakes import asset_game

from annotoolbox.assetedit import balancing
from annotoolbox.assetedit.views import CViewStore
from annotoolbox.gamedata.assets.assetgame import open_game


def test_a_view_is_saved_listed_replaced_and_removed(tmp_path):
    path = tmp_path / "asset-views" / "anno117.json"
    store = CViewStore.load(path)
    assert store.names == []
    store.put("Costs", ["Building/Upkeep", " Product/Price "], "House")
    store.put("alpha", ["Standard/Name"])
    store.put("Costs", ["Building/Upkeep"], "House")  # the same name: replaced
    store.save()
    again = CViewStore.load(path)
    assert again.names == ["alpha", "Costs"] and again.m_views["Costs"].columns == ["Building/Upkeep"]
    assert again.m_views["Costs"].label() == "Costs (House)" and again.m_views["alpha"].label() == "alpha"
    assert again.remove("alpha") and not again.remove("alpha")
    again.save()
    assert CViewStore.load(path).names == ["Costs"]
    assert not list(path.parent.glob("*.part"))


def test_a_view_needs_a_name_and_columns_and_a_damaged_file_is_an_empty_store(tmp_path):
    store = CViewStore(tmp_path / "v.json")
    for name, columns in (("", ["A/B"]), ("x", []), ("x", ["  "])):
        with pytest.raises(ValueError):
            store.put(name, columns)
    with pytest.raises(ValueError):
        CViewStore().save()
    (tmp_path / "v.json").write_text("{not json", encoding="utf-8")
    assert CViewStore.load(tmp_path / "v.json").names == []
    (tmp_path / "w.json").write_text(json.dumps({"views": [{"name": "ok", "columns": ["A/B"]}, {"name": "bad"}, 3]}))
    assert CViewStore.load(tmp_path / "w.json").names == ["ok"]
    assert CViewStore.load(tmp_path / "missing.json").names == []


def test_a_damaged_views_file_is_never_saved_over_and_an_older_one_is_kept_beside(tmp_path):
    damaged = tmp_path / "v.json"
    damaged.write_text("{not json", encoding="utf-8")
    store = CViewStore.load(damaged)
    store.put("x", ["A/B"])
    with pytest.raises(ValueError):
        store.save()
    assert damaged.read_text(encoding="utf-8") == "{not json"
    older = tmp_path / "w.json"
    older.write_text(json.dumps({"views": [{"name": "ok", "columns": ["A/B"]}]}), encoding="utf-8")
    again = CViewStore.load(older)
    again.put("more", ["C/D"])
    again.save()
    assert (tmp_path / "w.json.v0.bak").is_file() and CViewStore.load(older).names == ["more", "ok"]


def test_a_views_file_changed_since_it_was_loaded_is_read_again_and_the_views_merge_by_name(tmp_path):
    path = tmp_path / "v.json"
    store = CViewStore(path)
    store.put("mine", ["A/B"])
    store.put("gone", ["G/H"])
    store.save()
    loaded = CViewStore.load(path)  # a long-lived store: its read of the file is old by the next save
    other = [{"name": "other", "columns": ["C/D"]}, {"name": "gone", "columns": ["G/H"]}]
    path.write_text(json.dumps({"format": 1, "views": other}), encoding="utf-8")  # another program
    loaded.remove("gone")
    loaded.put("more", ["E/F"])
    loaded.save()  # the unsaved views are kept: no refusal, and the next save works again
    assert CViewStore.load(path).names == ["mine", "more", "other"]  # "gone" stays removed
    loaded.put("again", ["I/J"])
    loaded.save()
    assert CViewStore.load(path).names == ["again", "mine", "more", "other"]


def test_a_newer_views_file_is_shown_read_only_and_never_saved(tmp_path):
    path = tmp_path / "v.json"
    path.write_text(json.dumps({"format": 9, "views": [{"name": "future", "columns": ["A/B"]}]}), encoding="utf-8")
    store = CViewStore.load(path)
    assert store.names == ["future"] and store.is_read_only and "9" in store.note
    store.put("x", ["C/D"])
    with pytest.raises(ValueError):
        store.save()
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == 9


@pytest.fixture
def doc(tmp_path):
    return open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache").document()


def test_a_cell_the_change_set_changed_remembers_the_games_value(doc):
    doc.set_value(2002, "Building/Upkeep", "12")
    doc.set_value(2002, "Standard/Name", "Large Hut")
    cells = {g: c for g, _n, c in balancing.grid(doc, [2001, 2002], ["Building/Upkeep", "Standard/Name"])}
    assert [(c.text, c.was) for c in cells[2002]] == [("12", "9"), ("Large Hut", "Big Hut")]
    assert [c.was for c in cells[2001]] == [None, None]  # an asset the change set leaves alone
    doc.set_value(2002, "Building/Upkeep", "9")
    assert balancing.grid(doc, [2002], ["Building/Upkeep"])[0][2][0].was is None  # back to the game's value


def test_the_panel_offers_saves_and_forgets_views(qt, tmp_path, doc):

    from annotoolbox.assetedit.assettabs import CBalancingPanel

    panel = CBalancingPanel()
    assert not panel.m_save_button.isEnabled()  # no game open: nothing to save to
    panel.set_store(CViewStore.load(tmp_path / "views" / "anno117.json"))
    panel.present(doc, [2001, 2002])
    panel.m_columns.setText("Building/Upkeep, Standard/Name")
    assert panel.save_view("Costs") == "Costs"
    assert panel.m_saved.count() == 2 and panel.m_saved.currentText() == "Costs (House)"
    panel.m_columns.setText("")
    panel.m_saved.setCurrentIndex(0)
    panel.m_saved.setCurrentIndex(1)
    panel._pick(1)
    assert panel.paths() == ["Building/Upkeep", "Standard/Name"] and panel.m_table.rowCount() == 2
    assert CViewStore.load(tmp_path / "views" / "anno117.json").names == ["Costs"]
    panel.delete_view()
    assert panel.m_saved.count() == 1 and CViewStore.load(tmp_path / "views" / "anno117.json").names == []
    panel.m_columns.setText("")
    assert panel.save_view("nothing") is None  # no columns, no view


def test_an_assets_effective_values_carry_their_origin_and_the_games_value(doc):
    from annotoolbox.assetedit import report

    doc.set_value(2002, "Building/Upkeep", "12")
    rows = {r.path: r for r in report.effective_rows(doc, 2002, is_original=True)}
    assert (rows["Building/Upkeep"].value, rows["Building/Upkeep"].origin, rows["Building/Upkeep"].was) == (
        "12",
        "own",
        "9",
    )
    assert rows["Building/Level"].value == "Low" and rows["Building/Level"].origin == "template"
    assert rows["Building/Level"].was is None
    assert rows["Building/BuildCost/Item[1]/Product"].value == "1001"  # a list of the base asset
    assert rows["Building/BuildCost/Item[1]/Product"].origin == "base"
    assert rows["Standard/Name"].value == "Big Hut" and rows["Building/Kinds"].value == "GameObject"
    plain = {r.path: r for r in report.effective_rows(doc, 2002)}
    assert plain["Building/Upkeep"].was is None


def test_a_list_the_asset_sets_replaces_the_base_assets_list_in_the_report(doc):
    from annotoolbox.assetedit import report
    from annotoolbox.gamedata.assets.xmltree import parse

    doc.set_block(
        2002,
        "Building/BuildCost",
        parse("<BuildCost><Item><Product>1002</Product><Amount>2</Amount></Item></BuildCost>"),
    )
    rows = {r.path: r for r in report.effective_rows(doc, 2002, is_original=True)}
    assert (
        rows["Building/BuildCost/Item[1]/Product"].value == "1002"
        and rows["Building/BuildCost/Item[1]/Product"].was == "1001"
    )
    assert not [p for p in rows if "Item[2]" in p]


def test_the_words_of_an_assets_texts_and_of_a_group(doc):
    from annotoolbox.assetedit import report

    game = {"-1001": "A small hut", "-1002": "two more"}
    rows = report.asset_texts(doc, 2001, game, {})
    assert rows == [("Standard/InfoDescription", "-1001", "A small hut")] and report.words_of(rows) == 3
    edited = report.asset_texts(doc, 2001, game, {"-1001": "A very small old hut"})
    assert report.words_of(edited) == 5
    assert report.group_words(doc, [2001, 2002, 9999], game) == 3  # 2002 names no text of its own; 9999 does not exist
    assert report.words_of([]) == 0


def test_the_page_of_an_asset_and_of_a_table_are_html_with_the_values_and_texts(doc):
    from annotoolbox.assetedit import report

    doc.set_value(2001, "Building/Level", "High")
    page = report.asset_html(doc, 2001, {"-1001": "A <small> hut"}, "english")
    assert "<h1>Hut</h1>" in page and "GUID 2001" in page and "Building/Level" in page
    assert "Game&#x27;s" in page or "Game's" in page  # the changed value brings the game's column
    assert "A &lt;small&gt; hut" in page and "(3 words)" in page  # text is escaped, words counted
    plain = report.asset_html(doc, 1001)  # no game, no texts: still a page
    assert "Texts in" not in plain and "Game" not in plain
    table = report.table_html("Costs", ["Building/Upkeep"], balancing.grid(doc, [2001, 2002], ["Building/Upkeep"]))
    assert "Big Hut (2002)" in table and "2 assets" in table and "<th>Building/Upkeep</th>" in table


def test_no_printer_is_made_for_a_pdf_or_offscreen_so_no_system_printer_is_contacted(qt, tmp_path, monkeypatch):
    from annotoolbox.assetedit import printing

    class NoPrinter:
        PrinterMode = printing.QPrinter.PrinterMode

        def __init__(self, *_a):
            raise AssertionError("a QPrinter was made: Windows would contact the default printer")

    monkeypatch.setattr(printing, "QPrinter", NoPrinter)
    target = tmp_path / "page.pdf"
    assert printing.print_html(None, "<h1>Hut</h1><p>x</p>", target) is True
    assert target.read_bytes().startswith(b"%PDF") and target.stat().st_size > 500
    assert printing.print_html(None, "<p>x</p>") is False  # offscreen: nothing is asked and no printer is made


@pytest.mark.slow
def test_the_print_dialog_is_asked_through_one_seam_and_never_opened_offscreen(qt, tmp_path, monkeypatch):

    from annotoolbox.assetedit import printing

    class NoDialog:
        def __init__(self, *_a):
            raise AssertionError("the native print dialog was opened")

    monkeypatch.setattr(printing, "QPrintDialog", NoDialog)
    assert printing.print_html(None, "<p>x</p>") is False  # offscreen: nothing is asked
    monkeypatch.setattr(printing, "choose_printer", lambda _printer, _parent: False)
    assert printing.print_html(None, "<p>x</p>") is False


@pytest.mark.slow
def test_the_window_prints_an_asset_and_a_table_into_pdf_files(qt, tmp_path):

    from annotoolbox.assetedit.assetwindow import CAssetWindow
    from annotoolbox.suite.settings import CSettings

    settings = CSettings(anno117=str(asset_game(tmp_path / "117")), workspace=str(tmp_path / "ws"))
    window = CAssetWindow(settings, tmp_path / "settings.json")
    assert not window.print_asset(should_write_pdf=True, pdf=tmp_path / "none.pdf")  # no game open yet
    window.open("anno117", is_waiting=True)
    assert not window.print_asset(should_write_pdf=True, pdf=tmp_path / "none.pdf")  # no asset picked
    window.go_to(2001)
    assert window.print_asset(should_write_pdf=True, pdf=tmp_path / "hut.pdf")
    assert (tmp_path / "hut.pdf").read_bytes().startswith(b"%PDF")
    assert not window.print_table(should_write_pdf=True, pdf=tmp_path / "t.pdf")  # no columns chosen
    window.m_balancing.m_columns.setText("Building/Upkeep")
    window.m_tabs.setCurrentWidget(window.m_balancing)
    assert (
        window.print_table(should_write_pdf=True, pdf=tmp_path / "t.pdf") and (tmp_path / "t.pdf").stat().st_size > 500
    )
    assert window.m_balancing.m_store is not None and window.m_balancing.m_save_button.isEnabled()
    window.m_texts.set_languages(("english",))
    window.m_tabs.setCurrentWidget(window.m_texts)
    assert "words in this asset's texts" in window.m_texts.m_words.text()
    window.close()


def test_a_cell_edit_goes_to_the_column_shown_not_to_the_line_being_typed(qt, doc):

    from annotoolbox.assetedit.assettabs import CBalancingPanel

    panel = CBalancingPanel()
    panel.m_columns.setText("Building/Upkeep")
    panel.present(doc, [2001])
    panel.m_columns.setText("Standard/Name, Building/Level")  # typed, Enter not pressed: the table still shows Upkeep
    panel.m_table.item(0, 1).setText("9")
    assert doc.m_changes.m_assets[2001].set == {"Building/Upkeep": "9"}
