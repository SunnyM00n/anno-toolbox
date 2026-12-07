"""``Zoom``: the wheel steps the scale within its limits and keeps the point under the pointer where it is."""

from __future__ import annotations

import pytest
from tests.uiengine.components.interactionfakes import hit

from annotoolbox.uiengine.components import zoom

UID = 8


def _map(scale=1.0, position=(0.0, 0.0, 0.0), centre=False, target=None):
    held = {
        (UID, zoom.MIN_SCALE): 1.0, (UID, zoom.MAX_SCALE): 3.0, (UID, zoom.STEP): 0.5,
        (UID, zoom.SCALE): (scale, scale, 1.0), (UID, zoom.POSITION): position, (UID, zoom.ORIGIN_CENTRE): centre,
    }  # fmt: skip
    if target is not None:
        held[(UID, zoom.SCALE_TARGET)] = target
    return hit("Map", held, size=(200.0, 100.0))


def test_a_notch_steps_the_scale_and_keeps_the_point_under_the_pointer():
    found = zoom.wheeled(_map(), UID, 1, (0.5, 0.5))
    assert found[zoom.SCALE] == (1.5, 1.5, 1.0)
    # the point (100, 50) of the map stays under the pointer: position = c - (c - p) * 1.5
    assert found[zoom.POSITION] == pytest.approx((-50.0, -25.0, 0.0))


def test_the_scale_stays_within_its_limits():
    assert zoom.wheeled(_map(scale=3.0), UID, 1, (0.5, 0.5)) is None
    assert zoom.wheeled(_map(scale=1.0), UID, -1, (0.5, 0.5)) is None
    assert zoom.wheeled(_map(scale=2.5), UID, 5, (0.5, 0.5))[zoom.SCALE][0] == 3.0


def test_the_origin_at_the_centre_moves_the_pointer_to_it():
    assert zoom.cursor(_map(centre=True), UID, (0.5, 0.5)) == (0.0, 0.0, 0.0)
    assert zoom.cursor(_map(), UID, (0.5, 0.5)) == (100.0, 50.0, 0.0)


def test_the_cycle_event_goes_up_a_step_and_back_to_the_smallest():
    assert zoom.cycled(_map(scale=1.0), UID)[zoom.SCALE][0] == 1.5
    assert zoom.cycled(_map(scale=3.0), UID)[zoom.SCALE][0] == 1.0


def test_the_scale_glides_to_the_target_by_two_a_second_with_the_point_held_under_the_pointer():
    glide = zoom.begin(_map(), UID, zoom.wheeled(_map(), UID, 2, (0.5, 0.5)), (0.5, 0.5))  # to 2.0 about (100, 50)
    values, is_arrived = zoom.step(glide, 1.0, 0.25)  # half a unit in a quarter second
    assert values[zoom.SCALE] == (1.5, 1.5, 1.0) and not is_arrived
    assert values[zoom.POSITION] == pytest.approx((-50.0, -25.0, 0.0))
    values, is_arrived = zoom.step(glide, 1.5, 0.3)  # closer than a step: it snaps to the target
    assert values[zoom.SCALE] == (2.0, 2.0, 1.0) and is_arrived
    assert values[zoom.POSITION] == pytest.approx((-100.0, -50.0, 0.0))


def test_a_notch_during_a_glide_counts_from_the_target_it_is_heading_for():
    assert zoom.wheeled(_map(scale=1.2, target=2.0), UID, 1, (0.5, 0.5))[zoom.SCALE_TARGET] == 2.5
    assert zoom.cycled(_map(scale=1.2, target=3.0), UID)[zoom.SCALE_TARGET] == 1.0


def test_a_map_without_limits_does_not_zoom():
    assert zoom.wheeled(hit("Map", {(UID, zoom.SCALE): (1.0, 1.0, 1.0)}), UID, 1, (0.5, 0.5)) is None
