"""The maths of the handles without a window: the gizmo's lines, the handle or vertex under a point, the ground point."""

from __future__ import annotations

import numpy as np
import pytest

from annotoolbox.objbuild import handlemath


def test_a_move_gizmo_has_three_axes_and_a_plane_and_a_rotate_gizmo_three_closed_rings():
    pivot = np.zeros(3)
    move = handlemath.gizmo_polylines(pivot, "move", 2.0)
    assert sorted(move) == ["axis0", "axis1", "axis2", "plane"]
    assert np.allclose(move["axis1"][1], [0, 2, 0]) and np.allclose(move["plane"][0], move["plane"][-1])
    rotate = handlemath.gizmo_polylines(pivot, "rotate", 2.0)
    assert sorted(rotate) == ["ring0", "ring1", "ring2"] and len(rotate["ring0"]) == handlemath.RING_POINTS + 1
    assert all(np.isclose(np.linalg.norm(point), 2.0) for point in rotate["ring2"])
    assert handlemath.gizmo_polylines(pivot, "scale", 2.0) == {} == handlemath.gizmo_polylines(pivot, "off", 2.0)


def test_the_gizmo_is_a_part_of_the_distance_from_the_eye_to_the_pivot():
    assert handlemath.gizmo_reach((0.0, 0.0, 0.0), np.array([0.0, 10.0, 0.0])) == pytest.approx(1.6)


def test_the_scale_ring_is_a_circle_of_the_rings_radius_about_the_pivots_place():
    ring = handlemath.scale_ring((100.0, 50.0))
    assert len(ring) == handlemath.RING_POINTS + 1 and ring[0] == pytest.approx((170.0, 50.0))
    assert all(np.hypot(x - 100, y - 50) == pytest.approx(handlemath.SCALE_RING) for x, y in ring)


def test_the_distance_to_a_polyline_skips_the_sides_behind_the_eye():
    line = [(0.0, 0.0), (10.0, 0.0), None, (20.0, 20.0)]
    assert handlemath.polyline_distance((5.0, 3.0), line) == pytest.approx(3.0)
    assert handlemath.polyline_distance((5.0, 3.0), [None, (1.0, 1.0)]) == float("inf")
    assert handlemath.polyline_distance((5.0, 3.0), []) == float("inf")


def test_the_nearest_handle_within_the_grab_distance_wins_and_the_plane_counts_inside():
    lines = {
        "axis0": [(0.0, 0.0), (100.0, 0.0)],
        "axis1": [(0.0, 5.0), (0.0, 100.0)],
        "plane": [(20.0, 20.0), (60.0, 20.0), (60.0, 60.0), (20.0, 60.0), (20.0, 20.0)],
    }
    assert handlemath.nearest_handle((50.0, 2.0), lines) == "axis0"
    assert handlemath.nearest_handle((40.0, 40.0), lines) == "plane"  # inside the plane: distance zero
    assert handlemath.nearest_handle((200.0, 200.0), lines) is None
    assert handlemath.nearest_handle((40.0, 40.0), {"plane": [(20.0, 20.0), None, (60.0, 60.0)]}) is None


def test_the_nearest_vertex_is_found_within_the_grab_distance_only():
    points = [(0.0, 0.0), None, (30.0, 0.0)]
    assert handlemath.nearest_vertex((31.0, 1.0), points) == 2
    assert handlemath.nearest_vertex((15.0, 0.0), points) is None and handlemath.nearest_vertex((0.0, 0.0), []) is None


def test_a_ray_down_to_the_ground_meets_it_snapped_or_free_and_a_ray_along_it_misses():
    down = (np.array([1.03, 5.0, 2.51]), np.array([0.0, -1.0, 0.0]))
    free = handlemath.ground_point(down, is_free=True)
    assert free == pytest.approx((1.03, 2.51))
    snapped = handlemath.ground_point(down, is_free=False)
    assert snapped is not None and snapped != free
    assert handlemath.ground_point((np.array([0.0, 5.0, 0.0]), np.array([1.0, 0.0, 0.0])), is_free=True) is None


def test_the_move_plane_is_picked_inside_its_outline_and_not_beside_it():
    square = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)]
    assert handlemath.nearest_handle((50.0, 50.0), {"plane": square}) == "plane"
    assert handlemath.nearest_handle((200.0, 50.0), {"plane": square}) is None
    assert handlemath.nearest_handle((50.0, 50.0), {"plane": [*square[:3], None]}) is None  # a corner behind the eye
