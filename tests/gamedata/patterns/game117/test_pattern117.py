import json

import pytest

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117 import pattern117

ASSETS = (
    "<AssetList>"
    "<Asset><Template>Thing</Template><Values><Standard><GUID>10</GUID><Name>Thing Roman A</Name></Standard>"
    "<Mesh /><Object><Variations><Item><Filename>data/a/a.cfg</Filename></Item></Variations></Object>"
    "<Cost><Costs><Item><Ingredient>20</Ingredient></Item></Costs></Cost><Text><OasisId>-6900000000000000001</OasisId></Text>"
    "</Values></Asset>"
    "<Asset><Template>Thing</Template><Values><Standard><GUID>11</GUID><Name>Thing Roman B</Name></Standard>"
    "<Mesh /><Object><Variations><Item><Filename>data/b/b.cfg</Filename></Item></Variations></Object>"
    "<Cost><Costs><Item><Ingredient>20</Ingredient></Item></Costs></Cost><Quest /></Values></Asset>"
    "<Asset><Template>Good</Template><Values><Standard><GUID>20</GUID><Name>Good X</Name></Standard>"
    "<Nested><Asset><Template>Inner</Template><Values><Standard><GUID>99</GUID></Standard></Values></Asset></Nested>"
    "</Values></Asset>"
    "</AssetList>"
)


def test_blocks_are_the_top_level_assets_and_a_nested_asset_stays_inside_its_parent():
    found = [(template, block.count("<Asset>")) for template, block in pattern117.blocks(ASSETS)]
    assert found == [("Thing", 1), ("Thing", 1), ("Good", 2)]


def test_the_index_maps_each_guid_to_its_template():
    assert pattern117.build_index(ASSETS) == {10: "Thing", 11: "Thing", 20: "Good"}


def test_a_record_holds_the_blocks_and_the_links_of_its_asset():
    index = pattern117.build_index(ASSETS)
    record = pattern117.scan(ASSETS, ["Thing"], index)["Thing"][0]
    assert (record.guid, record.name) == (10, "Thing Roman A")
    assert record.components == ("Standard", "Mesh", "Object", "Cost", "Text")
    assert ("Object/Variations/*/Filename", "file:.cfg") in record.links
    assert ("Cost/Costs/*/Ingredient", "asset:Good") in record.links
    assert ("Text/OasisId", "text") in record.links


def test_a_field_holding_the_assets_own_guid_is_a_text_line_keyed_by_it():
    text = "<Asset><Template>T</Template><Values><Standard><GUID>7</GUID></Standard><Text><OasisId>7</OasisId></Text></Values></Asset>"
    record = pattern117.scan(text, ["T"], {7: "T"})["T"][0]
    assert ("Text/OasisId", "text") in record.links


def test_a_number_is_a_text_line_or_a_guid_by_the_field_and_what_exists_not_by_its_length():
    index = {520002001: "Item", 8: "Good"}
    texts = frozenset({520002001, 520002002})  # one text line is keyed by an asset's GUID, as ours are
    kind = pattern117.link_kind
    assert kind("520002002", index, texts, "QuestName") == "text"  # nine digits, a text field, a mod line
    assert kind("520002001", index, texts, "QuestName") == "text"  # both: the field says text
    assert kind("520002001", index, texts, "Building") == "asset:Item"  # both: the field says asset
    assert kind("520002002", index, texts, "NeededFertility") == "asset:?"  # a line keyed by a GUID not scanned
    assert kind("8", index, texts, "SummaryText") == "asset:Good"  # in the index, not a line: an asset
    assert kind("-6900000000000000001", index, texts, "Anything") == "text"  # 117's own ids: by their length
    assert kind("520110005", index, texts, "Anything") is None  # an unknown short number is no link
    assert kind("data/a/b.cfg", index, texts, "Filename") == "file:.cfg"


def test_a_pattern_counts_blocks_and_links_with_examples():
    index = pattern117.build_index(ASSETS)
    records = pattern117.scan(ASSETS, ["Thing"], index)["Thing"]
    pattern = pattern117.build_pattern(
        "thing", [{"template": "Thing", "names": ""}], records, {"Thing": ["Mesh"]}, "b1"
    )
    blocks = {row["name"]: row for row in pattern["components"]}
    assert pattern["assets"] == 2 and pattern["templates"] == {"Thing": 2} and pattern["game_build"] == "b1"
    assert blocks["Mesh"]["count"] == 2 and blocks["Quest"]["count"] == 1 and blocks["Quest"]["examples"] == [11]
    links = {row["path"]: row for row in pattern["links"]}
    assert links["Object/Variations/*/Filename"]["ref"] == "path" and links["Cost/Costs/*/Ingredient"]["ref"] == "guid"
    assert links["Cost/Costs/*/Ingredient"]["targets"] == {"asset:Good": 2}
    assert links["Text/OasisId"]["ref"] == "text line"


def test_a_pattern_file_reads_back(tmp_path):
    index = pattern117.build_index(ASSETS)
    records = pattern117.scan(ASSETS, ["Thing"], index)["Thing"]
    pattern = pattern117.build_pattern("thing", [], records, {}, "b1")
    pattern117.pattern_path("thing", tmp_path).write_text(
        pattern117.render_pattern(pattern), encoding="utf-8", newline="\n"
    )
    assert pattern117.read_pattern("thing", tmp_path) == json.loads(pattern117.render_pattern(pattern))
    assert pattern117.read_pattern("other", tmp_path) is None


@pytest.mark.parametrize("text", ["{not json", "[1]", '{"components": 1, "links": []}'])
def test_an_unreadable_pattern_file_raises_the_contract_error(tmp_path, text):
    pattern117.pattern_path("bad", tmp_path).write_text(text, encoding="utf-8", newline="\n")
    with pytest.raises(patterndata.CPatternError):
        pattern117.read_pattern("bad", tmp_path)


def test_a_block_that_is_not_well_formed_is_left_out():
    broken = "<Asset><Template>T</Template><Values><Standard><GUID>1</GUID></Standard></Asset>"
    assert pattern117.scan(broken, ["T"], {})["T"] == []
