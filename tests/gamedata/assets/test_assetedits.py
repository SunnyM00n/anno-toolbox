"""What an asset's form and tables decide (gamedata/assets/assetedits.py), without a window: switches and flag sets,
the values a form leaves out, a table's cells written back as a block, an item added or taken out."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest
from tests.sources.sourcesfakes import asset_game

from annotoolbox.gamedata.assets import assetedits
from annotoolbox.gamedata.assets.assetedits import PLAIN, SCell
from annotoolbox.gamedata.assets.assetgame import open_game
from annotoolbox.gamedata.assets.xmltree import to_text


@pytest.fixture
def doc(tmp_path):
    return open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache").document()


class _Spec:
    def __init__(self, kind: str) -> None:
        self.kind = kind


def test_a_switch_reads_the_three_true_spellings_and_writes_one_or_zero():
    assert [assetedits.is_on(t) for t in ("1", "True", "true", "0", "", "yes")] == [True] * 3 + [False] * 3
    assert (assetedits.switch_text(True), assetedits.switch_text(False)) == ("1", "0")


def test_a_flag_set_drops_empty_names_and_writes_them_joined():
    assert assetedits.flag_names("a;;b;a") == {"a", "b"}
    assert assetedits.flag_names("") == set()
    assert assetedits.flags_text(["a", "b"]) == "a;b"


def test_a_list_table_has_one_row_per_item_and_an_array_one_per_name():
    element = ET.fromstring("<L><Item><A>1</A></Item><Item><A>2</A></Item></L>")
    rows, items = assetedits.table_layout(_Spec("list"), element, [])
    assert rows == ["1", "2"] and [i.findtext("A") for i in items] == ["1", "2"]
    assert assetedits.table_layout(_Spec("list"), None, []) == ([], [])
    array = ET.fromstring("<W><Low>3</Low></W>")
    rows, items = assetedits.table_layout(_Spec("array"), array, ["Low", "High"])
    assert rows == ["Low", "High"] and items[0].text == "3" and items[1] is None
    assert assetedits.table_layout(_Spec("array"), array, [])[0] == ["Low"]  # no data set: the tags it has


def test_a_nested_block_is_a_cell_that_cannot_be_edited():
    item = ET.fromstring("<Item><Product>5</Product><Deep><X>1</X></Deep></Item>")
    cells = assetedits.cells_of(["Product", "Deep", "Missing"], [item, None])
    assert cells[0][0] == SCell("5", True) and cells[0][1].is_editable is False and "<X>1</X>" in cells[0][1].text
    assert cells[0][2] == SCell("", True) and cells[1] == [SCell("")] * 3


def test_a_list_keeps_what_its_cells_do_not_show_and_drops_an_emptied_child():
    element = ET.fromstring("<L><Item><A>1</A><Deep><X>1</X></Deep></Item></L>")
    cells = [[SCell("9"), SCell("<Deep><X>1</X></Deep>", False), SCell("new")]]
    out = assetedits.rebuilt_block("list", ("Building", "L"), element, ["1"], ["A", "Deep", "B"], cells)
    assert to_text(out) == "<L><Item><A>9</A><Deep><X>1</X></Deep><B>new</B></Item></L>"
    emptied = assetedits.rebuilt_block(
        "list", ("Building", "L"), element, ["1"], ["A", "Deep"], [[SCell(""), SCell("x", False)]]
    )
    assert emptied.find("Item/A") is None and emptied.find("Item/Deep") is not None
    missing = assetedits.rebuilt_block("list", ("Building", "L"), element, ["1"], ["A", "Deep"], [[SCell("1"), None]])
    assert missing.find("Item/Deep") is None  # a cell that is not there reads as empty
    assert element.find("Item/A").text == "1"  # the original element is left as it was


def test_an_array_writes_its_row_by_name_and_a_plain_list_the_items_own_text():
    array = ET.fromstring("<W><Low>3</Low></W>")
    out = assetedits.rebuilt_block("array", ("B", "W"), array, ["Low", "High"], ["Count"], [[SCell("4")], [SCell("7")]])
    assert (out.findtext("Low/Count"), out.findtext("High/Count")) == ("4", "7")
    plain = assetedits.rebuilt_block("list", ("B", "L"), None, ["1"], [PLAIN], [[SCell("x")]])
    assert to_text(plain) == "<L><Item>x</Item></L>"


def test_an_added_item_takes_the_schemas_defaults_and_a_removed_one_only_its_own_row(doc):
    out = assetedits.with_item_added(doc.m_schema, ("Building", "BuildCost"), None)
    assert to_text(out) == "<BuildCost><Item><Amount>1</Amount></Item></BuildCost>"
    two = assetedits.with_item_added(doc.m_schema, ("Building", "BuildCost"), out)
    assert len(two.findall("Item")) == 2 and len(out.findall("Item")) == 1
    assert assetedits.with_item_removed(two, 5) is None and assetedits.with_item_removed(None, 0) is None
    assert len(assetedits.with_item_removed(two, 0).findall("Item")) == 1


def test_a_form_leaves_out_secondary_values_and_says_how_many(doc):
    layers = doc.layers(2001)
    path = ("Building", "Upkeep")
    assert assetedits.left_out_reason(path, {"Upkeep"}, doc.m_schema, layers, False, True) == "secondary"
    assert assetedits.left_out_reason(path, {"Upkeep"}, doc.m_schema, layers, True, True) == ""
    assert assetedits.left_out_reason(("Building",), {"Building"}, doc.m_schema, layers, False, True) == ""  # not top
    text = assetedits.left_out_text({"secondary": 2, "condition": 0})
    assert "2" in text and "0" not in text.replace("2", "")


def test_a_value_shows_what_the_game_had_only_where_it_differs(doc):
    path = ("Building", "Upkeep")
    before = doc.layers(2001, is_original=True)
    assert assetedits.was_text(before, doc.layers(2001), path, "number") is None
    doc.set_value(2001, "Building/Upkeep", "9")
    changed = assetedits.was_text(doc.layers(2001, is_original=True), doc.layers(2001), path, "number")
    assert changed is not None and "5" in changed
    block = assetedits.was_text(doc.layers(2001, is_original=True), doc.layers(2001), ("Building",), "nested")
    assert block is not None
