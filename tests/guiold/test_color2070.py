"""2070's interface colour rule: the paint a widget gets and what the shader's methods make of a texel."""

from __future__ import annotations

import colorsys

import pytest

np = pytest.importorskip("numpy")

from annotoolbox.guiold import color2070  # noqa: E402
from annotoolbox.guiold.color2070 import EShader, SPaint  # noqa: E402


def test_the_alpha_is_one_byte_that_wraps_and_is_never_clamped():
    assert color2070.alpha_byte("6") == 250 / 255  # int(6 x 255) is 1530: the low byte
    assert (
        color2070.alpha_byte(1.0) == 1.0 and color2070.alpha_byte("0.5") == 127 / 255 and color2070.alpha_byte(0) == 0.0
    )
    assert all(color2070.alpha_byte(k / 255) == k / 255 for k in range(256))  # a byte survives the round trip
    assert color2070.alpha_byte(None) == 1.0  # nothing stored
    assert color2070.alpha_byte("-1") == 1 / 255  # the low byte of -255: no clamp to 0


def _color(value):
    number = int(value)
    return ((number >> 16) & 255, (number >> 8) & 255, number & 255) if number else None


def _texel(red, green, blue, alpha=1.0):
    return np.array([[red, green, blue, alpha]])


def _shaded(texel, paint) -> list[float]:
    return color2070.shade(texel, paint)[0].tolist()


def test_each_color_operation_picks_its_method_and_color():
    props = {"RGBCOLOR": "16711680", "COLOR": "HSV;120;50;100"}
    red = (1.0, 0.0, 0.0)
    assert color2070.paint_of(_color, props) == SPaint(EShader.ICON, red)
    assert color2070.paint_of(_color, {**props, "COLOROPERATION": "1"}) == SPaint(EShader.COLORISE, red)
    assert color2070.paint_of(_color, {**props, "COLOROPERATION": "2"}) == SPaint(EShader.ADD, red)
    assert color2070.paint_of(_color, {**props, "COLOROPERATION": "3"}) == SPaint(EShader.HSV, (120.0, 0.5, 1.0))


def test_a_black_rgbcolor_multiplies_to_black_and_adds_nothing():
    assert _shaded(_texel(0.5, 0.5, 0.5), color2070.paint_of(_color, {"RGBCOLOR": "0"}))[:3] == [0.0, 0.0, 0.0]
    added = color2070.paint_of(_color, {"RGBCOLOR": "0", "COLOROPERATION": "2"})
    assert added.is_plain and _shaded(_texel(0.5, 0.25, 0.1), added)[:3] == [0.5, 0.25, 0.1]


def test_the_states_hsv_tint_is_combined_with_the_widgets_hue_added_and_the_rest_multiplied():
    props = {"COLOROPERATION": "3", "COLOR": "HSV;300;50;80"}
    paint = color2070.paint_of(_color, props, (200.0, 0.4, 0.5, 0.5), alpha=0.5)
    assert paint.shader is EShader.HSV and paint.alpha == 0.25
    assert paint.color == pytest.approx((140.0, 0.2, 0.4))
    grey = color2070.paint_of(_color, {}, (0.0, 0.0, 1.0, 1.0))  # the greyed state of a widget of operation 0
    assert grey == SPaint(EShader.HSV, (0.0, 0.0, 1.0))


@pytest.mark.parametrize("value", [None, "", "HSV;1;2", "HSV;a;b;c", "123"])
def test_a_color_that_is_not_hsv_leaves_the_picture_as_it_is(value):
    assert color2070.hsv_parts(value) == color2070.IDENTITY_HSV


def test_an_unknown_operation_or_color_multiplies_by_nothing():
    assert color2070.paint_of(lambda _v: None, {"RGBCOLOR": "NoSuchName", "COLOROPERATION": "9"}).is_plain


def test_multiply_colorise_and_add_follow_the_shader():
    texel = _texel(0.2, 0.4, 0.8, 0.5)
    assert _shaded(texel, SPaint(EShader.ICON, (0.5, 1.0, 0.0))) == pytest.approx([0.1, 0.4, 0.0, 0.5])
    grey = (0.2 + 0.4 + 0.8) * 0.33
    assert _shaded(texel, SPaint(EShader.COLORISE, (1.0, 0.5, 0.0))) == pytest.approx([grey, grey / 2, 0.0, 0.5])
    assert _shaded(texel, SPaint(EShader.ADD, (0.5, 0.5, 0.5))) == pytest.approx([0.7, 0.9, 1.0, 0.5])


def test_the_hsv_method_turns_the_hue_scales_saturation_towards_grey_and_brightens_past_one():
    rgb = (0.8, 0.4, 0.2)
    same = _shaded(_texel(*rgb), SPaint(EShader.HSV, (0.0, 1.0, 1.0)))
    assert same[:3] == pytest.approx(list(rgb))
    hue, saturation, value = colorsys.rgb_to_hsv(*rgb)
    turned = _shaded(_texel(*rgb), SPaint(EShader.HSV, (120.0, 1.0, 0.5)))
    assert turned[:3] == pytest.approx(list(colorsys.hsv_to_rgb((hue + 1 / 3) % 1, saturation, value * 0.5)))
    grey = sum(rgb) * 0.333
    assert _shaded(_texel(*rgb), SPaint(EShader.HSV, (0.0, 0.0, 1.0)))[:3] == pytest.approx([grey] * 3)
    brighter = _shaded(_texel(0.2, 0.2, 0.2), SPaint(EShader.HSV, (0.0, 1.0, 1.5)))
    assert brighter[:3] == pytest.approx([0.7] * 3)  # the value kept, plus what the factor passes 1 by


def test_the_vectorised_conversions_agree_with_colorsys():
    colors = np.array([[0.9, 0.1, 0.1], [0.1, 0.9, 0.3], [0.2, 0.3, 0.9], [0.5, 0.5, 0.5], [0.0, 0.0, 0.0]])
    hsv = color2070.rgb_to_hsv(colors)
    assert hsv == pytest.approx(np.array([colorsys.rgb_to_hsv(*row) for row in colors]), abs=1e-9)
    assert color2070.hsv_to_rgb(hsv) == pytest.approx(colors)


def test_a_nearly_transparent_pixel_is_dropped_and_the_blend_is_straight_alpha_in_display_color():
    assert _shaded(_texel(1, 1, 1, 0.5 / 255), SPaint())[3] == 0.0
    out = color2070.blend_over(np.array([[0.0, 0.0, 1.0]]), _texel(1.0, 0.0, 0.0, 0.5))
    assert out[0].tolist() == pytest.approx([0.5, 0.0, 0.5])  # no gamma: halves of the stored values
