"""The view's own GLSL (render/shaders): no look tweak without a source, and the measured values it takes."""

from __future__ import annotations

from annotoolbox.render import measured, shaders


def test_the_own_look_lights_crowns_and_see_through_parts_as_every_part():
    assert "normalize(eye - vWorld) * 0.3" not in shaders.MODEL_FS  # no lean of a crown's normal to the eye
    assert "vec3(0.04)" not in shaders.MODEL_FS  # no lift of the blended parts


def test_the_underwater_light_patterns_take_their_strength_from_the_measured_list():
    assert f"k * {measured.value('caustics_strength')!r} * depth" in shaders.LIGHT
    assert "CAUSTICS_STRENGTH" not in shaders.LIGHT + shaders.MODEL_FS
