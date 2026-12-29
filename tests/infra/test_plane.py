from __future__ import annotations

from annotoolbox.infra import plane

SQUARE = [(0, 0), (4, 0), (4, 2), (0, 2)]


def test_the_area_follows_the_loops_direction_and_whole_corners_stay_whole():
    assert plane.signed_area(SQUARE) == 8 and plane.signed_area(SQUARE[::-1]) == -8
    assert (
        plane.area(SQUARE[::-1]) == 8 and plane.twice_area(SQUARE) == 16 and isinstance(plane.twice_area(SQUARE), int)
    )


def test_the_centroid_of_a_polygon_and_of_a_flat_one():
    assert plane.centroid(SQUARE) == (2, 1)
    assert plane.centroid([(0, 0), (2, 0), (4, 0)]) == (2, 0)  # no area: the middle of its box


def test_a_point_is_inside_or_outside_a_polygon_and_the_islands_name_is_the_same_function():
    from annotoolbox.islands import islandgrid

    assert plane.point_in_polygon(1, 1, SQUARE) and not plane.point_in_polygon(5, 1, SQUARE)
    assert islandgrid.point_in_polygon is plane.point_in_polygon


def test_a_closed_list_that_repeats_its_first_point_gives_the_same_answer():
    closed = [*SQUARE, SQUARE[0]]
    assert plane.point_in_polygon(1, 1, closed) and not plane.point_in_polygon(5, 1, closed)


def test_a_point_on_the_border_is_inside_at_the_smallest_x_and_z_and_outside_at_the_largest():
    assert plane.point_in_polygon(0, 1, SQUARE) and plane.point_in_polygon(2, 0, SQUARE)
    assert not plane.point_in_polygon(4, 1, SQUARE) and not plane.point_in_polygon(2, 2, SQUARE)
