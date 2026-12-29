"""What the map editor does to an open map and its project, with no window: the GUIDs of new maps, the three
difficulties, what a save keeps, the question about unkept edits, a growth and a complex copied from another map."""

from __future__ import annotations

import pytest
from tests.mapedit.mapeditfakes import ISLAND, STEM
from tests.mapedit.mapeditfakes import mapedit_game as _game

from annotoolbox.gamedata.maptemplates import KIND_FIXED, KIND_SLOT, KIND_START
from annotoolbox.infra.i18n import tr
from annotoolbox.mapdata import pool
from annotoolbox.mapedit import mapdoc, mapedits, mapmod, projectpart
from annotoolbox.suite.project.project import CProject, SOpened

MAP = STEM + ".a7tinfo"


@pytest.fixture
def doc(tmp_path):
    tree = _game(tmp_path / "game")
    return mapdoc.open_map(tree, "anno117", MAP, pool.CGameMaps.read(tree, "anno117"))


@pytest.fixture
def project(tmp_path):
    return CProject(tmp_path / "p", mod_id="m", game="anno117", guid_range=(100, 200))


def test_a_maps_name_is_its_file_without_folder_and_suffix():
    assert mapedits.map_name(MAP) == "t_01" and mapedits.map_name("a.b/c") == "c"
    assert mapedits.new_map_name(MAP) == "t_01_edited"
    assert mapedits.variants_base("x/t_01_medium.a7tinfo") == "t_01"


def test_new_maps_take_the_highest_free_guids_of_the_range_each_its_own(project):
    got = mapedits.new_guids(project, ["a", "b"])
    assert sorted(got.values(), reverse=True) == [200, 199] and len(set(got.values())) == 2


def test_a_guid_the_range_or_another_map_holds_is_refused_in_words_and_a_good_one_is_kept(project):
    assert mapedits.claim_guids(project, {"a": 99}) != ""
    assert mapedits.claim_guids(project, {"a": 150, "b": 150}) == tr("maps.two_new_maps_cannot_share")
    assert mapedits.claim_guids(project, {"a": 150}) == ""
    assert mapmod.read_guids(project.folder / projectpart.EDITS.edits) == {"a": 150}  # kept: a build names it the same
    assert mapedits.claim_guids(project, {"b": 150}) != ""  # now another map's


def test_the_three_difficulties_are_offered_a_guid_each_and_say_whether_the_game_has_them(doc, project):
    base, guids, siblings = mapedits.variants_offer(doc, project)
    assert base == "t_01" and set(guids) == {"easy", "medium", "hard"} and len(set(guids.values())) == 3
    assert siblings is False  # the synthetic game has the one map only


def test_only_new_difficulties_ask_for_guids(doc, project):
    levels = {"easy": 150, "medium": 151, "hard": 152}
    assert mapedits.new_variant_guids((True, "isles", levels)) == {f"isles_{key}": g for key, g in levels.items()}
    assert mapedits.new_variant_guids((False, "isles", levels)) == {}


def test_a_difficulties_run_makes_the_files_and_then_lists_what_the_checks_found(doc, project):
    levels = {"easy": 150, "medium": 151, "hard": 152}
    run = mapedits.CVariantRun(doc, project, (True, "isles", levels))
    assert run.problems() == []  # nothing is known before the files are made
    files = run.files()
    assert {f"data/mods/m/maps/isles_{key}/isles_{key}.a7tinfo" for key in levels} <= set(files)
    found = run.problems()
    assert isinstance(found, list) and all(isinstance(problem, str) and problem for problem in found)


def test_a_save_keeps_nothing_for_a_map_nobody_touched_and_the_map_once_it_changed(doc):
    choice = mapmod.SChoice()
    assert mapedits.save_files(doc, choice) == {}
    doc.move([1], 8, 8)
    assert MAP in mapedits.save_files(doc, choice)
    assert MAP not in mapedits.save_files(doc, mapmod.SChoice(True, "fresh", 150, "m"))  # as new: the vanilla map stays
    assert doc.undo() and mapedits.save_files(doc, mapmod.SChoice(False)) == {}  # undone: nothing differs any more


def test_a_save_after_undoing_everything_keeps_the_map_files_an_earlier_session_saved(doc, project):
    held = projectpart.EDITS.folder(project, "anno117") / MAP
    held.parent.mkdir(parents=True)
    held.write_bytes(b"saved yesterday")
    opened = SOpened()
    choice = mapmod.SChoice()
    doc.move([1], 8, 8)
    first = mapedits.keep_files(doc, project, lambda: mapedits.save_files(doc, choice), set(), opened)
    assert set(first) >= {MAP} and held.read_bytes() != b"saved yesterday"
    doc.undo()
    again = mapedits.keep_files(doc, project, lambda: mapedits.save_files(doc, choice), set(first), opened)
    assert again == {} and held.read_bytes() == b"saved yesterday"  # not deleted: the project held it before


def test_a_damaged_guid_file_is_refused_not_read_as_empty_and_not_written_over(project):
    folder = project.folder / projectpart.EDITS.edits
    folder.mkdir(parents=True)
    (folder / mapmod.GUIDS).write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError):
        mapmod.read_guids(folder)
    assert mapedits.claim_guids(project, {"a": 150}) != ""
    assert (folder / mapmod.GUIDS).read_text(encoding="utf-8") == "{broken"


