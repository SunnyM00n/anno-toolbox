"""The three ways to a GUID range (suite/project/guidranges.py): own, publicly declared, typed in; the checks against the
registry, the game's own GUIDs and the user's other projects; the choice kept in the project and the change set."""

from __future__ import annotations

import json
import re

import pytest
from tests.sources.sourcesfakes import asset_game

from annotoolbox.gamedata.assets.assetgame import open_game
from annotoolbox.gamedata.assets.changeset import CChangeSet
from annotoolbox.infra.i18n import tr
from annotoolbox.suite.project import guidranges as gr
from annotoolbox.suite.project import islandguids, project
from annotoolbox.suite.settings import CSettings


def test_the_shipped_data_is_whole():
    for game in ("anno117", "anno1800"):
        info = gr.game_data(game)
        assert info["safe"] == [1_337_471_142, 2_147_483_647] and info["registry"]["url"] and info["claim"]
        rows = gr.published(game)
        assert len(rows) > 50 and all(a <= b for a, b, _w, _k in rows)
        assert {k for *_x, k in rows} <= {"claim", "reserved", "personal"}
    assert gr.public_choice("anno117", gr.PERSONAL_ID).span == (2_001_000_000, 2_001_009_999)
    for runs in gr.data()["vanilla"]["games"].values():
        assert (
            runs["runs"] and all(a <= b for a, b in runs["runs"]) and runs["max"] < gr.game_data("anno117")["safe"][0]
        )


def test_the_old_default_range_belongs_to_a_modder_in_the_registry():
    problems = gr.check("anno117", project.DEFAULT_RANGE)
    assert any("LQ" in p.text for p in problems) and not gr.blocking(problems)


def test_the_public_choices_are_free_in_the_registry_and_of_the_game():
    choices = gr.public_choices("anno117")
    assert choices[0].key == gr.PERSONAL_ID and len(choices) > 5
    for c in choices[1:]:
        assert c.span[1] - c.span[0] + 1 == gr.BLOCK and c.claim_url and "claim" in c.note
        assert not [p for p in gr.check("anno117", c.span) if "registry gives" in p.text or "reserves" in p.text]
        assert not [p for p in gr.check("anno1800", c.span) if "registry gives" in p.text]
    old = gr.public_choices("anno2070")  # no registry: a range above the game's own GUIDs
    assert old and not gr.blocking(gr.check("anno2070", old[0].span))


def test_the_own_range_is_made_once_outside_everything_and_kept_apart_per_project():
    class Fake:
        own_reserve: list = []

    s = Fake()
    reserve = gr.own_reserve(s)
    assert reserve == tuple(s.own_reserve) and reserve[1] - reserve[0] + 1 == gr.RESERVE_SIZE
    assert not gr.check("anno117", reserve) and not gr.check("anno1800", reserve)
    first = gr.own_range(s)
    second = gr.own_range(s, {"a": first})
    assert first[0] == reserve[0] and second[0] == first[1] + 1 and gr.own_reserve(s) == reserve
    used = {str(i): (reserve[0] + i * gr.OWN_SIZE, reserve[0] + (i + 1) * gr.OWN_SIZE - 1) for i in range(10)}
    with pytest.raises(ValueError, match="used up"):
        gr.own_range(s, used)


@pytest.mark.parametrize("held", [["a", "b"], [5, 1], [0, 10], [1.5, 2.5], [True, 9], [1, 2**31]])
def test_a_reserve_the_settings_file_spoils_is_made_anew(held):
    """A settings file edited by hand: the Project window raised when it took a block from such a reserve."""

    class Fake:
        own_reserve: list = held

    s = Fake()
    reserve = gr.own_reserve(s)
    assert s.own_reserve == list(reserve) != held and gr.own_range(s)[0] == reserve[0]


def test_the_free_blocks_reach_the_last_guid_of_the_range():
    assert gr._free_aligned(10, (5, 39), [(20, 21)]) == [(10, 19), (30, 39)]
    assert gr._free_aligned(10, (0, 38), []) == [(0, 9), (10, 19), (20, 29)]  # a block cut by the end is none


