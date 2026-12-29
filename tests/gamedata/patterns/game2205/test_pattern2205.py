from pathlib import Path

import pytest
from tests.fakes import FakeTree
from tests.gamedata.patterns.game2205.patternmoviefakes import screens_ui_files
from tests.mod.sheet2205fakes import PACK, sheet_files, sheet_tree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game2070 import pattern2070
from annotoolbox.gamedata.patterns.game2205 import pattern2205


def record(sheet, guid):
    asset = next(a for a in sheet.assets if a.guid == guid)
    return pattern2070.record_of(asset, sheet)


def test_the_install_is_read_with_inheritance_resolved_and_the_schema_files_left_out():
    sheet = pattern2205.load(sheet_tree(), "1.8.3741 data18")
    assert sheet.game_build == "1.8.3741 data18" and sheet.problems == []
    assert sheet.index == {10: "PowerPlant", 20: "Port", 11: "PowerPlant", 30: "Quest"}
    assert sheet.template_blocks["PowerPlant"] == ["Factory", "Maintenance", "Standard"]
    derived = record(sheet, 11)
    assert derived.template == "PowerPlant" and "Maintenance" in derived.components  # the base's blocks come through


def test_a_flag_set_reads_as_a_dataset_member_and_an_asset_made_in_place_as_an_asset():
    sheet = pattern2205.load(sheet_tree())
    links = dict(record(sheet, 20).links)
    assert links["SpacePort/AllowedTradeRouteDestinations"] == "key:Region"
    quest = dict(record(sheet, 30).links)
    assert quest["Quest/Reward"] == "asset:PowerPlant"
    assert quest["Quest/Next"] == "asset:?"  # a GUID no asset has
    assert dict(record(sheet, 10).links)["Factory/Output/*/Type"] == "key:ProductType"


def test_the_content_packs_come_after_the_game_and_redefine_an_asset():
    tree = sheet_tree(**{"data/dlc01/config/game/asset/asset.xml": PACK})
    assert pattern2205.asset_files(tree)[-1] == "data/dlc01/config/game/asset/asset.xml"
    sheet = pattern2205.load(tree)
    assert [a.name for a in sheet.assets if a.guid == 10] == ["plant redefined"]


def test_only_the_asset_folders_are_read():
    tree = sheet_tree(**{"data/config/engine/ambientsettings/a.xml": PACK, "data/ui/x.dep.xml": PACK})
    assert pattern2205.asset_files(tree) == [
        "data/config/game/asset/objects/buildings.xml",
        "data/config/game/asset/quests.xml",
    ]


def test_an_install_with_no_files_gives_an_empty_sheet():
    sheet = pattern2205.load(FakeTree({}))
    assert sheet.assets == [] and sheet.index == {} and sheet.fields == {} and sheet.template_blocks == {}


@pytest.mark.parametrize("text", ["", "<Group><Assets><Asset>", "not xml at all"])
def test_a_damaged_asset_file_raises_the_contract_error_naming_the_file(text):
    files = sheet_files(**{"data/config/game/asset/quests.xml": text})
    with pytest.raises(patterndata.CPatternError, match="quests.xml"):
        pattern2205.load(FakeTree(files))


def test_a_damaged_schema_file_raises_the_contract_error():
    files = sheet_files(**{"data/config/game/asset/properties.xml": "<Properties>"})
    with pytest.raises(patterndata.CPatternError, match="properties.xml"):
        pattern2205.load(FakeTree(files))


def test_an_unreadable_file_raises_the_contract_error():
    tree = FakeTree(sheet_files(), broken=["data/config/game/asset/templates.xml"])
    with pytest.raises(patterndata.CPatternError, match="templates.xml"):
        pattern2205.load(tree)


def test_the_extra_reads_are_left_unread_where_the_install_has_no_such_files():
    sheet = pattern2205.load(sheet_tree())
    extras = pattern2205.with_extras(sheet, sheet_tree())
    assert extras.screens is None and extras.datasets is None and extras.assets == sheet.assets


def test_the_extra_reads_take_the_datasets_and_the_screens_of_an_install_that_has_them():
    files = {
        "data/config/game/datasets.xml": "<DataSets><DataSet><Name>Region</Name><Items><Item><Name>Earth</Name></Item></Items></DataSet></DataSets>",
    }
    tree = sheet_tree(**files)
    tree.files.update(screens_ui_files())
    extras = pattern2205.with_extras(pattern2205.load(tree), tree)
    assert extras.datasets == {"Region": ("Earth",)}
    assert extras.screens == {}  # the fake release movie has no controller of the game's name: no screen is listed


def test_a_damaged_datasets_file_raises_the_contract_error():
    tree = sheet_tree(**{"data/config/game/datasets.xml": "<DataSets"})
    with pytest.raises(patterndata.CPatternError, match="datasets.xml"):
        pattern2205.with_extras(pattern2205.load(tree), tree)


def test_the_build_is_the_newest_archive_when_the_executable_has_no_version(tmp_path: Path):
    class Archive:
        name = "data18"

    class Tree:
        m_archives = [Archive()]

    assert pattern2205.install_build(tmp_path, Tree()) == "data18"
    assert pattern2205.install_build(tmp_path, FakeTree({})) == "unknown"
