"""The ``Tutorial`` component: no tutorial step runs in the preview."""

from __future__ import annotations

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine.components import lookup, tutorial


def test_the_fade_is_zero_even_where_an_instance_stores_one():
    assert tutorial.fade_intensity(view_of("62513504")) == 0.0
    assert tutorial.fade_intensity(view_of("62513504", stored={tutorial.FADE_INTENSITY: 1.0})) == 0.0


def test_only_the_fade_is_computed_the_rest_are_inputs_of_the_files_bindings():
    assert set(lookup.KINDS[tutorial.TUTORIAL_GUID].outputs) == {tutorial.FADE_INTENSITY}
