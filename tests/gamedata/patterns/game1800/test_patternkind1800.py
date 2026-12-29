import pytest
from tests.mod.sheet1800fakes import sheet_tree

from annotoolbox.gamedata.patterns.game117 import pattern117, patternkind117
from annotoolbox.gamedata.patterns.game1800 import pattern1800, patternkind1800

THING = patternkind1800.kind("plant", "things", "a power plant", "PowerplantBuilding")
GOODS = patternkind1800.kind("goods", "things", "a good", "Product")
EMPTY = patternkind1800.kind("none", "things", "no asset has it", "NoSuchTemplate")
AREAS = {
    "buildings", "units", "items", "effects", "quests", "expeditions", "newspaper", "economy", "features", "world",
    "ui", "texts", "incidents", "meta",
}  # fmt: skip


@pytest.fixture
def sheet():
    return pattern1800.load(sheet_tree(), "b1")


def test_update_writes_a_file_per_kind_with_assets_and_check_is_silent_on_a_fresh_one(sheet, tmp_path):
    lines = patternkind1800.update(sheet, [THING, EMPTY], tmp_path)
    assert lines[0] == "pattern plant: 2 assets, 7 blocks, 7 links" or lines[0].startswith("pattern plant: 2 assets")
    assert "no assets" in lines[1] and not (tmp_path / "none.json").exists()
    assert pattern117.read_pattern("plant", tmp_path)["game_build"] == "b1"
    assert patternkind1800.check(sheet, [THING, EMPTY], tmp_path) == []


def test_check_names_a_new_block_a_missing_file_and_a_file_no_kind_names(sheet, tmp_path):
    patternkind1800.update(sheet, [THING, GOODS], tmp_path)
    sheet.assets[0].values["Brand"] = "new"  # a block the stored pattern has not seen
    (tmp_path / "goods.json").unlink()
    lines = patternkind1800.check(sheet, [THING, GOODS], tmp_path)
    assert "  new block: Brand" in lines and "pattern goods: no file (run update)" in lines
    assert patternkind1800.check(sheet, [GOODS], tmp_path) == [
        "pattern goods: no file (run update)",
        "pattern file plant.json: no kind names it",
    ]


def test_the_templates_no_kind_names_are_listed_with_their_asset_counts(sheet):
    assert patternkind1800.uncovered(sheet, [GOODS]) == {"PowerplantBuilding": 2, "Text": 1}
    assert patternkind1800.uncovered(sheet, [THING, GOODS]) == {"Text": 1}


def test_the_kinds_of_1800_fall_into_the_known_areas():
    assert {kind.area for kind in patternkind1800.discover()} == AREAS


def test_1800s_sheet_has_its_own_kinds_and_folder_and_117s_default_is_unchanged():
    names = {kind.name for kind in patternkind1800.discover()}
    assert "building-powerplant" in names and "actor-bird" not in names
    assert "actor-bird" in {kind.name for kind in patternkind117.discover()}
    assert pattern1800.PATTERN_DIR not in (pattern117.PATTERN_DIR, pattern117.PATTERN_DIR.parent / "patterns-2070")


def test_the_stored_power_plant_pattern_names_the_blocks_of_the_system_and_links_by_the_schema():
    pattern = pattern117.read_pattern("building-powerplant", pattern1800.PATTERN_DIR)
    blocks = {row["name"]: row["count"] for row in pattern["components"]}
    assert blocks["Powerplant"] == pattern["assets"] == 5
    links = {row["path"]: row for row in pattern["links"]}
    assert "Attackable/MaximumHitPoints" not in links  # a plain integer, not a guid that looks like one
    assert links["Cost/Costs/*/Ingredient"]["targets"] == {"asset:Product": 5}
    assert {row["ref"] for row in pattern["links"]} <= set(pattern117.REFERENCED_BY.values())
