import pytest
from tests.fakes import FakeTree
from tests.mod.sheet2070fakes import ASSETS, sheet_files, sheet_tree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game2070 import pattern2070


def record(sheet, guid):
    asset = next(a for a in sheet.assets if a.guid == guid)
    return pattern2070.record_of(asset, sheet)


def test_the_install_is_read_with_inheritance_resolved_and_no_template_defaults_laid_under():
    sheet = pattern2070.load(sheet_tree(), "patch9")
    assert sheet.game_build == "patch9" and sheet.problems == []
    assert sheet.index == {10: "Thing", 20: "Other", 11: "Thing"}  # the derived asset takes its base's template
    assert sheet.template_blocks == {"Thing": ["Cost", "Mesh", "Standard"], "Other": ["Standard"]}
    assert record(sheet, 20).components == ("Standard", "Cost")  # the template's other blocks are not the asset's
    derived = record(sheet, 11)
    assert derived.template == "Thing" and "Object" in derived.components  # the base's blocks come through


def test_links_follow_the_property_schema_not_the_size_of_a_number():
    links = dict(record(pattern2070.load(sheet_tree()), 10).links)
    assert links["Cost/NeedsGUID"] == "asset:Other"
    assert links["Object/Variations/*/Filename"] == "file:.cfg"
    assert links["Cost/ProductCost/*"] == "key:Product"  # an array over a dataset: its member names are the link
    assert links["Factory/RawMaterial1"] == "key:Product"  # a choice over a dataset
    assert links["Object/AssetCategory"] == "key:QuestGroup"
    assert links["Mesh/SoundLoop"] == "audio"  # a Text field named for sound holds an audio id
    assert links["Mesh/Caption"] == "asset:Other"  # a text field whose number is an asset: that asset
    assert "Mesh/Count" not in links and "Standard/GUID" not in links  # a plain integer, the asset's own GUID


def test_a_reference_to_nothing_is_marked_unknown_and_a_zero_is_no_link():
    sheet = pattern2070.load(sheet_tree())
    assert dict(record(sheet, 20).links)["Cost/NeedsGUID"] == "asset:?"
    assert "Cost/NeedsGUID" not in dict(record(sheet, 11).links)  # the derived asset overrides it with 0


def test_a_field_named_twice_in_the_schema_keeps_the_one_that_says_more():
    second = (
        "<Properties><Property><Name>Mesh</Name>"
        "<ValueDefinition><DataType>Integer</DataType><Name>SoundLoop</Name></ValueDefinition>"
        "</Property></Properties>"
    )
    sheet = pattern2070.load(sheet_tree(**{"data/config/features/properties.xml": second}))
    assert sheet.fields[("Mesh", "SoundLoop")].data_type == "Text"


def test_scan_gives_the_records_of_the_wanted_templates_only():
    sheet = pattern2070.load(sheet_tree())
    found = pattern2070.scan(sheet, {"Other", "Missing"})
    assert [r.guid for r in found["Other"]] == [20] and found["Missing"] == []


def test_a_later_file_redefines_an_asset_of_an_earlier_one():
    later = ASSETS.replace("Thing A", "Thing Redefined")
    sheet = pattern2070.load(sheet_tree(**{"data/config/dlc_01/assets.xml": later}))
    assert [a.name for a in sheet.assets if a.guid == 10] == ["Thing Redefined"]


def test_a_missing_inheritance_base_is_reported_not_raised():
    orphan = "<Group><Assets><Asset><BaseAssetGUID>7</BaseAssetGUID><Values><Standard><GUID>8</GUID></Standard></Values></Asset></Assets></Group>"
    sheet = pattern2070.load(sheet_tree(**{"data/config/dlc_01/assets.xml": orphan}))
    assert any("base 7 not found" in problem for problem in sheet.problems)


def test_the_schema_files_of_a_folder_are_not_read_as_asset_lists():
    sheet = pattern2070.load(sheet_tree(**{"data/config/ai/templates.xml": TEMPLATES_AS_ASSETS}))
    assert {a.guid for a in sheet.assets} == {10, 20, 11}


TEMPLATES_AS_ASSETS = "<Group><Assets><Asset><Template>X</Template><Values><Standard><GUID>1</GUID></Standard></Values></Asset></Assets></Group>"


def test_an_install_with_no_files_gives_an_empty_sheet():
    sheet = pattern2070.load(FakeTree({}))
    assert sheet.assets == [] and sheet.index == {} and sheet.fields == {} and sheet.template_blocks == {}


@pytest.mark.parametrize("text", ["", "<Group><Assets><Asset>", "not xml at all"])
def test_a_damaged_asset_file_raises_the_contract_error_naming_the_file(text):
    with pytest.raises(patterndata.CPatternError, match="assets.xml"):
        pattern2070.load(FakeTree(sheet_files(**{"data/config/game/assets.xml": text})))


def test_a_damaged_schema_file_raises_the_contract_error():
    with pytest.raises(patterndata.CPatternError, match="properties.xml"):
        pattern2070.load(FakeTree(sheet_files(**{"data/config/game/properties.xml": "<Properties>"})))


def test_an_unreadable_file_raises_the_contract_error():
    tree = FakeTree(sheet_files(), broken=["data/config/game/templates.xml"])
    with pytest.raises(patterndata.CPatternError, match="templates.xml"):
        pattern2070.load(tree)
