"""A picture's part (``uicore/uvmap``): scale and rotation round the centre, the offset in the picture's units, the
address mode past the edge and the nine-slice cut."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("numpy")

import numpy as np

from annotoolbox.uicore import uvmap
from annotoolbox.uicore.drawlist import EBlend
from annotoolbox.uicore.matrices import apply
from annotoolbox.uiengine import layoutrules


def _corners(offset=(0.0, 0.0), scale=(1.0, 1.0), rotation=0.0, is_after=True, size=(128.0, 32.0)):
    return uvmap.uv_map(offset, scale, rotation, is_after, size).corners()


def test_the_offset_is_in_the_pictures_units_and_the_scale_acts_round_its_centre():
    """The governor bar's right mask: half the picture (scale 0.5), a quarter of its 128 units to the right."""
    top_left, _, bottom_right, _ = _corners(offset=(32.0, 0.0), scale=(0.5, 1.0))
    assert top_left == pytest.approx((0.5, 0.0)) and bottom_right == pytest.approx((1.0, 1.0))
    left_mask = _corners(offset=(32.0, 0.0), scale=(-0.5, 1.0))  # the left mask: the same half, mirrored
    assert left_mask[0] == pytest.approx((1.0, 0.0)) and left_mask[2] == pytest.approx((0.5, 1.0))


def test_a_positive_rotation_turns_the_shown_picture_counter_clockwise():
    """The arrow icons: a right-pointing arrow with ``UVRotation`` 90 is the "Up" arrow, so the box's top middle
    shows the picture's right middle."""
    matrix = uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0, True, (1.0, 1.0)).matrix
    assert apply(matrix, 0.5, 0.0) == pytest.approx((1.0, 0.5))
    assert apply(matrix, 0.5, 0.5) == pytest.approx((0.5, 0.5))  # round the centre


def test_a_turned_picture_that_is_not_square_keeps_its_aspect():
    """The turn acts on the picture's pixels: of a 64 x 16 picture turned a quarter, a step of 8 pixels down the box
    is a step of 8 pixels along the picture."""
    matrix = uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0, True, (64.0, 16.0)).matrix
    middle, lower = apply(matrix, 0.5, 0.5), apply(matrix, 0.5, 1.0)  # half the box's height: 8 pixels
    assert (lower[0] - middle[0]) * 64 == pytest.approx(-8.0) and lower[1] == pytest.approx(middle[1])


def test_the_rotation_comes_after_or_before_the_scale():
    after = uvmap.uv_map((0.0, 0.0), (2.0, 1.0), 90.0, True, (1.0, 1.0)).matrix
    before = uvmap.uv_map((0.0, 0.0), (2.0, 1.0), 90.0, False, (1.0, 1.0)).matrix
    assert apply(after, 1.0, 0.5) == pytest.approx((0.5, 1.5))  # the place's x is scaled, then turned
    assert apply(before, 1.0, 0.5) == pytest.approx((0.5, 1.0))  # turned first: it lands on the unscaled axis


@pytest.mark.parametrize(
    ("address", "expected"), [(uvmap.BORDER, [0, 0]), (uvmap.CLAMP, [255, 255]), (uvmap.REPEAT, [255, 40])]
)
def test_past_the_edge_the_address_mode_decides(address, expected):
    rgba = np.zeros((1, 4, 4), np.uint8)
    rgba[..., 3] = 255
    rgba[0, :, 0] = (255, 40, 40, 255)
    u, v = np.array([1.125, 1.375]), np.array([0.5, 0.5])
    got = uvmap.sample(rgba, u, v, address)
    assert [int(value) for value in got[:, 0]] == expected
    assert [int(value) for value in got[:, 3]] == ([0, 0] if address == uvmap.BORDER else [255, 255])


def test_the_drawing_core_names_no_engines_fields_and_the_engine_maps_its_values():
    """117's field names and stored values stay in ``uiengine``; the core's own words are passed in."""
    core = Path(uvmap.__file__).parent
    for name in ("uvmap.py", "gpubatch.py", "drawlist.py"):
        text = (core / name).read_text(encoding="utf-8")
        for field_name in ("UVScale", "UVOffset", "UVRotation", "TextureAddressingMode", "BlendingMode"):
            assert field_name not in text, f"{name}: {field_name}"
    assert [layoutrules.blend_of(value) for value in (None, 0, 2, 3, 4, 9)] == [
        EBlend.NORMAL,
        EBlend.NORMAL,
        EBlend.ADD,
        EBlend.MULTIPLY,
        EBlend.NONE,
        EBlend.NORMAL,
    ]
    assert layoutrules.ADDRESS_MODES == {0: uvmap.BORDER, 1: uvmap.CLAMP, 2: uvmap.REPEAT}


def test_a_nine_slice_cuts_the_part_a_plain_picture_would():
    half = uvmap.uv_map((16.0, 0.0), (0.5, 1.0), 0.0, True, (64.0, 64.0))  # the right half
    quads = uvmap.parts((40.0, 40.0), (1, 0, 0, 1, 0, 0), (0.25, 0.25, 0.25, 0.25), half)
    coordinates = [apply(uv, along, down)[0] for _, uv in quads for along in (0, 1) for down in (0, 1)]
    assert min(coordinates) == pytest.approx(0.5) and max(coordinates) == pytest.approx(1.0)
    assert uvmap.parts((8.0, 4.0), (1, 0, 0, 1, 0, 0), None, half) == [((0.0, 0.0, 8.0, 4.0), half.matrix)]
