"""Rule G10 (mod/modlintbands.py): an asset a mod adds lies outside the GUID band of its system."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from annotoolbox.gamedata import systemlist
from annotoolbox.mod import guidbands, modlint, modlintbands
from annotoolbox.mod.guidrange import SBand, SBandTable

FIRST, LAST = 2_000_000_000, 2_000_099_999


@pytest.fixture(autouse=True)
def systems(tmp_path, monkeypatch):
    rows = [
        {"system": "seasons", "area": "seasons", "summary": "", "templates": [{"template": "Season", "assets": 1}],
         "scenes": [], "kinds": [], "tags": [], "lua_classes": 0, "doc": None}
    ]  # fmt: skip
    path = tmp_path / "systems.json"
    path.write_text(json.dumps({"systems": rows}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(systemlist, "DATA", path)
    systemlist.reset()
    yield
    systemlist.reset()


def mod_with(tmp_path: Path, assets: list[tuple[str, int]], is_adding: bool = True) -> Path:
    mod = tmp_path / "my-mod"
    mod.mkdir()
    body = "".join(
        f"<Asset><Template>{template}</Template><Values><Standard><GUID>{guid}</GUID></Standard></Values></Asset>"
        for template, guid in assets
    )
    op = f'<ModOp Type="{"add" if is_adding else "replace"}" GUID="1">{body}</ModOp>'
    (mod / "a.xml").write_text(f"<ModOps>{op}</ModOps>", encoding="utf-8", newline="\n")
    return mod


def test_an_asset_in_the_band_of_another_system_is_advice_and_one_in_its_own_band_is_not(tmp_path):
    table = guidbands.project_bands(FIRST, LAST)
    mod = mod_with(tmp_path, [("Season", table.band("seasons").first), ("Season", table.band("items").first)])
    found = modlintbands.lint_bands(mod, [table])
    assert [f.code for f in found] == ["G10"] and found[0].where == "a.xml" and found[0].level == "warning"
    assert "1 asset(s) outside their GUID band" in found[0].message and "band items, not seasons" in found[0].message


def test_an_asset_of_an_unlisted_template_or_outside_the_range_is_not_advised_on(tmp_path):
    table = guidbands.project_bands(FIRST, LAST)
    mod = mod_with(tmp_path, [("Unknown", table.band("items").first), ("Season", 5)])
    assert modlintbands.lint_bands(mod, [table]) == []


def test_a_table_registered_by_a_mod_is_held_tighter_an_asset_in_its_range_but_in_no_band(tmp_path):
    table = SBandTable(1000, 1999, (SBand("part", 1100, 1199),), is_enforced=True)
    mod = mod_with(tmp_path, [("Season", 1150), ("Season", 1500), ("Season", 5000)])
    (finding,) = modlintbands.lint_bands(mod, [table])
    assert "1 asset(s)" in finding.message and "1500 (Season) lies in none of the mod's bands" in finding.message
    assert "fixed" in finding.message


def test_no_tables_or_a_file_that_adds_nothing_gives_no_finding(tmp_path):
    table = guidbands.project_bands(FIRST, LAST)
    mod = mod_with(tmp_path, [("Season", table.band("items").first)], is_adding=False)
    assert modlintbands.lint_bands(mod, [table]) == [] and modlintbands.lint_bands(mod, []) == []


def test_more_assets_than_shown_are_counted(tmp_path):
    table = guidbands.project_bands(FIRST, LAST)
    items = table.band("items").first
    mod = mod_with(tmp_path, [("Season", items + n) for n in range(5)])
    (finding,) = modlintbands.lint_bands(mod, [table])
    assert "5 asset(s)" in finding.message and "and 2 more" in finding.message


def test_a_file_that_is_not_xml_is_left_to_the_lint_itself(tmp_path):
    mod = tmp_path / "m"
    mod.mkdir()
    (mod / "a.xml").write_text("<ModOps><", encoding="utf-8", newline="\n")
    assert modlintbands.lint_bands(mod, [guidbands.project_bands(FIRST, LAST)]) == []


def test_lint_mod_runs_g10_for_the_tables_it_is_given(tmp_path):
    table = guidbands.project_bands(FIRST, LAST)
    mod = mod_with(tmp_path, [("Season", table.band("items").first)])
    (mod / "modinfo.json").write_text(
        json.dumps({"Anno": 8, "ModID": "my-mod", "Version": "1.0.0", "Difficulty": "unchanged"}),
        encoding="utf-8",
        newline="\n",
    )
    assert [f.code for f in modlint.lint_mod(mod, guid_bands=[table]).findings if f.code == "G10"] == ["G10"]
    assert [f for f in modlint.lint_mod(mod).findings if f.code == "G10"] == []
