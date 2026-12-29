"""A project's GUID range cut into one band per Anno 117 system (mod/guidbands.py)."""

from __future__ import annotations

import json

import pytest

from annotoolbox.gamedata import systemlist
from annotoolbox.mod import guidbands
from annotoolbox.mod.guidrange import split_bands


@pytest.fixture
def systems(tmp_path, monkeypatch):
    rows = [
        {"system": name, "area": name, "summary": "", "templates": [{"template": t, "assets": 1}], "scenes": [],
         "kinds": [], "tags": [], "lua_classes": 0, "doc": None}
        for name, t in (("seasons", "Season"), ("festivals", "Festival"), ("faith", "Festival"), ("new-system", "Odd"))
    ]  # fmt: skip
    path = tmp_path / "systems.json"
    path.write_text(json.dumps({"systems": rows}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(systemlist, "DATA", path)
    systemlist.reset()
    yield
    systemlist.reset()


def test_the_band_table_is_pinned_because_its_order_decides_where_the_bands_lie():
    names = guidbands.SYSTEM_BANDS
    assert len(names) == len(set(names)) == 33 and guidbands.OTHER not in names
    assert names[0] == "aqueducts" and names[28] == "islands"  # append at the end only
    assert names.index("seasons") == 23 and names.index("workforce") == 27


def test_every_system_of_the_list_has_a_band():
    assert {row.system for row in systemlist.read()} <= set(guidbands.SYSTEM_BANDS), (
        "a system the list gained needs its name appended to guidbands.SYSTEM_BANDS"
    )


def test_a_project_range_gets_one_equal_band_per_system_then_the_rest_and_is_not_enforced():
    table = guidbands.project_bands(2_000_000_000, 2_000_099_999)
    assert [band.name for band in table.bands] == [*guidbands.SYSTEM_BANDS, guidbands.OTHER]
    assert table.bands[0].first == 2_000_000_000 and table.bands[-1].last == 2_000_099_999
    assert table.bands[1].first - table.bands[0].first == 1562 and not table.is_enforced
    assert table.band(guidbands.OTHER).first == table.bands[-2].last + 1


def test_a_band_stays_where_it_is_when_a_system_is_appended_to_the_table():
    full = split_bands(1000, 99_999, ("a", "b", "c"), slots=64, rest="rest")
    grown = split_bands(1000, 99_999, ("a", "b", "c", "d"), slots=64, rest="rest")
    assert grown[:3] == full[:3] and grown[3].first == full[-1].first and grown[-1].first > full[-1].first


def test_a_range_too_small_for_every_slot_is_an_error():
    with pytest.raises(ValueError, match="too small"):
        guidbands.project_bands(1, 40)


def test_a_template_belongs_in_the_bands_of_the_systems_that_list_it_else_in_none(systems):
    assert guidbands.bands_of_template("Season") == ("seasons",)
    assert guidbands.bands_of_template("Festival") == ("festivals", "faith")
    assert guidbands.bands_of_template("Odd") == ()  # a system without a band of its own is left out
    assert guidbands.bands_of_template("Unknown") == ()


def test_a_new_asset_takes_the_first_band_of_its_template_and_other_without_one(systems):
    assert guidbands.band_for_new("Festival") == "festivals"
    assert guidbands.band_for_new("Unknown") == guidbands.OTHER


def test_a_guid_is_in_its_band_when_it_lies_in_one_of_its_systems_bands(systems):
    table = guidbands.project_bands(2_000_000_000, 2_000_099_999)
    seasons, faith, items = (table.band(name) for name in ("seasons", "faith", "items"))
    assert guidbands.is_in_its_band(table, seasons.first, "Season")
    assert guidbands.is_in_its_band(table, faith.last, "Festival")
    assert not guidbands.is_in_its_band(table, items.first, "Season")


def test_a_guid_outside_the_range_or_of_an_unlisted_template_is_not_judged(systems):
    table = guidbands.project_bands(2_000_000_000, 2_000_099_999)
    assert guidbands.is_in_its_band(table, 5, "Season")
    assert guidbands.is_in_its_band(table, table.band("items").first, "Unknown")
