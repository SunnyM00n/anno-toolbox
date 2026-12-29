import pytest
from tests.fakes import FakeTree
from tests.mod.sheet1800fakes import EXPORT, SCENARIO, executable, sheet_files, sheet_tree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game1800 import pattern1800


def record(sheet, guid):
    asset = next(a for a in sheet.assets if a.guid == guid)
    return pattern1800.scan(sheet, {asset.template})[asset.template][
        [a.guid for a in sheet.assets if a.template == asset.template].index(guid)
    ]


def test_the_install_is_read_with_inheritance_resolved_and_the_scenario_overlay_left_out():
    sheet = pattern1800.load(sheet_tree(), "build 2024-11-11")
    assert sheet.game_build == "build 2024-11-11" and sheet.problems == []
    assert sheet.index == {100: "PowerplantBuilding", 200: "Product", 300: "Text", 101: "PowerplantBuilding"}
    assert not [a for a in sheet.assets if not a.template]  # the overlay (no GUID, no template) is no asset
    assert sheet.template_blocks == {"PowerplantBuilding": ["Cost", "Powerplant", "Standard"], "Product": ["Standard"]}
    derived = record(sheet, 101)
    assert derived.template == "PowerplantBuilding" and "Cost" in derived.components  # the base's blocks come through


def test_links_follow_the_schema_and_a_number_that_is_a_guid_by_chance_is_no_link():
    links = dict(record(pattern1800.load(sheet_tree()), 100).links)
    assert links["Cost/Costs/*/Ingredient"] == "asset:Product"
    assert links["Standard/InfoDescription"] == "asset:Text"
    assert links["Attackable/AttackableType"] == "key:AttackableType"
    assert links["Object/Variations/*/Filename"] == "file:.cfg"
    assert "Attackable/MaximumHitPoints" not in links  # 100 is the plant's own GUID, and the field is an integer
    assert "Cost/Costs/*/Amount" not in links


def test_a_flags_field_over_a_dataset_reads_as_a_choice():
    fields = pattern1800.load(sheet_tree()).fields
    assert (
        fields[("Powerplant", "Regions")].data_type == "Choice"
        and fields[("Powerplant", "Regions")].dataset == "Region"
    )


def test_the_stripped_schema_serves_when_the_full_one_is_missing():
    stripped = sheet_files()
    del stripped[EXPORT + "properties-toolone.xml"]
    stripped[EXPORT + "properties.xml"] = sheet_files()[EXPORT + "properties-toolone.xml"]
    assert ("Cost", "Costs") in pattern1800.load(FakeTree(stripped)).fields


def test_the_build_is_the_executables_date_and_the_checksum_of_the_asset_list(tmp_path):
    exe = tmp_path / "Bin" / "Win64" / "Anno1800.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(executable(1731334369))  # 2024-11-11
    assert pattern1800.install_build(tmp_path, sheet_tree()) == "build 2024-11-11 assets 4be99e011301"
    exe.unlink()
    assert pattern1800.install_build(tmp_path, sheet_tree()) == "assets 4be99e011301"
    assert pattern1800.install_build(tmp_path, FakeTree({})) == "unknown"
    exe.write_bytes(b"MZ")  # a file that is no executable
    assert pattern1800.install_build(tmp_path, FakeTree({})) == "unknown"


def test_a_folder_without_the_asset_list_is_no_install():
    with pytest.raises(patterndata.CPatternError, match="not an Anno 1800 install"):
        pattern1800.load(FakeTree({SCENARIO: "<AssetList />"}))


@pytest.mark.parametrize("text", ["", "<AssetList><Groups><Group><Assets><Asset>", "not xml at all"])
def test_a_damaged_asset_list_raises_the_contract_error_naming_the_file(text):
    with pytest.raises(patterndata.CPatternError, match="assets.xml"):
        pattern1800.load(sheet_tree(**{EXPORT + "assets.xml": text}))


def test_a_damaged_schema_file_and_an_unreadable_template_file_raise_the_contract_error():
    with pytest.raises(patterndata.CPatternError, match="properties-toolone.xml"):
        pattern1800.load(sheet_tree(**{EXPORT + "properties-toolone.xml": "<Properties>"}))
    with pytest.raises(patterndata.CPatternError, match="templates.xml"):
        pattern1800.load(FakeTree(sheet_files(), broken=[EXPORT + "templates.xml"]))


def test_a_missing_template_file_leaves_the_defaults_empty():
    files = sheet_files()
    del files[EXPORT + "templates.xml"]
    assert pattern1800.load(FakeTree(files)).template_blocks == {}
