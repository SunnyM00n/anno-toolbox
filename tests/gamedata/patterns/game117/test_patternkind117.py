import importlib
import pkgutil
import re
import types
from collections import Counter

import pytest

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117 import kinds as patternkinds
from annotoolbox.gamedata.patterns.game117 import pattern117, patternkind117
from annotoolbox.gamedata.patterns.game117.patternkind117 import SKind, SSelector
from annotoolbox.gamedata.patterns.game1800 import pattern1800, patternkind1800
from annotoolbox.gamedata.patterns.game2070 import pattern2070, patternkind2070
from annotoolbox.gamedata.patterns.game2205 import pattern2205, patternkind2205

VANILLA = (
    "<AssetList>"
    + "".join(
        f"<Asset><Template>Thing</Template><Values><Standard><GUID>{n}</GUID><Name>Thing Roman {n}</Name></Standard>"
        "<Mesh /><Health /><Text><OasisId>-6900000000000000001</OasisId></Text></Values></Asset>"
        for n in (1, 2, 3)
    )
    + "<Asset><Template>Thing</Template><Values><Standard><GUID>4</GUID><Name>Thing Other</Name></Standard>"
    "<Mesh /></Values></Asset></AssetList>"
)


class FakeAssets:
    m_text = VANILLA
    templates_text = (
        "<Templates><Template><Name>Thing</Name><Properties><Standard /><Health /></Properties></Template></Templates>"
    )


def context():
    return patternkind117.SContext(FakeAssets(), pattern117.build_index(VANILLA), "b1")


KIND = SKind("thing", "things", "a thing", (SSelector("Thing", "Roman"),))


def test_the_kinds_are_collected_from_one_read_of_the_list():
    assert [r.guid for r in patternkind117.collect(context(), [KIND])["thing"]] == [1, 2, 3]


def test_a_selector_without_names_picks_every_asset_of_its_template():
    every = SKind("every", "things", "x", (SSelector("Thing"),))
    assert [r.guid for r in patternkind117.collect(context(), [every])["every"]] == [1, 2, 3, 4]


def test_a_file_kind_is_read_by_its_own_reader():
    def read_files(found):
        assert found.game_build == "b1"
        return [pattern117.SRecord("t", 1, "one", ("A",), ())]

    kind = SKind("thing-file", "things", "x", records=read_files)
    assert [r.name for r in patternkind117.collect(context(), [kind])["thing-file"]] == ["one"]
    assert patternkind117.collect(context(), [SKind("bare", "things", "x")])["bare"] == []


def test_a_pattern_is_built_with_the_template_defaults():
    ctx = context()
    pattern = patternkind117.build(ctx, KIND, patternkind117.collect(ctx, [KIND])["thing"])
    assert pattern["template_defaults"] == {"Thing": ["Health", "Standard"]} and pattern["assets"] == 3
    assert pattern["selectors"] == [{"template": "Thing", "names": "Roman"}]


def test_a_stored_pattern_is_checked_against_a_fresh_one():
    ctx = context()
    stored = patternkind117.build(ctx, KIND, patternkind117.collect(ctx, [KIND])["thing"])
    assert patternkind117.drift(stored, stored).is_clean
    fresh = {**stored, "assets": 4, "components": [*stored["components"], {"name": "New", "count": 1, "examples": []}]}
    report = patternkind117.drift(stored, fresh)
    assert report.new_components == ["New"] and report.assets == (3, 4) and not report.is_clean


def test_kinds_are_found_in_the_modules_of_the_package_and_a_clash_is_an_error(monkeypatch):
    kinds = patternkind117.discover()
    assert "building-production" in {kind.name for kind in kinds} and [k.name for k in kinds] == sorted(
        k.name for k in kinds
    )
    twin = types.SimpleNamespace(KINDS=(KIND, KIND))
    monkeypatch.setattr(patternkind117.importlib, "import_module", lambda name: twin)
    with pytest.raises(patterndata.CPatternError, match="defined twice"):
        patternkind117.discover()