def test_a_typed_range_is_checked_against_the_game_the_registry_and_the_other_projects():
    assert gr.blocking(gr.check("anno117", (5_500_000, 5_500_099)))  # inside a cluster of vanilla GUIDs
    assert gr.blocking(gr.check("anno117", (9, 3)))
    low = gr.check("anno117", (3_000_000, 3_000_099))  # free of vanilla GUIDs but outside Ubisoft's safe range
    assert [p.level for p in low] == [gr.WARNING] and tr("common.outside_range_ubisoft_keeps_mods", span="\0").split(
        "\0"
    )[0] in low[0].text
    taken = gr.check("anno117", (1_500_000_000, 1_500_000_100))
    assert any("Serp's Mods" in p.text for p in taken)
    mine = gr.check("anno117", (1_337_530_000, 1_337_530_099), {"other": (1_337_530_050, 1_337_530_060)})
    assert [p.text for p in mine if "your project other" in p.text]
    assert not gr.check("anno117", (1_337_530_000, 1_337_530_099))
    exact = {7, 9}  # the game's exact GUIDs, when the caller has them: a gap inside a measured cluster is fine
    assert not gr.blocking(gr.check("anno117", (5_500_000, 5_500_099), vanilla=exact))


def test_resolve_turns_a_choice_into_numbers():
    class Fake:
        own_reserve: list = []

    s = Fake()
    assert gr.resolve(gr.CUSTOM, "", (4, 5), s, "anno117") == (4, 5)
    assert gr.resolve(gr.PUBLIC, gr.PERSONAL_ID, (0, 0), s, "anno117") == (2_001_000_000, 2_001_009_999)
    assert gr.resolve(gr.OWN, "", (0, 0), s, "anno117") == gr.own_range(s)
    for bad in (("public", "nope"), ("other", "")):
        with pytest.raises(ValueError):
            gr.resolve(bad[0], bad[1], (0, 0), s, "anno117")


def test_the_choice_is_kept_in_the_project_and_older_files_read_as_typed(tmp_path):
    s = CSettings()
    p = project.CProject(tmp_path / "a", mod_id="a")
    p.choose_range(gr.OWN, "", p.guid_range, s)
    p.save()
    again = project.CProject.open(tmp_path / "a")
    assert (again.guid_choice, again.guid_range) == (
        gr.OWN,
        tuple(s.own_reserve[:1]) + (s.own_reserve[0] + 99_999,),
    )
    again.choose_range(gr.PUBLIC, gr.PERSONAL_ID, again.guid_range, s)
    assert again.guid_range == (2_001_000_000, 2_001_009_999) and again.guid_source == gr.PERSONAL_ID
    again.choose_range(gr.CUSTOM, "", (7, 8), s)
    assert again.guid_source == ""
    data = json.loads((tmp_path / "a" / project.FILE).read_text(encoding="utf-8"))
    for key in ("guid_choice", "guid_source"):
        data.pop(key)
    (tmp_path / "a" / project.FILE).write_text(json.dumps(data), encoding="utf-8")
    assert project.CProject.open(tmp_path / "a").guid_choice == gr.CUSTOM
    data["guid_choice"] = "nonsense"
    (tmp_path / "a" / project.FILE).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="choice"):
        project.CProject.open(tmp_path / "a")


def test_a_second_own_range_project_takes_the_next_block_and_sees_the_first(tmp_path):
    s = CSettings()
    first, second = (project.CProject(tmp_path / n, mod_id=n) for n in ("one", "two"))
    first.choose_range(gr.OWN, "", first.guid_range, s)
    first.save()
    project.remember(s, first.folder)
    assert project.other_ranges(s, second.folder, "anno117") == {"one": first.guid_range}
    assert (
        project.other_ranges(s, second.folder, "anno1800") == {}
        and project.other_ranges(s, first.folder, "anno117") == {}
    )
    second.choose_range(gr.OWN, "", second.guid_range, s)
    assert second.guid_range[0] == first.guid_range[1] + 1


