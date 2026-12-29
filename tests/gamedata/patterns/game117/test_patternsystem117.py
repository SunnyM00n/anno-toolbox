import json
import types

import pytest

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117 import pattern117, patternsystem117
from annotoolbox.gamedata.patterns.game117.patternkind117 import SContext, SSelector
from annotoolbox.gamedata.patterns.game117.patternsystem117 import SSystem

VANILLA = (
    "<AssetList>"
    "<Asset><Template>Config</Template><Values><Standard><GUID>1</GUID><Name>Cfg A</Name></Standard>"
    "<Config><Mode>Fast</Mode><Count>3</Count><Target>11</Target></Config></Values></Asset>"
    "<Asset><Template>Config</Template><Values><Standard><GUID>2</GUID><Name>Cfg B</Name></Standard>"
    "<Config><Mode>Slow</Mode><Count>4</Count></Config></Values></Asset>"
    "<Asset><Template>Building</Template><Values><Standard><GUID>11</GUID><Name>Hut</Name></Standard>"
    "<Infectable><Fire><Heat>2</Heat></Fire></Infectable></Values></Asset>"
    "<Asset><Template>Building</Template><Values><Standard><GUID>12</GUID><Name>Hall</Name></Standard>"
    "<Nested><Infectable><Fire><Heat>5</Heat></Fire></Infectable></Nested></Values></Asset>"
    "<Asset><Template>Other</Template><Values><Standard><GUID>13</GUID></Standard><Plain /></Values></Asset>"
    "</AssetList>"
)
LUA = "- `rdgs.CFireManager` — 2 fields, 5 methods (`x.lua`)\n- `rdgs.CUnrelated` — 1 fields, 1 methods (`y.lua`)\n"
SYSTEM = SSystem(
    "demo",
    "demos",
    "a demo",
    features=(SSelector("Config"),),
    tags=("Infectable", "Missing"),
    lua=(r"Fire",),
    kinds=("building-production",),
)


class FakeAssets:
    m_text = VANILLA


def read(system=SYSTEM):
    context = SContext(FakeAssets(), pattern117.build_index(VANILLA), "b1")
    return patternsystem117.build(system, patternsystem117.collect(context, [system])[system.name], "b1", LUA)


def test_a_system_file_holds_its_assets_the_tags_that_take_part_and_the_lua_classes():
    file = read()
    (feature,) = file["features"]
    assert (
        feature["template"] == "Config"
        and feature["assets"] == 2
        and feature["examples"][0] == {"guid": 1, "name": "Cfg A"}
    )
    assert {row["name"] for row in feature["components"]} == {"Standard", "Config"}
    assert feature["enums"] == {"Config/Mode": {"Fast": 1, "Slow": 1}}  # a number is no enum
    assert [link["path"] for link in feature["links"]] == ["Config/Target"]
    tags = {row["tag"]: row for row in file["participants"]}
    assert tags["Infectable"]["assets"] == 2 and tags["Infectable"]["templates"] == {"Building": 2}
    assert tags["Infectable"]["paths"] == {"Infectable": 1, "Nested/Infectable": 1}  # at any depth, the path says where
    assert tags["Infectable"]["examples"] == [11, 12] and tags["Missing"]["assets"] == 0
    assert file["lua"] == [{"class": "rdgs.CFireManager", "fields": 2, "methods": 5}]  # only what the system names
    assert file["kinds"] == ["building-production"] and file["game_build"] == "b1"


def test_a_file_reads_back_and_a_missing_or_wrong_file_is_told(tmp_path):
    file = read()
    patternsystem117.system_path("demo", tmp_path).write_text(
        patternsystem117.render(file), encoding="utf-8", newline="\n"
    )
    assert patternsystem117.read("demo", tmp_path) == file
    assert patternsystem117.read("other", tmp_path) is None
    for text in ("{not json", "[1]", '{"features": 1, "participants": []}'):
        patternsystem117.system_path("bad", tmp_path).write_text(text, encoding="utf-8", newline="\n")
        with pytest.raises(patterndata.CPatternError):
            patternsystem117.read("bad", tmp_path)


def test_a_stored_system_file_names_no_dead_group_and_no_dead_tag():
    for system in patternsystem117.discover():
        stored = patternsystem117.read(system.name)
        assert stored is not None, f"{system.name}: no stored file (run contract117.py update --system)"
        assert stored["system"] == system.name
        groups = stored["features"] + stored["ui_features"]
        assert [row["template"] for row in groups if not row["assets"]] == [], system.name
        assert [row["tag"] for row in stored["participants"] if not row["assets"]] == [], system.name


def test_the_drift_names_new_and_gone_groups_tags_and_counts():
    stored = read()
    assert patternsystem117.drift(stored, stored).is_clean
    fresh = read()
    fresh["features"] = [
        {**fresh["features"][0], "assets": 3},
        {**fresh["features"][0], "template": "Added", "names": ""},
    ]
    fresh["participants"][0] = {**fresh["participants"][0], "templates": {"Building": 2, "Newcomer": 1}, "assets": 3}
    fresh["lua"] = []
    report = patternsystem117.drift(stored, fresh)
    assert report.new_features == ["Added"] and report.gone_features == ["lua rdgs.CFireManager"]
    assert report.new_tags == ["Infectable on Newcomer"] and sorted(report.changed_counts) == [
        "Config: 2 -> 3",
        "Infectable: 2 -> 3",
    ]
    assert not report.is_clean


def test_the_drift_names_movies_that_came_or_went_and_ignores_a_read_without_movies():
    stored = {**read(), "movies": ["a", "b"]}
    fresh = {**read(), "movies": ["b", "c"]}
    report = patternsystem117.drift(stored, fresh)
    assert (report.new_movies, report.gone_movies) == (["c"], ["a"]) and not report.is_clean
    assert patternsystem117.drift(stored, read()).is_clean  # the fresh read did not look at the movies
    assert patternsystem117.drift(read(), fresh).new_movies == ["b", "c"]  # a file from before the movies part


def test_a_files_movies_are_rendered_in_its_head_and_a_file_without_them_is_as_before():
    file = {**read(), "movies": ["a", "b"]}
    assert json.loads(patternsystem117.render(file))["movies"] == ["a", "b"]
    assert "movies" not in json.loads(patternsystem117.render(read()))


def test_systems_are_found_in_the_modules_and_a_clash_or_a_bad_name_is_an_error(monkeypatch):
    names = {system.name for system in patternsystem117.discover()}
    assert {"incidents", "faith"} <= names
    twin = types.SimpleNamespace(SYSTEMS=(SYSTEM, SYSTEM))
    monkeypatch.setattr(patternsystem117.importlib, "import_module", lambda name: twin)
    with pytest.raises(patterndata.CPatternError, match="defined twice"):
        patternsystem117.discover()
    bad = types.SimpleNamespace(SYSTEMS=(SSystem("Bad_Name", "x", "x"),))
    monkeypatch.setattr(patternsystem117.importlib, "import_module", lambda name: bad)
    with pytest.raises(patterndata.CPatternError, match="kebab"):
        patternsystem117.discover()
