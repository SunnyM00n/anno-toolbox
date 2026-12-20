import json

import pytest
from tests.mod.sheet2205fakes import sheet_tree

from annotoolbox.mod import pattern2205, patterndata, patternsystem117, patternsystem2205
from annotoolbox.mod.patternkind117 import SSelector
from annotoolbox.mod.patternsystem117 import SSystem

POWER = SSystem(
    "power",
    "things",
    "a power system",
    features=(SSelector("PowerPlant"),),
    ui_features=(SSelector("Port", "level"),),
    tags=("=Energy", "=Workforce", "CanTransferEnergy", "AllowedTradeRouteDestinations", "NoSuchTag", "=NoSuchWord"),
    facts=("a fact",),
)
OTHER = SSystem("other", "things", "another", features=(SSelector("Quest"),), tags=("Next",))


@pytest.fixture
def sheet():
    return pattern2205.load(sheet_tree(), "1.8 data18")


def participant(file, tag):
    return next(row for row in file["participants"] if row["tag"] == tag)


def test_a_value_tag_finds_the_leaves_that_hold_the_word_with_their_paths_and_templates(sheet):
    file = patternsystem2205.build(POWER, patternsystem2205.collect(sheet, [POWER])["power"], sheet.game_build)
    energy = participant(file, "=Energy")
    # a place per hit (as 117's files count): the output and the cost of the plant and of the derived one
    assert energy["assets"] == 4 and energy["templates"] == {"PowerPlant": 4}
    assert set(energy["paths"]) == {"Factory/Output/*/Type", "Maintenance/ActiveCosts/*/Type"}
    assert energy["links"]["Factory/Output/*/Type"] == {"key:ProductType": 2}
    assert participant(file, "=Workforce")["assets"] == 2
    assert participant(file, "=NoSuchWord")["assets"] == 0 and participant(file, "NoSuchTag")["templates"] == {}


def test_a_block_or_field_tag_finds_the_elements_by_name_and_their_links(sheet):
    file = patternsystem2205.build(POWER, patternsystem2205.collect(sheet, [POWER])["power"], sheet.game_build)
    transfer = participant(file, "CanTransferEnergy")
    assert transfer["examples"] == [20] and transfer["values"] == {}  # a number is no word
    assert participant(file, "AllowedTradeRouteDestinations")["links"] == {
        "SpacePort/AllowedTradeRouteDestinations": {"key:Region": 1}
    }


def test_the_systems_own_assets_are_grouped_by_template_and_name_with_blocks_and_links(sheet):
    file = patternsystem2205.build(POWER, patternsystem2205.collect(sheet, [POWER])["power"], sheet.game_build)
    plants = file["features"][0]
    assert plants["template"] == "PowerPlant" and plants["assets"] == 2
    assert [row["name"] for row in plants["components"]] == ["Factory", "Maintenance", "Standard"]
    assert plants["enums"]["Factory/Output/*/Type"] == {"Energy": 2}
    assert file["ui_features"][0]["names"] == "level" and file["ui_features"][0]["assets"] == 1
    assert file["lua"] == [] and file["facts"] == ["a fact"]


def test_two_systems_are_read_in_one_pass_and_keep_their_own_tags(sheet):
    data = patternsystem2205.collect(sheet, [POWER, OTHER])
    assert data["other"].tags["Next"].paths == {"Quest/Next": 1} and "Next" not in data["power"].tags


def test_update_writes_a_file_per_system_and_check_finds_no_drift_then_the_changes(sheet, tmp_path):
    lines = patternsystem2205.update(sheet, [POWER], tmp_path)
    assert lines == ["system power: 3 own assets in 1 groups, 4 of 6 tags found"]
    assert patternsystem2205.check(sheet, [POWER], tmp_path) == []
    assert json.loads((tmp_path / "power.json").read_text(encoding="utf-8"))["game_build"] == "1.8 data18"
    stripped = pattern2205.load(sheet_tree(**{"data/config/game/asset/objects/buildings.xml": "<Group />"}))
    lines = patternsystem2205.check(stripped, [POWER], tmp_path)
    assert lines[0] == "system power:" and any("gone tag: =Energy on PowerPlant" in line for line in lines)
    assert any("count" in line for line in lines) or any("gone group" in line for line in lines)


