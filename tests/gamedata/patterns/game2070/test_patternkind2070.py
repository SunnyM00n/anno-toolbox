import json

import pytest
from tests.mod.sheet2070fakes import sheet_tree

from annotoolbox.gamedata.patterns.game117 import pattern117, patternkind117
from annotoolbox.gamedata.patterns.game117.patternkind117 import SKind, SSelector
from annotoolbox.gamedata.patterns.game2070 import pattern2070, patternkind2070

THING = patternkind2070.kind("thing", "things", "a thing", "Thing")
OTHER = patternkind2070.kind("other", "things", "another", "Other")
NAMED = SKind("named", "things", "by name", (SSelector("Thing", "A$"),))
NONE = patternkind2070.kind("none", "things", "no asset has it", "NoSuchTemplate")


@pytest.fixture
def sheet():
    return pattern2070.load(sheet_tree(), "patch9")


def test_the_kinds_are_collected_from_one_read_and_picked_by_template_and_name(sheet):
    found = patternkind2070.collect(sheet, [THING, OTHER, NAMED, NONE])
    assert [r.guid for r in found["thing"]] == [10, 11]
    assert [r.guid for r in found["named"]] == [10]  # the name selects: "Thing A" ends in A, "Thing B" does not
    assert [r.guid for r in found["other"]] == [20] and found["none"] == []


def test_a_pattern_counts_blocks_and_links_and_holds_the_templates_defaults(sheet):
    records = patternkind2070.collect(sheet, [THING])["thing"]
    pattern = patternkind2070.build(sheet, THING, records)
    assert pattern["game_build"] == "patch9" and pattern["assets"] == 2
    assert pattern["template_defaults"] == {"Thing": ["Cost", "Mesh", "Standard"]}
    assert {row["name"]: row["count"] for row in pattern["components"]}["Object"] == 2
    links = {row["path"]: row for row in pattern["links"]}
    assert links["Object/Variations/*/Filename"]["ref"] == "path"
    assert links["Cost/ProductCost/*"]["ref"] == "dataset member"
    assert links["Mesh/SoundLoop"]["ref"] == "audio id"


def test_update_writes_one_file_per_kind_with_assets_and_says_so_for_an_empty_kind(sheet, tmp_path):
    lines = patternkind2070.update(sheet, [THING, NONE], tmp_path)
    assert (tmp_path / "thing.json").is_file() and not (tmp_path / "none.json").exists()
    assert lines[0].startswith("pattern thing: 2 assets") and "no assets" in lines[1]
    stored = pattern117.read_pattern("thing", tmp_path)
    assert stored is not None and json.loads((tmp_path / "thing.json").read_text(encoding="utf-8"))["kind"] == "thing"


def test_check_is_silent_on_a_fresh_pattern_and_names_what_drifted(sheet, tmp_path):
    patternkind2070.update(sheet, [THING], tmp_path)
    assert patternkind2070.check(sheet, [THING], tmp_path) == []
    changed = pattern2070.load(sheet_tree(), "patch9")
    changed.assets[0].values["Brand"] = "new"  # a block the stored pattern has not seen
    lines = patternkind2070.check(changed, [THING], tmp_path)
    assert lines[0] == "pattern thing: assets 2 -> 2" and "  new block: Brand" in lines


def test_check_names_a_kind_without_a_file_and_a_file_without_a_kind(sheet, tmp_path):
    patternkind2070.update(sheet, [THING, OTHER], tmp_path)
    (tmp_path / "other.json").unlink()
    lines = patternkind2070.check(sheet, [THING, OTHER, NONE], tmp_path)
    assert lines == ["pattern other: no file (run update)"]  # NONE has no assets and no file: nothing to say
    assert patternkind2070.check(sheet, [OTHER], tmp_path) == [
        "pattern other: no file (run update)",
        "pattern file thing.json: no kind names it",
    ]


def test_checking_one_kind_does_not_call_the_files_of_the_others_strays(sheet, tmp_path, monkeypatch):
    patternkind2070.update(sheet, [THING, OTHER], tmp_path)
    monkeypatch.setattr(patternkind2070, "discover", lambda: [THING, OTHER])
    assert patternkind2070.check(sheet, [THING], tmp_path) == []  # other.json belongs to a kind of the package
    (tmp_path / "gone.json").write_text("{}", encoding="utf-8", newline="\n")
    assert patternkind2070.check(sheet, [THING], tmp_path) == ["pattern file gone.json: no kind names it"]
    assert patternkind2070.check(sheet, [THING], tmp_path, known=["thing", "other", "gone"]) == []


def test_the_templates_no_kind_names_are_listed_with_their_asset_counts(sheet):
    assert patternkind2070.uncovered(sheet, [OTHER]) == {"Thing": 2}
    assert patternkind2070.uncovered(sheet, [THING, OTHER]) == {}


def test_discover_reads_the_kinds_of_the_2070_package_and_117s_default_is_unchanged():
    names = {kind.name for kind in patternkind2070.discover()}
    assert "building-factory" in names and "unit-warship" in names
    assert {kind.name for kind in patternkind117.discover()}.isdisjoint({"building-factory", "unit-warship"})