def test_a_range_cannot_move_away_from_islands_already_numbered(tmp_path):
    p = project.CProject(tmp_path / "isl", mod_id="isl", guid_range=(1_337_530_000, 1_337_530_999))
    p.save()
    reg = islandguids._CRegistry(1_337_530_000, 1_337_530_999, tmp_path / "isl" / islandguids.FILE)
    reg.get("a.a7m")
    reg.save()
    assert islandguids.held(p.island_guids) == [1_337_530_000]
    p.guid_range = (1_337_540_000, 1_337_540_999)
    with pytest.raises(
        ValueError,
        match=re.escape(
            tr("common.islands_project_numbered_already_lies", guid=1_337_530_000, lo=1_337_540_000, hi=1_337_540_999)
        ),
    ):
        p.save()
    p.guid_range = (1_337_529_000, 1_337_531_000)
    p.save()


def test_the_change_set_keeps_the_choice_and_takes_the_projects(tmp_path):
    c = CChangeSet(
        "anno117", m_guid_range=(1_337_530_000, 1_337_530_099), m_guid_choice=gr.PUBLIC, m_guid_source="free-1337530000"
    )
    again = CChangeSet.from_json(c.to_json())
    assert (again.m_guid_choice, again.m_guid_source, again.m_guid_range) == (
        gr.PUBLIC,
        "free-1337530000",
        c.m_guid_range,
    )
    old = json.loads(c.to_json())
    old.pop("guid_choice")
    old.pop("guid_source")
    assert CChangeSet.from_json(json.dumps(old)).m_guid_choice == gr.CUSTOM
    p = project.CProject(tmp_path / "p", mod_id="p", guid_range=(1, 5))
    p.choose_range(gr.PUBLIC, gr.PERSONAL_ID, (0, 0), CSettings())
    p.save()
    made = CChangeSet.for_project("anno117", project.CProject.open(p.folder))
    assert (made.m_guid_choice, made.m_guid_range) == (gr.PUBLIC, (2_001_000_000, 2_001_009_999))
    s = CSettings()
    legacy = CChangeSet.for_project("anno117", project.CProject.open(tmp_path / "workspace"), s)
    assert legacy.m_guid_choice == gr.OWN and legacy.m_guid_range[0] == s.own_reserve[0]
    assert (
        CChangeSet.for_project("anno117", project.CProject.open(tmp_path / "workspace")).m_guid_range
        == project.DEFAULT_RANGE
    )


def test_the_document_sets_the_range_as_one_undoable_step(tmp_path):
    doc = open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache").document()
    before = (doc.m_changes.m_guid_range, doc.m_changes.m_guid_choice)
    doc.set_guid_range((1_337_530_000, 1_337_530_099), gr.PUBLIC, "free-1337530000")
    assert (
        doc.dirty
        and doc.m_changes.m_guid_range == (1_337_530_000, 1_337_530_099)
        and doc.m_changes.m_guid_choice == gr.PUBLIC
    )
    new = doc.new_asset("", "Thing", copy_of=1001)
    assert 1_337_530_000 <= new <= 1_337_530_099
    doc.m_undo.undo()
    doc.m_undo.undo()
    assert (doc.m_changes.m_guid_range, doc.m_changes.m_guid_choice) == before


def test_the_dialog_offers_the_three_ways_and_stops_the_game_s_own_numbers(qt):
    pytest.importorskip("PySide6")

    from annotoolbox.suite.project import guidrangedialog as gd

    app = qt
    s = CSettings()
    dialog = gd.CGuidRangeDialog(None, "anno117", s, {}, gd.SSelection(gr.OWN, "", (0, 0)))
    ok = dialog.m_buttons.button(dialog.m_buttons.StandardButton.Ok)
    assert dialog.selection().choice == gr.OWN and dialog.selection().span == gr.own_range(s) and ok.isEnabled()
    dialog.m_radios[gr.PUBLIC].setChecked(True)
    assert dialog.selection().span == (2_001_000_000, 2_001_009_999) and "WARNING" in dialog.m_status.text()
    assert "claim" in dialog.m_public_text.text() or dialog.m_choices[0].key == gr.PERSONAL_ID
    dialog.m_public.setCurrentIndex(1)
    assert "claim" in dialog.m_public_text.text() and "github.com/anno-mods/GuidRanges" in dialog.m_public_text.text()
    assert dialog.m_status.text().endswith(tr("common.no_clash_found", span="\0").split("\0")[1])
    dialog.m_radios[gr.CUSTOM].setChecked(True)
    dialog.m_first.setText("5,500,000")
    dialog.m_last.setText("5,500,099")
    assert not ok.isEnabled() and "ERROR" in dialog.m_status.text()
    dialog.m_first.setText("1,500,000,000")
    dialog.m_last.setText("1,500,000,100")
    assert ok.isEnabled() and "Serp's Mods" in dialog.m_status.text()
    dialog.m_first.setText("x")
    assert not ok.isEnabled()
    assert app is not None