def test_check_reports_a_system_without_a_file_and_a_file_without_a_system(sheet, tmp_path):
    patternsystem2205.update(sheet, [POWER, OTHER], tmp_path)
    assert patternsystem2205.check(sheet, [POWER], tmp_path) == ["system file other.json: no system names it"]
    assert patternsystem2205.check(sheet, [SSystem("fresh", "things", "x")], tmp_path)[0] == (
        "system fresh: no file (run update)"
    )


def test_checking_one_system_does_not_call_the_files_of_the_others_strays(sheet, tmp_path, monkeypatch):
    patternsystem2205.update(sheet, [POWER, OTHER], tmp_path)
    monkeypatch.setattr(patternsystem2205, "discover", lambda: [POWER, OTHER])
    assert patternsystem2205.check(sheet, [POWER], tmp_path) == []  # the default names every system of the package
    assert patternsystem2205.check(sheet, [OTHER], tmp_path) == []
    (tmp_path / "gone.json").write_text("{}", encoding="utf-8", newline="\n")
    assert patternsystem2205.check(sheet, [POWER], tmp_path) == ["system file gone.json: no system names it"]
    assert patternsystem2205.check(sheet, [POWER], tmp_path, known=["other", "gone"]) == []


def test_the_stored_files_use_117s_reader(sheet, tmp_path):
    patternsystem2205.update(sheet, [POWER], tmp_path)
    assert patternsystem117.read("power", tmp_path)["system"] == "power"
    assert patternsystem2205.read("missing", tmp_path) is None


COMPARED_AREAS = {  # the systems with a stored file of their own assets, the install version and no Lua class
    "goods", "trade", "population", "modules", "science", "unlocks", "ports", "sectors", "dominance", "military",
    "quests", "voting",
}  # fmt: skip


def test_each_stored_file_has_its_assets_and_the_install_version():
    for system in patternsystem2205.discover():
        if system.area not in COMPARED_AREAS:
            continue
        file = patternsystem2205.read(system.name)
        assert file is not None, system.name
        assert file["game_build"].endswith("data18") and file["lua"] == [], system.name
        assert sum(row["assets"] for row in file["features"]) >= 1, system.name
        assert not any("117" in fact for fact in file["facts"]), system.name


def test_a_system_name_that_is_not_kebab_case_or_used_twice_raises(monkeypatch):
    from annotoolbox.mod.patternsystems2205 import energy

    monkeypatch.setattr(energy, "SYSTEMS", (SSystem("Bad_Name", "energy", "x"),))
    with pytest.raises(patterndata.CPatternError, match="kebab"):
        patternsystem2205.discover()
    monkeypatch.setattr(energy, "SYSTEMS", (SSystem("a-b", "energy", "x"), SSystem("a-b", "energy", "y")))
    with pytest.raises(patterndata.CPatternError, match="twice"):
        patternsystem2205.discover()


def test_the_stored_energy_systems_describe_the_energy_good_its_producers_and_its_transfer():
    names = {system.name for system in patternsystem2205.discover()}
    assert {"energy", "energy-transfer", "workforce"} <= names
    for name in ("energy", "energy-transfer", "workforce"):
        stored = patternsystem2205.read(name)
        assert stored is not None and stored["game_build"].endswith("data18") and stored["facts"], name
    energy = patternsystem2205.read("energy")
    assert participant(energy, "=Energy")["assets"] > 100
    assert {row["template"] for row in energy["features"]} >= {"Goods", "EnergyBuilding", "InfoLayerIcon"}
    transfer = patternsystem2205.read("energy-transfer")
    assert participant(transfer, "CanTransferEnergy")["templates"] == {"SpacePort": 4}
