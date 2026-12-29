"""The object builder's edits without a window: where a part goes, the edits that put it there, what the handles grab
and what a drawn footprint does."""

from __future__ import annotations

from tests.objbuild.objbuildfakes import HOUSE_CFG as HOUSE
from tests.objbuild.objbuildfakes import objbuild_game as game  # noqa: F401

from annotoolbox.models.cfg import cfgdoc, cfgparts
from annotoolbox.objbuild import objedits
from annotoolbox.objbuild.objdoc import CObjectDoc
from annotoolbox.objbuild.objedits import SRow


def _open(game):  # noqa: F811
    return CObjectDoc.open(game, HOUSE, "anno117")


def test_a_row_of_a_part_has_its_list_as_holder_and_the_part_itself(game):  # noqa: F811
    site = objedits.part_site(_open(game), SRow("cfg", "part", "Models/0"))
    assert site is not None and site.part is not None and site.part.path == "Models/0"
    assert site.holder is site.part.parent and site.section == "Models" and site.part.kind in site.kinds


def test_no_row_no_document_or_a_gone_part_gives_no_site(game):  # noqa: F811
    obj = _open(game)
    assert objedits.part_site(obj, None) is None and objedits.part_site(None, SRow("cfg", "part", "Models/0")) is None
    assert objedits.part_site(obj, SRow("cfg", "part", "Models/9")) is None
    assert objedits.document_of(obj, SRow("zzz", "part", "")) is None


def test_a_part_is_added_after_the_part_and_its_row_is_the_next_one(game):  # noqa: F811
    obj = _open(game)
    site = objedits.part_site(obj, SRow("cfg", "part", "Models/0"))
    node = cfgparts.new_part(site.document, site.part.kind)
    insertion = objedits.insertion(site, node)
    assert insertion.select_path == "Models/1" and len(insertion.edits) == 1
    obj.apply("cfg", *insertion.edits)
    assert obj.document("cfg").find("Models/1") is not None


def test_a_part_added_to_an_empty_list_makes_the_list_first(game):  # noqa: F811
    obj = _open(game)
    site = objedits.part_site(obj, SRow("cfg", "empty", "", "Lights"))
    assert site is not None and site.kinds and not site.is_list_missing
    node = objedits.new_node(site, site.kinds[0])
    assert node is not None
    insertion = objedits.insertion(site, node)
    assert len(insertion.edits) == 2 and insertion.select_path == "Lights/0"
    obj.apply("cfg", *insertion.edits)
    assert obj.document("cfg").find("Lights/0").kind == "LIGHT"


def test_no_kind_makes_no_part(game):  # noqa: F811
    site = objedits.part_site(_open(game), SRow("cfg", "part", "Models/0"))
    assert objedits.new_node(site, "") is None


def test_the_top_part_sits_in_no_list_so_nothing_is_added_next_to_it_but_a_part_in_a_list_is_fine(game):  # noqa: F811
    obj = _open(game)
    top = objedits.part_site(obj, SRow("cfg", "part", ""))
    assert top is not None and top.part is not None and not top.part.section and top.is_list_missing
    inner = objedits.part_site(obj, SRow("cfg", "part", "Models/0/Transformer/0"))
    assert inner is not None and inner.part is not None and not inner.is_list_missing


def test_the_donor_parts_of_a_file_are_listed_by_kind_with_their_paths(game):  # noqa: F811
    obj = _open(game)
    other = cfgdoc.SDoc.read(obj.document("cfg").to_bytes(), HOUSE)
    choices = objedits.donor_parts(other, ("MODEL",))
    assert [choice.path for choice in choices] == ["Models/0"]
    assert objedits.donor_names(choices)[0].startswith("Models/0  ")
    assert objedits.donor_parts(other, ()) == []
    site = objedits.part_site(obj, SRow("cfg", "part", "Models/0"))
    copied = objedits.copied_node(site.document, choices[0])
    assert cfgdoc.kind_of(copied) == "MODEL" and copied is not choices[0].node


def test_the_state_of_an_object_says_what_can_be_undone_and_what_is_read_only(game):  # noqa: F811
    obj = _open(game)
    assert objedits.can_undo_redo(obj) == (False, False) and objedits.stuck_files(obj) == []
    assert objedits.restored_files(obj) == ""
    site = objedits.part_site(obj, SRow("cfg", "part", "Models/0"))
    obj.apply("cfg", *objedits.insertion(site, cfgparts.new_part(site.document, site.part.kind)).edits)
    assert objedits.can_undo_redo(obj) == (True, False)
    obj.m_undo.undo()
    assert objedits.can_undo_redo(obj) == (False, True)


def test_the_handles_grab_a_part_of_the_config_a_polygon_of_the_info_file_and_nothing_else(game):  # noqa: F811
    obj = _open(game)
    area, target = objedits.grab_target(obj, SRow("cfg", "part", "Models/0"))
    assert area is None and target is not None
    area, target = objedits.grab_target(obj, SRow("ifo", "part", "BuildBlocker#0"))
    assert target is None and area is not None and len(area.points()) == 3
    assert objedits.grab_target(obj, SRow("cfg", "list", "Models")) == (None, None)
    assert objedits.grab_target(obj, None) == (None, None) and objedits.grab_target(None, None) == (None, None)


def test_a_drawn_footprint_replaces_the_selected_polygon_or_says_why_not(game):  # noqa: F811
    obj = _open(game)
    area, _target = objedits.grab_target(obj, SRow("ifo", "part", "BuildBlocker#0"))
    square = [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]
    replaced = objedits.finished_footprint(obj, area, square)
    assert replaced.say == "" and replaced.edits
    assert objedits.finished_footprint(obj, None, square).say == "common.object_footprint_select_draw_again"
    assert objedits.finished_footprint(obj, area, square[:2]) == objedits.SFootprint("", None)  # too few points
    assert objedits.finished_footprint(None, None, square) == objedits.SFootprint("", None)


def test_an_object_without_an_info_file_says_so_when_a_footprint_is_drawn(game):  # noqa: F811
    lone = CObjectDoc.open(game, "data/base/lone/lone.cfg", "anno117")
    result = objedits.finished_footprint(lone, None, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)])
    assert result.say == "common.object_no_info_file_draw" and result.edits is None
