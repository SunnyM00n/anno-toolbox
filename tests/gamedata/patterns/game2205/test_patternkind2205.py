import pytest
from tests.mod.sheet2205fakes import sheet_tree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117 import pattern117
from annotoolbox.gamedata.patterns.game2205 import pattern2205, patternkind2205

PLANT = patternkind2205.kind("plant", "things", "a plant", "PowerPlant")
PORT = patternkind2205.kind("port", "things", "a port", "Port")
NONE = patternkind2205.kind("none", "things", "no asset has it", "NoSuchTemplate")


@pytest.fixture
def sheet():
    return pattern2205.load(sheet_tree(), "1.8 data18")


def test_a_kind_collects_its_templates_and_builds_the_117_pattern(sheet):
    records = patternkind2205.collect(sheet, [PLANT, PORT, NONE])
    assert [r.guid for r in records["plant"]] == [10, 11] and records["none"] == []
    pattern = patternkind2205.build(sheet, PLANT, records["plant"])
    assert pattern["assets"] == 2 and pattern["game_build"] == "1.8 data18"
    assert {row["name"] for row in pattern["components"]} == {"Standard", "Factory", "Maintenance"}
    assert pattern["template_defaults"] == {"PowerPlant": ["Factory", "Maintenance", "Standard"]}


def test_update_writes_one_file_per_kind_with_assets_and_check_finds_no_drift(sheet, tmp_path):
    lines = patternkind2205.update(sheet, [PLANT, NONE], tmp_path)
    assert lines[0].startswith("pattern plant: 2 assets") and "no assets" in lines[1]
    assert [p.name for p in tmp_path.glob("*.json")] == ["plant.json"]
    assert patternkind2205.check(sheet, [PLANT], tmp_path) == []


def test_check_reports_a_block_gone_a_kind_without_a_file_and_a_file_without_a_kind(sheet, tmp_path):
    patternkind2205.update(sheet, [PLANT, PORT], tmp_path)
    stripped = pattern2205.load(sheet_tree(**{"data/config/game/asset/objects/buildings.xml": "<Group />"}))
    lines = patternkind2205.check(stripped, [PLANT], tmp_path)
    assert "pattern plant: assets 2 -> 0" in lines[0]
    assert "pattern file port.json: no kind names it" in lines
    assert patternkind2205.check(sheet, [PLANT, PORT, patternkind2205.kind("q", "t", "s", "Quest")], tmp_path) == [
        "pattern q: no file (run update)"
    ]


def test_uncovered_lists_the_templates_no_kind_names(sheet):
    assert patternkind2205.uncovered(sheet, [PORT]) == {"PowerPlant": 2, "Quest": 1}
    assert patternkind2205.uncovered(sheet, [PLANT, PORT]) == {"Quest": 1}


def test_the_default_folder_is_2205s_and_the_kinds_are_its_own():
    assert pattern2205.PATTERN_DIR == patterndata.kinds_dir("2205")
    names = {kind.name for kind in patternkind2205.discover()}
    assert "building-energy" in names and "building-factory" in names


def test_a_kind_name_used_twice_raises(monkeypatch):
    from annotoolbox.gamedata.patterns.game2205.kinds import texts

    monkeypatch.setattr(texts, "KINDS", (patternkind2205.kind("audio-sound", "texts", "x", "Text"),))
    with pytest.raises(patterndata.CPatternError, match="twice"):
        patternkind2205.discover()


def test_a_stored_pattern_reads_back_through_117s_reader(sheet, tmp_path):
    patternkind2205.update(sheet, [PLANT], tmp_path)
    assert pattern117.read_pattern("plant", tmp_path)["assets"] == 2
