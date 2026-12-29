"""The island checked against the game's rules: findings a mapper can act on."""

from types import SimpleNamespace

from tests.islandkit.islandkitfakes import edit_island

from annotoolbox.editor import islandrules
from annotoolbox.infra.i18n import tr, trn
from annotoolbox.islandkit.editsession import CEditSession
from annotoolbox.islands import editmodel, islandchecks
from annotoolbox.islands.islandchecks import CIslandChecks


def messages(rows, level=None):
    return [f.message for f in rows if level is None or f.level == level]


def test_a_plain_island_has_only_its_readout():
    s = CEditSession(edit_island())
    rows = islandrules.check(s, "2070")
    assert [f.level for f in rows] == ["info"]
    assert "grid 16 tiles" in rows[0].message and "Small" in rows[0].message
    assert islandrules.report(rows)[1] == tr("islands.island_follows_games_rules")


def test_a_117_grid_must_be_whole_chunks():
    rows = islandrules.check(CEditSession(edit_island()), "117")
    wanted = tr("islands.grid_tiles_not_multiple_game", size="\0", step=64).split("\0")[1]
    assert any(wanted in m for m in messages(rows, "error"))


def test_objects_off_the_grid_floating_buried_and_stacked():
    s = CEditSession(edit_island())
    s.place({"cfg": "tower.cfg"}, [20.0, 0.7, 3.0])
    s.place({"cfg": "tower.cfg"}, [8.0, 5.0, 8.0])
    s.place({"cfg": "well.cfg"}, [8.0, -4.0, 9.0])
    s.place({"cfg": "hut.cfg"}, [8.0, 0.7, 10.0])
    s.place({"cfg": "hut.cfg"}, [8.01, 0.7, 10.0])
    rows = islandrules.check(s, "2070")
    errors, warnings = messages(rows, "error"), messages(rows, "warning")
    assert any(tr("islands.lies_off_islands_grid_0", name="\0", size="\0").split("\0")[1] in m for m in errors)
    assert any("floats 4.3" in m for m in warnings) and any("buried 4.7" in m for m in warnings)
    assert any(tr("islands.two_copies_stand_other", name="hut") in m for m in warnings)
    assert all(f.place is not None for f in rows if f.level != "info")


def test_two_copies_on_either_side_of_a_bin_edge_are_stacked_too():
    s = CEditSession(edit_island())
    s.place({"cfg": "hut.cfg"}, [8.024, 0.7, 10.0])
    s.place({"cfg": "hut.cfg"}, [8.026, 0.7, 10.0])  # 0.002 apart, but the stacking grid cuts between them
    assert any("two copies of hut" in m for m in messages(islandrules.check(s, "2070"), "warning"))


def test_rivers_paint_and_heights_out_of_range():
    s = CEditSession(edit_island())
    s.m_edits["rivers"]["0"] = {"points": [[4.0, 0.5, 4.0]], "widths": [2.0]}
    s.m_edits["paint"].append({"material": 40, "radius": 2, "strength": 1, "points": [[5, 5]]})
    s.m_corner_deltas[3, 3] = 200.0
    s._redraw(0, 0, s.m_size_tiles, s.m_size_tiles)
    rows = islandrules.check(s, "117")
    errors = messages(rows, "error")
    assert any(tr("islands.river_points_needs_two_least", k=0, n=1) in m for m in errors)
    assert any("material 40" in m for m in errors)
    s.m_edits["paint"].append(
        {"material": "sand", "radius": 2, "strength": 1, "points": [[5, 5]]}
    )  # a hand-edited file
    assert any("material -1" in m for m in messages(islandrules.check(s, "117"), "error"))
    wrap = tr("islands.height_past_units_islands_map", height="\0", limit=128).split("\0")[1]
    assert any(wrap in m for m in errors)
    assert rows[0].level == "error"


def test_an_edit_that_crosses_a_size_class_is_named():
    s = CEditSession(edit_island())
    assert tr(islandrules.size_class(9_000)) == "Small" and tr(islandrules.size_class(9_001)) == "Medium"
    assert tr(islandrules.size_class(10**7)) == "Continental"
    info = islandrules.readout(s)
    assert info["land tiles"] == info["land tiles as opened"] > 0
    assert info["active cells"] >= 1


def test_the_checks_tab_runs_the_rules_of_the_islands_own_game():
    s = CEditSession(edit_island(game="anno1800"))
    assert editmodel.game_of(s.m_island) == "anno1800" and editmodel.game_of(edit_island()) == "anno117"
    assert editmodel.game_of({"mode": "2070"}) == "anno2070"
    assert editmodel.game_of({"game": "anno1404"}, kind="anno2070") == "anno1404"  # the island's own game first
    rows, message = islandrules.RULES.report(islandrules.RULES.run(s, None))
    assert message == trn("islands.errors_warnings", 1, where=trn("common.n_warnings", 0))
    assert rows[0][0].startswith(
        tr("islands.level_message", level=tr("islands.level_error"), message="the grid of 16 tiles")
    )


class _CFileView(CIslandChecks):
    """A view whose checks answer with lines of every kind, and one that fails."""

    def check_one(self):
        return ["OK a member is fine", "FAIL height pages level 2: 3 missing"]

    def check_two(self):
        return ["WARN Levels MinY/MaxY: 4 nodes differ", "INFO displacement: [0..1]", "OK another"]

    def check_three(self):
        raise KeyError("rd3d.data")


def test_the_checks_tab_runs_the_island_files_own_checks_one_by_one(monkeypatch):
    monkeypatch.setattr(islandchecks, "PARTS", ("check_one", "check_two", "check_three"))
    rows = islandrules.check_island_file(SimpleNamespace(m_view=_CFileView()))
    assert [(f.level, f.message.split(":")[0]) for f in rows[:4]] == [
        ("error", "height pages level 2"),
        ("warning", "Levels MinY/MaxY"),
        ("info", "displacement"),
        ("warning", tr("islands.file_check_not_run", name="check_three", error="\0").split(":")[0]),
    ]
    assert "'rd3d.data'" in rows[3].message  # the failed part names its error, the others still ran
    assert rows[-1] == islandrules.SFinding("info", tr("islands.file_checks_passed", n=2))


def test_an_editor_without_an_island_file_view_has_no_file_checks():
    assert islandrules.check_island_file(None) == []
    assert islandrules.check_island_file(SimpleNamespace(m_view=object())) == []


def test_the_rules_check_lists_the_file_checks_and_runs_off_the_thread(monkeypatch):
    monkeypatch.setattr(islandchecks, "PARTS", ("check_one",))
    s = CEditSession(edit_island())
    rows = islandrules.RULES.run(s, SimpleNamespace(m_view=_CFileView()))
    assert any(f.level == "error" and f.message.startswith("height pages level 2") for f in rows)
    assert [f.level for f in rows] == sorted((f.level for f in rows), key=["error", "warning", "info"].index)
    assert islandrules.RULES.background


def test_a_map_has_ids_for_127_islands():
    assert not islandrules.check_map(127)
    assert "128 islands" in islandrules.check_map(128)[0].message
