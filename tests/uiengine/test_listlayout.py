"""A grid's items packed by their own sizes and a wheel's items in their ``RadialGroupLayout`` groups, on synthetic
values (docs/ui/117/layout.md "Lists, grids and loaders in the game")."""

from __future__ import annotations

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import scene_instance

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine import listlayout

RADIAL_GROUP = "28ee1403-bdff-479d-be96-fad20734dc60"


def test_a_grid_places_every_element_each_after_the_one_before():
    """2,637 of 2,689 grids hold one child per element; a line's items follow each other by their own widths and the
    next line starts below the line's tallest item (753 of 805 grids)."""
    inputs = {
        listlayout.GRID_COLUMNS: 2,
        listlayout.GRID_ROWS: 1,
        listlayout.GRID_SPACE_X: 4.0,
        listlayout.GRID_SPACE_Y: 2.0,
    }
    sizes = [(10.0, 20.0), (30.0, 5.0), (10.0, 8.0)]
    assert listlayout.grid_offsets(inputs, sizes) == [(0.0, 0.0), (14.0, 0.0), (0.0, 22.0)]


def test_a_horizontal_grid_fills_columns_and_a_static_size_makes_every_item_one_size():
    inputs = {listlayout.GRID_HORIZONTAL: True, listlayout.GRID_ROWS: 2, listlayout.CELL: (5.0, 6.0)}
    assert listlayout.grid_offsets(inputs, [(1.0, 1.0)] * 3) == [(0.0, 0.0), (0.0, 6.0), (5.0, 0.0)]


def test_the_centred_alignment_centres_a_short_last_line():
    """``Alignment`` 1450513303: a short last line starts further in, centred (5 of 5 grids)."""
    inputs = {listlayout.GRID_COLUMNS: 3, listlayout.GRID_ALIGNMENT: listlayout.CENTRED}
    offsets = listlayout.grid_offsets(inputs, [(10.0, 10.0)] * 4)
    assert offsets[3] == (10.0, 10.0)
    assert listlayout.grid_offsets({listlayout.GRID_COLUMNS: 3}, [(10.0, 10.0)] * 4)[3] == (0.0, 10.0)


def test_a_reversed_grid_packs_its_items_from_the_last_one_on():
    """``ReversedOrder``: 36 of 36 reversed grids place the last element first (the construction menu's unit groups:
    the second item at 0, the first after it)."""
    inputs = {listlayout.GRID_HORIZONTAL: True, listlayout.GRID_COLUMNS: 999, listlayout.GRID_ROWS: 1,
              listlayout.GRID_SPACE_X: 4.0, listlayout.REVERSED: True}  # fmt: skip
    assert listlayout.grid_offsets(inputs, [(137.0, 106.0), (617.0, 106.0)]) == [(621.0, 0.0), (0.0, 0.0)]


def test_wrapping_changes_no_place():
    inputs = {listlayout.GRID_COLUMNS: 2, listlayout.WRAPPING: True}
    assert listlayout.grid_offsets(inputs, [(10.0, 10.0)] * 3) == listlayout.grid_offsets(
        {listlayout.GRID_COLUMNS: 2}, [(10.0, 10.0)] * 3
    )


def test_a_grid_makes_its_visible_lines_and_a_vertical_one_of_dynamic_size_one_more():
    """1,150 of 1,152 grid placings: the options' list (1 x 10, dynamic) makes 11 of 22, the tech tree's column (1 x 7,
    fixed) 7 of 14, a horizontal grid its visible lines only."""
    vertical = {listlayout.GRID_COLUMNS: 1, listlayout.GRID_ROWS: 10, listlayout.DYNAMIC_SIZE: True}
    fixed = {**vertical, listlayout.DYNAMIC_SIZE: False}
    assert listlayout.made_count(vertical, 22) == 11
    assert listlayout.made_count(fixed, 22) == 10
    assert listlayout.made_count({**fixed, listlayout.STATIC_VISIBLE: (0, 200)}, 22) == 11
    assert listlayout.made_count({**vertical, listlayout.DISABLE_SCROLLING: True}, 22) == 22
    assert listlayout.made_count({**vertical, listlayout.GRID_HORIZONTAL: True, listlayout.GRID_ROWS: 2}, 41) == 2
    assert listlayout.made_count({listlayout.GRID_COLUMNS: 4}, 9) == 9  # a visible count not given: all [I]
    assert listlayout.made_count(vertical, 4) == 4


def test_a_scrolled_grid_starts_at_its_first_visible_element():
    count, element = listlayout.scrolled({listlayout.FIRST_VISIBLE: 6}, 20, lambda i: f"e{i}")
    assert (count, element(0)) == (14, "e6")
    assert listlayout.scrolled({listlayout.FIRST_VISIBLE: 30}, 20, str)[0] == 1
    assert listlayout.scrolled({}, 20, str)[0] == 20


MINIMAP_GROUPS =[(0, 1, 1, 0.0, 5.0, 0.0), (1, 4, 4, 0.0, 5.0, 0.0), (5, 0, 1, 0.0, 5.0, 0.0), (7, 0, 2, 0.0, 5.0, 0.0),
                  (9, 7, 8, 0.0, 5.0, 0.0)]  # fmt: skip


def test_a_wheels_groups_keep_their_paddings_free():
    """The minimap's wheel (dumps of 2026-11-16 to 23): 18 items in five groups each 5 degrees apart share 335 degrees,
    18.611 each, the gaps after the 1st, 5th, 8th and 10th item."""
    sectors = listlayout.sectors("radial-wheel", {0x3D6EA808: 0.0}, 18, tuple(MINIMAP_GROUPS))
    assert sectors[0][3] == pytest.approx(18.6111, abs=1e-3)
    steps = [round(b[2] - a[2], 2) for a, b in zip(sectors, sectors[1:], strict=False)]
    assert [i for i, step in enumerate(steps) if step > 20] == [0, 4, 7, 9]


def test_a_groups_radius_offset_moves_its_items_out():
    sectors = listlayout.sectors(
        "radial-wheel", {0x3D4CBCB7: 100.0}, 2, ((0, 1, 1, 0.0, 0.0, 10.0), (1, 1, 1, 0.0, 0.0, 0.0))
    )
    assert sectors[0][1] == pytest.approx(-110.0) and sectors[1][1] == pytest.approx(100.0)


def test_a_wheels_groups_are_read_from_its_placing_instance():
    node = scene_instance("0f561333", "radial")
    phoenixedit.set_objects(node, "Components", [
        phoenixedit.component(SCHEMA, RADIAL_GROUP, "Late", 31, VERSIONS),
        phoenixedit.component(SCHEMA, RADIAL_GROUP, "Early", 32, VERSIONS)])  # fmt: skip
    values = {
        (31, listlayout.GROUP_FIELDS[0]): 9,
        (32, listlayout.GROUP_FIELDS[0]): 0,
        (32, listlayout.GROUP_FIELDS[4]): 5.0,
    }
    groups = listlayout.radial_groups(node, values, lambda path: 0)
    assert groups == [(0, 0, 0, 0, 5.0, 0), (9, 0, 0, 0, 0, 0)]
    assert listlayout.radial_groups(scene_instance("0f561333", "plain"), {}, lambda path: 0) == []
