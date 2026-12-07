"""The UI's colour rule (uicore/lightspace) and the effects run in linear light (uiengine/effects.apply_linear)."""

import numpy as np
import pytest

from annotoolbox.uicore import lightspace
from annotoolbox.uiengine import effects


def test_pictures_and_tints_are_read_in_linear_light():
    picture = np.array([[[255, 128, 0, 128]]], np.uint8)
    straight = lightspace.straight_linear(picture)
    assert straight[0, 0] == pytest.approx((1.0, 0.2158605, 0.0, 128 / 255), abs=1e-6)
    assert lightspace.premultiplied(straight)[0, 0, 0] == pytest.approx(128 / 255)
    assert lightspace.tint((255, 128, 0)) == pytest.approx((1.0, 0.2158605, 0.0), abs=1e-6)


def test_the_composite_takes_a_half_covered_pixels_alpha_twice():
    ui = np.array([[[0.5, 0.5, 0.5, 0.5]]], np.float32)  # white at half alpha, premultiplied
    scene = np.array([[[0.2, 0.2, 0.2]]], np.float32)
    assert lightspace.compose(ui, scene)[0, 0] == pytest.approx((0.35, 0.35, 0.35))
    assert lightspace.compose(ui)[0, 0] == pytest.approx((0.25, 0.25, 0.25))
    assert lightspace.display(np.array([[[1.0, 0.2158605, 0.0]]]))[0, 0].tolist() == [255, 128, 0]


def test_effects_run_on_the_linear_picture_and_keep_a_blink_above_white():
    picture = np.full((4, 4, 4), 255, np.uint8)
    picture[..., :3] = 128
    darker = effects.apply_linear(picture, {"colorize": {"Brightness": 0.5}})
    assert darker.dtype == np.float32 and darker[0, 0, 0] == pytest.approx(0.2158605 * 0.5, abs=1e-6)
    white = np.full((4, 4, 4), 255, np.uint8)
    assert effects.apply_linear(white, {"blink": {"FadeIntensity": 1.0}}, 0.5)[0, 0, 0] > 1.0
    assert effects.apply(white, {"blink": {"FadeIntensity": 1.0}}, 0.5)[0, 0, 0] == 255  # the display path clips
