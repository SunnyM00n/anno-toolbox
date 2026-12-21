"""``propgrid``: no prop is left out, one whose box centre lies off the island's grid is reported, and 2070's own data
errors (an object far off its island or at an absurd height) are told apart (known-issues "Props off the island")."""

from __future__ import annotations

import math
import struct
from types import SimpleNamespace

import pytest

from annotoolbox.formats.filedb import STag
from annotoolbox.islands import propgrid

CFG = "data/anno2070/graphics/landscape/underwater_terrain/underwater_plateau01.cfg"
LEANING = (0.0, math.sin(math.radians(25)), 0.0, math.cos(math.radians(25)))  # x, y, z, w: a lean about y


def _builder(**fields) -> SimpleNamespace:
    inst = STag("Instances", [])
    return SimpleNamespace(rd3d=STag("rd", [STag("PropGrid", [STag("FileNames", []), inst])]), inst=inst, **fields)


def _positions(builder) -> list[tuple[float, float, float]]:
    return [struct.unpack("<3f", prop.find("Position").data) for prop in builder.inst.children]


def test_a_prop_off_the_grid_is_kept_and_reported():
    builder = _builder(size=128, report={})
    items = [
        (CFG, (83.1, 0.0, 46.9), 0.0, 1.0),  # on the grid
        (CFG, (-5.0, 0.0, 47.0), 0.0, 1.0),  # off, kept
        (CFG, (10.0, 0.0, 128.0), 0.0, 1.0),  # on the far edge: no cell inside the grid
    ]
    assert propgrid.append_props(builder, items) == 3
    assert len(_positions(builder)) == 3
    lines = builder.report["props off the grid"]
    assert len(lines) == 2 and "box centre (-5.0, 47.0)" in lines[0]


def test_a_normal_prop_is_untouched_and_reports_nothing():
    builder = _builder(size=128, report={})
    assert propgrid.append_props(builder, [(CFG, (0.0, 0.0, 127.9), 0.0, 1.0)]) == 1
    assert builder.report == {} and _positions(builder) == [pytest.approx((0.0, 0.0, 127.9))]


def test_a_leaning_one_axis_scaled_prop_with_its_box_centre_outside_is_kept_and_reported():
    """The position is on the island; the box, stretched five times along z and turned, is not (a long fall)."""
    builder = _builder(size=128, report={})
    item = (CFG, (4.0, 0.0, 4.0), LEANING, (1.0, 1.0, 5.0))
    centre = (0.0, 0.0, -3.0)
    at = propgrid.box_centre(item[1], item[2], item[3], centre)
    # (0, 0, -3) scaled to (0, 0, -15), turned 50 degrees about y: x = -15 sin 50, z = -15 cos 50
    assert at == pytest.approx((4.0 - 15 * math.sin(math.radians(50)), 0.0, 4.0 - 15 * math.cos(math.radians(50))))
    assert propgrid.append_props(builder, [item], centres=lambda cfg: centre) == 1
    assert len(builder.report["props off the grid"]) == 1 and len(_positions(builder)) == 1
    assert propgrid.off_grid_props(128, [item]) == []  # the position alone is on the grid: only the box shows it


def test_the_box_centre_is_the_cfg_centre_scaled_and_turned():
    at = propgrid.box_centre((10.0, 2.0, 20.0), math.pi / 2, (2.0, 1.0, 3.0), (1.0, 0.0, 0.0))
    assert at == pytest.approx((10.0, 2.0, 18.0), abs=1e-6)  # (2, 0, 0) turned a quarter about y points to -z
    assert propgrid.box_centre((1.0, 2.0, 3.0), 0.7, 1.0) == pytest.approx((1.0, 2.0, 3.0))


def test_a_cfg_centre_is_read_from_the_file_and_a_missing_file_has_none(tmp_path):
    cfg = tmp_path / "a.cfg"
    cfg.write_text("<Center.x>1.5</Center.x><Center.y>-2</Center.y><Center.z>0.25</Center.z>", encoding="utf-8")
    assert propgrid.cfg_centre(cfg) == (1.5, -2.0, 0.25)
    assert propgrid.cfg_centre(tmp_path / "none.cfg") is None
    cfg.write_text("<Center.x>x</Center.x><Center.y>0</Center.y><Center.z>0</Center.z>", encoding="utf-8")
    assert propgrid.cfg_centre(cfg) is None


def test_the_session_cell_is_the_turned_and_placed_box_centre_cut_towards_zero():
    at = (-924.0, 0.0, 47.0)  # an island of 128 tiles, its box centre far to the west
    assert propgrid.session_cell(at, 128, (16, 16), 0, 24) == (-37, 2)  # (-908, 63): column from x, row from z
    assert propgrid.session_cell(at, 128, (16, 16), 1, 24) == (4, -37)  # turned: (128 - 47, -924), placed (97, -908)
    assert propgrid.session_cell(at, 128, (16, 16), 1, 24, row_axis=0) == (-37, 4)
    assert propgrid.turn_in_square(10.0, 20.0, 128.0, 4) == (10.0, 20.0)


def test_a_non_finite_position_is_reported_not_dropped():
    builder = _builder(size=128, report={})
    assert propgrid.append_props(builder, [(CFG, (math.nan, 0.0, 10.0), 0.0, 1.0)]) == 1
    assert builder.report["props off the grid"]


def test_a_builder_without_a_grid_size_checks_nothing():
    builder = _builder()
    assert propgrid.append_props(builder, [(CFG, (-5.0, 0.0, 5.0), 0.0, 1.0)]) == 1
