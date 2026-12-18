"""``uicore/framepick``: the gestures and hit rules on areas made by hand, with no engine behind them."""

from __future__ import annotations

from annotoolbox.uicore import framepick
from annotoolbox.uicore.drawlist import SClip
from annotoolbox.uicore.framepick import SArea, SAreas, SSelection
from annotoolbox.uicore.matrices import bounds, invert, translate

A, B, C = (("a", None),), (("b", None),), (("c", None),)


def _area(path, kind="image", at=(0.0, 0.0), size=(100.0, 100.0), template=None, **more) -> SArea:
    matrix = translate(*at)
    return SArea(path, "name", kind, template, matrix, size, invert(matrix), bounds(matrix, *size), **more)


def _areas(*made: SArea) -> SAreas:
    return SAreas(tuple(made), {area.path: area for area in made})


def test_a_box_holds_the_points_in_it_and_an_empty_box_none():
    matrix = translate(10.0, 10.0)
    assert framepick.is_inside(matrix, (20.0, 20.0), 15.0, 15.0) and not framepick.is_inside(
        matrix, (20.0, 20.0), 5.0, 15.0
    )
    assert not framepick.is_inside(matrix, (0.0, 20.0), 10.0, 15.0)


def test_a_point_must_be_in_every_mask_and_an_exclusive_mask_lets_everything_pass():
    inside, outside = SClip(translate(0.0, 0.0), (50.0, 50.0)), SClip(translate(60.0, 0.0), (50.0, 50.0))
    exclusive = SClip(translate(60.0, 0.0), (50.0, 50.0), soft={"ExclusiveMask": True})
    assert framepick.in_clips((inside,), 10.0, 10.0) and not framepick.in_clips((inside, outside), 10.0, 10.0)
    assert framepick.in_clips((inside, exclusive), 10.0, 10.0) and framepick.in_clips((), 5.0, 5.0)


def test_the_stack_under_a_point_is_topmost_first_and_skips_what_cannot_be_picked():
    areas = _areas(_area(A), _area(B), _area(C, is_pickable=False))
    assert framepick.under(areas, 50.0, 50.0) == [B, A] and framepick.under(areas, 500.0, 50.0) == []
    assert framepick.under(framepick.EMPTY, 0.0, 0.0) == []


def test_a_mask_over_an_area_cuts_what_a_point_reaches():
    mask = SClip(translate(0.0, 0.0), (20.0, 20.0))
    areas = _areas(_area(A, clips=(mask,)))
    assert framepick.under(areas, 10.0, 10.0) == [A] and framepick.under(areas, 50.0, 50.0) == []


def test_cycling_goes_down_the_stack_and_round_to_the_top():
    stack = [C, (("b", None), ("inner", None)), B, A]  # what lies inside b counts for b at the top level
    assert framepick.candidates(stack, ()) == [C, B, A]
    chosen = framepick.click(stack, SSelection())
    seen = [chosen.path]
    for _turn in range(3):
        chosen = framepick.below(stack, chosen)
        seen.append(chosen.path)
    assert seen == [C, B, A, C]


def test_a_click_on_nothing_selects_nothing_and_the_gestures_on_an_empty_stack_keep_the_level():
    assert framepick.click([], SSelection(A, B)) == SSelection(A, None)
    assert framepick.deepest([], SSelection(A, B)) == SSelection(A, None)
    assert framepick.below([], SSelection()) == SSelection()


def test_entering_needs_an_area_that_places_a_file_and_leaving_goes_up_one_level():
    areas = _areas(_area(A, "container", template="file"), _area(B))
    assert framepick.enter(areas, SSelection((), A)) == SSelection(A, None)
    assert framepick.enter(areas, SSelection((), B)) == SSelection((), B)
    assert framepick.leave(SSelection(A, B)) == SSelection((), A) and framepick.leave(SSelection()) == SSelection()


def test_a_drop_lands_in_the_group_of_the_entered_file_and_in_that_groups_units():
    inside = (("panel", None), ("group", None))
    group = _area(inside, "group", at=(200.0, 100.0), space=translate(200.0, 100.0))
    areas = _areas(group)
    assert framepick.drop_target(areas, [inside], (("panel", None),)) == inside
    assert framepick.drop_target(areas, [inside], ()) is None
    assert framepick.drop_point(areas, inside, 240.0, 120.0) == (40.0, 20.0)
    assert framepick.drop_point(areas, (), 240.0, 220.0, (2.0, 1.0)) == (120.0, 220.0)  # a stretched window
