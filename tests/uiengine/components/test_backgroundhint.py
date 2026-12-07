"""The ``BackgroundController`` component: what a scene asks of its backdrop."""

from __future__ import annotations

from tests.uiengine.components.componentfakes import view_of
from tests.uiengine.components.interactionfakes import hit

from annotoolbox.uiengine.components import backgroundhint as b

DECLARED = {b.DARKEN_POSITION: 0x52C37961, b.DARKEN_INTENSITY: 0x531F5663, b.BLUR_POSITION: 0x52C37961}


def test_a_scene_that_asks_for_a_darkened_blurred_backdrop():
    asked = {b.DARKEN_POSITION: 0x5675499D, b.DARKEN_INTENSITY: 0x5F03B5A8, b.BLUR_POSITION: 0x5FE2A205}
    found = b.hint(view_of("db640228", stored=asked))
    assert found == b.SBackgroundHint("UnderThisScene", 3, "UnderLastScene")
    assert found.asks_for_backdrop


def test_the_declared_values_ask_for_nothing():
    found = b.hint(view_of("db640228", stored=DECLARED))
    assert found == b.SBackgroundHint("Invalid", 0, "Invalid")
    assert not found.asks_for_backdrop


def test_a_placed_widget_asks_with_what_a_binding_wrote_and_otherwise_nothing():
    asked = hit("Scene", {(7, b.DARKEN_POSITION): 0x5675499D, (7, b.DARKEN_INTENSITY): 0x5F324A5B})
    assert b.hint_of(asked, 7) == b.SBackgroundHint("UnderThisScene", 2, "Invalid")
    assert b.hint_of(hit("Scene"), 7) == b.SBackgroundHint("Invalid", 0, "Invalid")  # no instance stores a value
    assert b.hint_of(hit("Scene", {(7, b.BLUR_POSITION): 12345}), 7) is None


def test_the_rating_entry_of_a_level_is_the_one_the_hint_read_it_from():
    assert [b.level_entry(level) for level in range(5)] == [0x531F5663, 0x51792804, 0x5F324A5B, 0x5F03B5A8, 0x5ABE26ED]


def test_a_value_that_is_no_entry_of_the_enum_gives_no_hint():
    assert b.hint(view_of("db640228", stored={**DECLARED, b.DARKEN_INTENSITY: 12345})) is None
    assert b.hint(view_of("db640228")) is None  # nothing declared in the fake