def test_a_kind_name_must_be_kebab_case(monkeypatch):
    bad = types.SimpleNamespace(KINDS=(SKind("Bad_Name", "x", "x"),))
    monkeypatch.setattr(patternkind117.importlib, "import_module", lambda name: bad)
    with pytest.raises(patterndata.CPatternError, match="kebab"):
        patternkind117.discover()


AREA_PREFIXES = {
    "actors": ("actor-", "effect-", "sequence-", "sound-"),
    "buildings": ("building-",),
    "goods": ("goods-", "item-"),
    "quests": ("",),
    "units": ("unit-",),
    "world": ("world-",),
}


def test_every_module_of_the_package_has_its_area_listed_here():
    modules = {info.name for info in pkgutil.iter_modules(patternkinds.__path__)}
    assert modules == set(AREA_PREFIXES)


@pytest.mark.parametrize("area", sorted(AREA_PREFIXES))
def test_every_kind_of_a_module_is_named_for_its_area_has_valid_patterns_and_a_stored_pattern(area):
    # a name used twice is `discover`'s own error (the clash test above)
    kinds = importlib.import_module(f"{patternkinds.__name__}.{area}").KINDS
    assert kinds
    for kind in kinds:
        assert kind.area == area and kind.summary and kind.name.startswith(AREA_PREFIXES[area]), kind.name
        assert bool(kind.selectors) != bool(kind.records), kind.name
        for selector in kind.selectors:
            re.compile(selector.names)
        stored = pattern117.read_pattern(kind.name)
        assert stored is not None and stored["assets"] > 0, kind.name


SHEETS = {
    "1800": (patternkind1800, pattern1800, r"[a-z]+(-[a-z]+)*", 100),
    "2070": (patternkind2070, pattern2070, r"[a-z]+(-[a-z]+)+", 80),
    "2205": (patternkind2205, pattern2205, r"[a-z]+(-[a-z]+)+", 90),
}


@pytest.mark.parametrize("game", sorted(SHEETS))
def test_every_kind_of_a_sheet_has_a_unique_kebab_name_an_area_a_summary_and_templates(game):
    kinds = SHEETS[game][0].discover()
    assert len({kind.name for kind in kinds}) == len(kinds) > SHEETS[game][3]
    for kind in kinds:
        assert re.fullmatch(SHEETS[game][2], kind.name), kind.name
        assert kind.area and kind.summary and kind.selectors and not kind.records, kind.name


@pytest.mark.parametrize("game", sorted(SHEETS))
def test_a_template_belongs_to_one_kind_only(game):
    used = Counter(selector.template for kind in SHEETS[game][0].discover() for selector in kind.selectors)
    assert [template for template, count in used.items() if count > 1] == []


@pytest.mark.parametrize("game", sorted(SHEETS))
def test_every_kind_of_a_sheet_has_a_stored_pattern_and_every_stored_pattern_has_a_kind(game):
    package, sheet, _, _ = SHEETS[game]
    kinds = {kind.name: kind for kind in package.discover()}
    assert {path.stem for path in sheet.PATTERN_DIR.glob("*.json")} == set(kinds)
    for name, kind in kinds.items():
        pattern = pattern117.read_pattern(name, sheet.PATTERN_DIR)
        assert pattern is not None and pattern["assets"] > 0 and pattern["game_build"] != "unknown", name
        assert {row["template"] for row in pattern["selectors"]} == {s.template for s in kind.selectors}, name


def test_every_stored_pattern_has_a_kind_and_the_framework_files_name_their_owner():
    names = {kind.name for kind in patternkind117.discover()}
    stored = {path.stem for path in pattern117.PATTERN_DIR.glob("*.json")}
    assert stored == names and all(kind.area and kind.summary for kind in patternkind117.discover())