def _settings(tmp_path):
    s = CSettings(workspace=str(tmp_path / "ws"))
    s.own_reserve = [2_111_000_000, 2_111_999_999]
    return s


def test_the_workspaces_change_set_and_a_later_project_do_not_get_the_same_own_block(tmp_path):
    from annotoolbox.gamedata.assets.changeset import CChangeSet
    from annotoolbox.suite.project import project as pr

    s = _settings(tmp_path)
    ws = pr.CProject.open(tmp_path / "ws")
    made = CChangeSet.for_project("anno117", ws, s)
    made.save(ws.asset_edits / "anno117.json")
    p = pr.CProject(tmp_path / "proj", mod_id="proj")
    p.choose_range(gr.OWN, "", (0, 0), s)
    assert p.guid_range[0] > made.m_guid_range[1] or p.guid_range[1] < made.m_guid_range[0]
    # and the other way round: a project first, then the workspace's change set
    p.save()
    pr.remember(s, p.folder)
    again = CChangeSet.for_project("anno117", ws, s)
    assert again.m_guid_range[0] > p.guid_range[1] or again.m_guid_range[1] < p.guid_range[0]


def test_two_known_projects_with_one_folder_name_both_count(tmp_path):
    from annotoolbox.suite.project import project as pr

    s = _settings(tmp_path)
    for parent, lo in (("a", 2_111_000_000), ("b", 2_111_100_000)):
        pr.CProject(tmp_path / parent / "mod", mod_id="mod", guid_range=(lo, lo + 99_999)).save()
        pr.remember(s, tmp_path / parent / "mod")
    others = pr.other_ranges(s, tmp_path / "c" / "mod", "anno117")
    assert sorted(others.values()) == [(2_111_000_000, 2_111_099_999), (2_111_100_000, 2_111_199_999)]


def test_a_change_set_with_an_unknown_guid_choice_reads_as_custom_and_keeps_its_numbers():
    from annotoolbox.gamedata.assets.changeset import CChangeSet

    got = CChangeSet.from_json('{"game": "anno117", "guid_choice": "foo", "guid_range": [5, 9]}')
    assert got.m_guid_choice == gr.CUSTOM and got.m_guid_range == (5, 9)


def test_a_projects_range_is_cut_into_bands_and_an_asset_in_another_systems_band_is_advice(monkeypatch, tmp_path):
    from annotoolbox.gamedata import systemlist

    row = {"system": "seasons", "area": "seasons", "summary": "", "templates": [{"template": "Season", "assets": 1}],
           "scenes": [], "kinds": [], "tags": [], "lua_classes": 0, "doc": None}  # fmt: skip
    path = tmp_path / "systems.json"
    path.write_text(json.dumps({"systems": [row]}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(systemlist, "DATA", path)
    systemlist.reset()
    rng = (2_001_000_000, 2_001_099_999)
    table = gr.band_table(rng)
    assert (table.first, table.last) == rng and len(table.bands) == 34 and not table.is_enforced
    assets = [(table.band("seasons").first, "Season"), (table.band("items").first, "Season"), (7, "Season")]
    problems = gr.band_advice(rng, assets)
    systemlist.reset()
    assert [p.level for p in problems] == [gr.WARNING] and gr.blocking(problems) == []
    assert str(table.band("items").first) in problems[0].text and "seasons" in problems[0].text
