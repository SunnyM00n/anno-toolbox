"""The shape of an asset in a game's reference sheet (gamedata/patterns/assetshape.py)."""

from __future__ import annotations

import json

import pytest

from annotoolbox.gamedata import systemlist
from annotoolbox.gamedata.patterns import assetshape, patterndata
from annotoolbox.mod import guidbands


def kind_file(kind: str, template: str, names: str = "", core=("A", "B"), rare=("Z",), defaults=("A",)) -> dict:
    components = [{"name": name, "count": 10, "examples": []} for name in core]
    components += [{"name": name, "count": 1, "examples": []} for name in rare]
    return {
        "kind": kind,
        "assets": 10,
        "selectors": [{"template": template, "names": names}],
        "templates": {template: 10},
        "template_defaults": {template: list(defaults)},
        "components": components,
        "links": [],
    }


def system_file(system: str, features: list[str], scenes: list[str] = (), kinds=()) -> dict:
    return {
        "system": system,
        "summary": f"{system} summary",
        "kinds": list(kinds),
        "features": [{"template": t} for t in features],
        "ui_features": [{"template": t} for t in scenes],
    }


@pytest.fixture
def sheet(tmp_path, monkeypatch):
    for game in ("117", "1800"):
        (tmp_path / game / "kinds").mkdir(parents=True)
        (tmp_path / game / "systems").mkdir(parents=True)
    files = {
        "117/kinds/k-roman.json": kind_file("k-roman", "Thing", names="Roman"),
        "117/kinds/k-other.json": kind_file("k-other", "Thing", names="Other", core=("C",)),
        "117/kinds/k-plain.json": kind_file("k-plain", "Item", core=("A", "B"), defaults=()),
        "117/systems/seasons.json": system_file("seasons", ["Item"], ["ItemScene"], ["k-plain"]),
        "117/systems/empty.json": system_file("empty", []),
        "1800/systems/expeditions.json": system_file("expeditions", ["Expedition"]),
    }
    for name, data in files.items():
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8", newline="\n")
    (tmp_path / "117" / "systems" / "empty.json").write_text(
        json.dumps(system_file("empty", [])), encoding="utf-8", newline="\n"
    )
    monkeypatch.setattr(patterndata, "DATA_DIR", tmp_path)
    systems_list = tmp_path / "list.json"
    rows = [
        {"system": "seasons", "area": "seasons", "summary": "", "templates": [{"template": "Item", "assets": 1}],
         "scenes": [{"template": "ItemScene", "assets": 1}], "kinds": [], "tags": [], "lua_classes": 0, "doc": None}
    ]  # fmt: skip
    systems_list.write_text(json.dumps({"systems": rows}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(systemlist, "DATA", systems_list)
    systemlist.reset()
    assetshape.reset()
    yield tmp_path
    systemlist.reset()
    assetshape.reset()


def test_the_kinds_of_a_template_follow_the_name_pattern_of_their_selector(sheet):
    assert [k.kind for k in assetshape.kinds_of("117", "Thing", "Roman 01")] == ["k-roman"]
    assert [k.kind for k in assetshape.kinds_of("117", "Thing", "Other 7")] == ["k-other"]
    assert [k.kind for k in assetshape.kinds_of("117", "Thing")] == [
        "k-other",
        "k-roman",
    ]  # no name: any pattern, files in name order
    assert assetshape.kinds_of("117", "Unknown") == ()


def test_the_core_blocks_are_those_nine_in_ten_assets_carry(sheet):
    (kind,) = assetshape.kinds_of("117", "Item")
    assert kind.core == ("A", "B") and "Z" not in kind.core


def test_a_block_the_asset_lacks_is_missing_unless_its_template_gives_it(sheet):
    shape = assetshape.shape_of("117", "Thing", blocks=["B"], name="Roman 1")
    assert shape.missing == ()  # A comes from the template's defaults, B the asset has
    assert assetshape.shape_of("117", "Thing", blocks=[], name="Roman 1").missing == ("B",)
    assert assetshape.shape_of("117", "Item", blocks=["A"]).missing == ("B",)


def test_an_asset_of_no_kind_has_no_missing_blocks_and_names_the_systems_of_its_template(sheet):
    shape = assetshape.shape_of("117", "ItemScene", blocks=[])
    assert shape.kinds == () and shape.missing == () and shape.systems == ("seasons",)
    assert assetshape.shape_of("1800", "Expedition").systems == ("expeditions",)


def test_a_skeleton_starts_from_the_systems_first_template_with_its_kinds_blocks_and_band(sheet):
    skeleton = assetshape.skeleton("117", "seasons")
    assert (skeleton.template, skeleton.kind, skeleton.blocks) == ("Item", "k-plain", ("A", "B"))
    assert skeleton.guid_band in guidbands.SYSTEM_BANDS or skeleton.guid_band == guidbands.OTHER
    assert assetshape.skeleton("1800", "expeditions").guid_band is None  # 1800 has no band table


def test_a_skeleton_of_a_system_without_a_template_or_a_game_without_a_sheet_is_an_error(sheet):
    with pytest.raises(assetshape.CAssetShapeError, match="no template of its own"):
        assetshape.skeleton("117", "empty")
    with pytest.raises(assetshape.CAssetShapeError, match="no system 'nope'"):
        assetshape.skeleton("117", "nope")
    with pytest.raises(assetshape.CAssetShapeError, match="no reference sheet"):
        assetshape.kinds("2070")


@pytest.mark.parametrize("text", ["[]", "{", '{"kind": "x"}'])
def test_a_kind_file_that_is_not_a_pattern_raises_the_sheets_own_error(sheet, text):
    (sheet / "117" / "kinds" / "bad.json").write_text(text, encoding="utf-8", newline="\n")
    with pytest.raises(assetshape.CAssetShapeError):
        assetshape.kinds("117")


def test_a_system_file_that_is_not_a_system_raises_the_sheets_own_error(sheet):
    (sheet / "117" / "systems" / "bad.json").write_text('{"system": "x"}', encoding="utf-8", newline="\n")
    with pytest.raises(assetshape.CAssetShapeError, match="not a system file"):
        assetshape.systems("117")


def test_the_shipped_sheets_read_for_every_game_and_tell_a_warehouse(monkeypatch):
    monkeypatch.undo()
    assetshape.reset()
    for game in assetshape.GAMES:
        assert assetshape.kinds(game) and assetshape.systems(game)
    assert [k.kind for k in assetshape.kinds_of("117", "Warehouse", "Roman 01")] == ["building-warehouse"]
    assetshape.reset()
