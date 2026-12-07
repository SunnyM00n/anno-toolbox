"""The ``RandomValueGenerator`` component: nothing draws until ``Generate``; the preview shows the declared 0 and only
Play mode draws, seeded and marked."""

from __future__ import annotations

import random

import pytest
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine.components import interactions, lookup
from annotoolbox.uiengine.components import randomvalue as r

UID = 3


def _generator(low=None, high=None, generate=False):
    values = {(UID, r.MIN_VALUE): low, (UID, r.MAX_VALUE): high, (UID, r.GENERATE): generate}
    return hit("Dice", {path: held for path, held in values.items() if held is not None})


def test_the_kind_computes_nothing_so_equal_bounds_do_not_invent_a_value_at_rest():
    assert lookup.KINDS[r.RANDOM_VALUE_GUID].outputs == {}
    assert "nothing draws until Generate" in lookup.PENDING[r.RANDOM_VALUE_GUID]


def test_a_draw_lies_between_the_bounds_in_steps_of_one_ten_millionth():
    generator = random.Random(r.SEED)
    for _ in range(50):
        found = r.draw(_generator(2.0, 5.0), UID, generator)
        assert 2.0 <= found < 5.0 and (found - 2.0) * r.STEPS / 3.0 == pytest.approx(
            round((found - 2.0) * r.STEPS / 3.0)
        )


def test_equal_bounds_give_that_value_and_swapped_ones_are_not_checked():
    generator = random.Random(r.SEED)
    assert r.draw(_generator(2.5, 2.5), UID, generator) == 2.5
    assert 1.0 < r.draw(_generator(3.0, 1.0), UID, generator) <= 3.0  # the same formula: (max, min]


def test_a_bound_that_is_no_number_gives_none_and_a_missing_one_is_the_declared_zero():
    assert r.draw(_generator("1", 2.0), UID, random.Random(0)) is None
    assert 0.0 <= r.draw(_generator(None, 4.0), UID, random.Random(0)) < 4.0


def test_a_fired_generate_in_play_mode_writes_the_value_and_the_event_once_and_says_it_is_its_own(carries):
    carries("Dice", {r.RANDOM_VALUE_GUID: UID})
    frame, session = frame_of(_generator(0.0, 10.0, generate=True)), interactions.SSession()
    out = interactions.fired(None, frame, session, 0.0)
    drawn = {path: held for _, path, held in out.kept}
    assert 0.0 <= drawn[(UID, r.RANDOM_VALUE)] < 10.0 and drawn[(UID, r.ON_GENERATED)] is True
    assert "Dice" in out.note and "seeded" in out.note
    assert not interactions.fired(None, frame, session, 0.1).kept  # a true event fires once
    session.clear()
    again = interactions.fired(None, frame, session, 0.2)
    assert [held for _, path, held in again.kept][0] == drawn[(UID, r.RANDOM_VALUE)]  # a session starts from its seed
