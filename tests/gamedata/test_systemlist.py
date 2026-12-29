"""The systems list the navigator and the GUID bands read (gamedata/systemlist.py)."""

from __future__ import annotations

import json

import pytest

from annotoolbox.gamedata import systemlist

ROW = {
    "system": "seasons",
    "area": "seasons",
    "summary": "Seasons",
    "templates": [{"template": "Season", "assets": 2}],
    "scenes": [{"template": "SeasonScene", "assets": 1}],
    "kinds": ["a-kind"],
    "tags": [],
    "lua_classes": 3,
    "doc": "reference/system-patterns.md#seasons-and-weather",
}


@pytest.fixture(autouse=True)
def fresh():
    systemlist.reset()
    yield
    systemlist.reset()


def write(tmp_path, data) -> object:
    path = tmp_path / "systems.json"
    path.write_text(json.dumps(data), encoding="utf-8", newline="\n")
    return path


def test_a_row_carries_its_templates_scenes_kinds_and_doc(tmp_path):
    (row,) = systemlist.read(write(tmp_path, {"game_build": "b", "systems": [ROW]}))
    assert row.system == "seasons" and row.templates == ("Season",) and row.scenes == ("SeasonScene",)
    assert row.kinds == ("a-kind",) and row.doc.endswith("#seasons-and-weather")


def test_systems_of_a_template_names_every_system_that_lists_it_as_asset_or_scene(tmp_path):
    other = {**ROW, "system": "festivals", "templates": [{"template": "Season", "assets": 1}], "scenes": []}
    path = write(tmp_path, {"systems": [ROW, other]})
    assert systemlist.systems_of("Season", path) == ("seasons", "festivals")
    assert systemlist.systems_of("SeasonScene", path) == ("seasons",)
    assert systemlist.systems_of("Nothing", path) == ()


@pytest.mark.parametrize("data", [[], {}, {"systems": [{}]}, {"systems": ["x"]}, {"systems": 3}, None])
def test_a_list_that_is_not_the_generated_object_raises_its_own_error(tmp_path, data):
    with pytest.raises(systemlist.CSystemListError):
        systemlist.read(write(tmp_path, data))


def test_a_missing_or_damaged_file_raises_its_own_error(tmp_path):
    with pytest.raises(systemlist.CSystemListError, match="cannot be read"):
        systemlist.read(tmp_path / "none.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8", newline="\n")
    with pytest.raises(systemlist.CSystemListError, match="unreadable"):
        systemlist.read(bad)


def test_the_shipped_list_reads_and_every_system_has_a_band():
    from annotoolbox.mod import guidbands

    rows = systemlist.read()
    assert rows and {row.system for row in rows} <= set(guidbands.SYSTEM_BANDS)
