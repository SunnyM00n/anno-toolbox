import pytest
from tests.mod.sheet1800fakes import sheet_tree

from annotoolbox.gamedata.patterns.game117 import patternsystem117
from annotoolbox.gamedata.patterns.game117.patternkind117 import SSelector
from annotoolbox.gamedata.patterns.game117.patternsystem117 import SSystem
from annotoolbox.gamedata.patterns.game1800 import pattern1800, patternkind1800, patternsystem1800
from annotoolbox.gamedata.patterns.game1800 import systems as patternsystems1800

PLANTS = SSystem(
    "plants",
    "things",
    "a demo system",
    features=(SSelector("PowerplantBuilding"),),
    tags=("IndustrializationDistance", "NoSuchBlock"),
)
WRITTEN = {"electricity", "heat", "irrigation", "workforce", "eco-balance"}


@pytest.fixture
def sheet():
    return pattern1800.load(sheet_tree(), "b1")


def test_update_writes_a_file_per_system_and_check_is_silent_on_a_fresh_one(sheet, tmp_path):
    lines = patternsystem1800.update(sheet, [PLANTS], tmp_path)
    assert lines == ["system plants: 2 own assets in 1 groups, 1 of 2 tags found"]
    stored = patternsystem1800.read("plants", tmp_path)
    assert stored["game_build"] == "b1" and stored["lua"] == []
    assert [row["tag"] for row in stored["participants"] if row["assets"]] == ["IndustrializationDistance"]
    assert patternsystem1800.check(sheet, [PLANTS], tmp_path) == []


def test_check_names_a_drifted_tag_and_a_system_without_a_file(sheet, tmp_path):
    patternsystem1800.update(sheet, [PLANTS], tmp_path)
    sheet.assets[0].values["Powerplant"]["IndustrializationDistance"] = ""  # the tag stays; a new template carries it
    sheet.assets.append(next(a for a in sheet.assets if a.guid == 200))
    sheet.assets[-1].values = {"Powerplant": {"IndustrializationDistance": "1"}, "Standard": {"GUID": "999"}}
    lines = patternsystem1800.check(sheet, [PLANTS], tmp_path)
    assert lines[0] == "system plants:" and "  new tag: IndustrializationDistance on Product" in lines
    other = SSystem("other", "things", "x")
    assert "system other: no file (run update)" in patternsystem1800.check(sheet, [other], tmp_path)


def test_a_stored_file_of_another_written_system_is_not_called_stray_but_an_unknown_one_is(sheet, tmp_path):
    patternsystem1800.update(sheet, [PLANTS], tmp_path)
    (tmp_path / "heat.json").write_text((tmp_path / "plants.json").read_text(encoding="utf-8"), encoding="utf-8")
    lines = patternsystem1800.check(sheet, [SSystem("other", "things", "x")], tmp_path)
    assert lines == [  # heat is a system of 1800 the caller left out; plants is no system at all
        "system other: no file (run update)",
        "system file plants.json: no system names it",
    ]


def test_systems_are_found_in_their_own_package_and_117s_default_is_unchanged():
    assert WRITTEN <= {system.name for system in patternsystem1800.discover()}
    assert patternsystem117.discover(patternsystems1800) == patternsystem1800.discover()
    assert "electricity" not in {system.name for system in patternsystem117.discover()}


def test_every_written_system_has_its_stored_file_and_names_things_that_exist():
    kinds = {kind.name for kind in patternkind1800.discover()}
    assert {path.stem for path in patternsystem1800.SYSTEM_DIR.glob("*.json")} == {
        system.name for system in patternsystem1800.discover()
    }
    for system in patternsystem1800.discover():
        stored = patternsystem1800.read(system.name)
        assert stored is not None and stored["features"] and stored["game_build"] != "unknown", system.name
        assert system.summary and system.area and system.facts, system.name
        assert set(system.kinds) <= kinds, system.name
        assert all(row["assets"] for row in stored["participants"]), system.name  # no tag the install does not carry
        assert stored["lua"] == []


def test_the_eco_balance_finds_the_scenario_system_in_the_base_list():
    stored = patternsystem1800.read("eco-balance")
    assert {row["template"] for row in stored["features"]} == {"EcoSystemFeature", "EcoSystemBuff", "ScenarioRuinEco"}
    assert {row["template"] for row in stored["ui_features"]} == {"IslandBarPollutionScene"}
    tags = {row["tag"]: row for row in stored["participants"]}
    assert tags["EcoSystemProvider"]["assets"] > tags["DeltaValue"]["assets"] > 0  # the block is everywhere, values few
    assert "FactoryBuilding7" in tags["EcoSystemProvider"]["templates"]