def test_a_damaged_asset_edits_file_stops_the_guid_check_instead_of_passing_it(project):
    project.asset_edits.mkdir(parents=True)
    (project.asset_edits / f"{project.game}.json").write_text("[1]", encoding="utf-8")
    with pytest.raises(ValueError):
        mapmod.taken_guids(project)
    assert mapedits.claim_guids(project, {"a": 150}) != ""


def test_a_save_as_a_new_map_keeps_the_files_even_when_nothing_changed(doc):
    files = mapedits.save_files(doc, mapmod.SChoice(True, "fresh", 150, "m"))
    assert "data/mods/m/maps/fresh/fresh.a7tinfo" in files


def test_the_files_are_kept_in_the_project_and_what_an_earlier_keep_made_and_this_one_lacks_goes(doc, project):
    opened = SOpened()
    kept = mapedits.keep_files(doc, project, lambda: {"a/x.a7tinfo": b"1", "a/x.a7t": b"2"}, set(), opened)
    assert set(kept) == {"a/x.a7tinfo", "a/x.a7t"}
    assert set(projectpart.EDITS.saved_files(project, "anno117")) == set(kept)
    mapedits.keep_files(doc, project, lambda: {"a/x.a7tinfo": b"3"}, set(kept), opened)
    assert set(projectpart.EDITS.saved_files(project, "anno117")) == {"a/x.a7tinfo"}
    assert mapedits.kept_slot(doc, project, "k") == ("anno117", str(project), "k")


def test_a_failing_keep_raises_and_leaves_the_project_as_it_was(doc, project):
    def broken() -> dict[str, bytes]:
        raise ValueError("no files")

    with pytest.raises(ValueError, match="no files"):
        mapedits.keep_files(doc, project, broken, set())
    assert set(projectpart.EDITS.saved_files(project, "anno117")) == set()


def test_a_map_written_in_a_folder_is_a_mod_named_for_it_or_for_its_new_name(doc):
    assert mapedits.mod_id_of(doc, mapmod.SChoice()) == "map-t-01"
    assert mapedits.mod_id_of(doc, mapmod.SChoice(True, "fresh", 150, "my-mod")) == "my-mod"


def test_edits_are_unkept_only_when_the_map_has_steps_and_differs_from_the_last_keep(doc):
    assert not mapedits.has_unkept_edits(None, None) and not mapedits.has_unkept_edits(doc, None)
    doc.move([1], 8, 8)
    assert mapedits.has_unkept_edits(doc, None)
    assert not mapedits.has_unkept_edits(doc, doc.render())  # kept as it is
    doc.move([1], 8, 8)
    assert mapedits.has_unkept_edits(doc, doc.render()[:-1] + b"x")


def test_a_growth_finds_the_scripts_that_name_the_map_and_widens_it(doc):
    size = doc.size
    result = mapedits.grow_work(doc, (64, 0, 0, 0), True)
    assert doc.size == (size[0] + 64, size[1]) and result.report is not None


def test_a_growth_with_sides_that_make_no_sense_is_refused(doc):
    with pytest.raises(ValueError):
        mapedits.grow_work(doc, (-8, 0, 0, 0), True)


def test_only_a_slot_stores_a_size_and_only_a_new_file_needs_its_grid_read(doc):
    slot = next(e for e in doc.elements if e.kind == KIND_SLOT)
    fixed = next(e for e in doc.elements if e.kind == KIND_FIXED)
    assert mapedits.element_values(slot, {"x": 8, "size": 2}) == {"x": 8, "size": 2}
    assert mapedits.element_values(fixed, {"x": 8, "size": 2}) == {"x": 8}
    assert mapedits.is_new_island_file(fixed, {"MapFilePath": "other.a7m"})
    assert not mapedits.is_new_island_file(fixed, {"MapFilePath": fixed.MapFilePath, "x": 8})
    assert not mapedits.is_new_island_file(slot, {"MapFilePath": "other.a7m"})


def test_the_mine_slots_belong_to_the_fixed_islands_of_a_template(doc):
    fixed = next(i for i, e in enumerate(doc.elements) if e.kind == KIND_FIXED)
    slot = next(i for i, e in enumerate(doc.elements) if e.kind == KIND_SLOT)
    assert mapedits.has_details(doc, fixed) and not mapedits.has_details(doc, slot)
    assert not mapedits.has_details(doc, None)
    assert mapedits.details_field(doc) == "MineSlotActivation"
    assert mapedits.island_slots_of(doc, doc.elements[fixed]) is not None


def test_a_complex_is_copied_to_the_view_centre_on_the_grid_and_brings_its_island_files(doc, tmp_path):
    other = mapdoc.open_map(doc.m_tree, "anno117", MAP, doc.m_maps)
    fixed = next(i for i, e in enumerate(other.elements) if e.kind == KIND_FIXED)
    start = next(i for i, e in enumerate(other.elements) if e.kind == KIND_START)
    assert mapedits.complex_labels(other, [[fixed]]) == [
        tr("maps.count_islands_x_z", count=1, x=other.elements[fixed].x, z=other.elements[fixed].z)
    ]
    copies = mapedits.complex_copy(doc, other, [fixed, start], (1003.0, 507.0))
    assert min(c.x for c in copies) == 1000 and min(c.z for c in copies) == 504  # the corner on the grid
    assert copies[1].x - copies[0].x == other.elements[start].x - other.elements[fixed].x  # the shape kept
    assert ISLAND in doc.m_extra_files
    assert other.elements[fixed].x != copies[0].x  # copies: the other map is left as it was
