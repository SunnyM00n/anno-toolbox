"""``uiedit/canvas``: pictures are decoded for the pixels they cover on screen, and a mask without the soft-mask effect
cuts by its picture's shape where it has one. Synthetic pictures only."""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("numpy")

import numpy as np

from annotoolbox.uicore import uvmap
from annotoolbox.uicore.drawlist import SPictureRef
from annotoolbox.uicore.picturedecode import SPicture
from annotoolbox.uiedit import canvas, phoenixdraw
from annotoolbox.uiengine import effects
from annotoolbox.uiengine.layout import SClip, SDrawItem, SFrame

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _disc(side: int = 64) -> SPicture:
    y, x = np.mgrid[:side, :side]
    inside = (x - side / 2 + 0.5) ** 2 + (y - side / 2 + 0.5) ** 2 <= (side / 2) ** 2
    rgba = np.full((side, side, 4), 255, np.uint8)
    rgba[..., 3] = np.where(inside, 255, 0)
    return SPicture(f"disc@{side}", rgba)


class FakePictures:
    """Every mask is a disc, every other picture white; the sizes asked for are kept."""

    def __init__(self) -> None:
        self.m_asked: list = []

    def get(self, ref=None, size_px=(0.0, 0.0)):
        image = ref.origin
        self.m_asked.append((image, tuple(round(value) for value in size_px)))
        if image == "disc":
            return _disc()
        return SPicture("white", np.full((4, 4, 4), 255 if image != "clear" else 0, np.uint8))


def test_a_picture_is_asked_for_the_device_pixels_it_covers():
    matrix = (3.0, 0.0, 0.0, 3.0, 0.0, 0.0)
    assert canvas.drawn_size(matrix, (16.0, 8.0), 2.0) == (96.0, 48.0)
    half = uvmap.uv_map((0.0, 0.0), (0.5, -1.0), 0.0, True, (1.0, 1.0))
    assert canvas.drawn_size(matrix, (16.0, 8.0), 2.0, half) == (192.0, 48.0)  # a cropped half
    pictures = FakePictures()
    item = SDrawItem("image", matrix, (16.0, 16.0), picture=SPictureRef("icon", "icon"))
    canvas.render(SFrame((100.0, 100.0), [item]), pictures, phoenixdraw.DRAWING, zoom=2.0)
    assert ("icon", (96, 96)) in pictures.m_asked


@pytest.mark.parametrize(("mask", "corner_is_drawn"), [("disc", False), ("solid", True), ("clear", True)])
def test_a_hard_mask_cuts_by_its_pictures_shape(mask, corner_is_drawn):
    """The diplomacy portraits' white squares: a circle mask cuts the corners; a solid or an empty one is its quad."""
    clip = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (64.0, 64.0), picture=SPictureRef(mask, mask))
    item = SDrawItem(
        "image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (64.0, 64.0), picture=SPictureRef("icon", "icon"), clips=[clip]
    )
    image = canvas.render(SFrame((64.0, 64.0), [item]), FakePictures(), phoenixdraw.DRAWING, background=(0, 0, 0))
    assert image.pixelColor(32, 32).red() == 255
    assert (image.pixelColor(2, 2).red() == 255) is corner_is_drawn


def test_a_nine_slice_is_asked_for_its_border_at_natural_size_and_has_no_seams():
    """A frame in a box smaller than its asset keeps its border's size, so it needs the asset's texels; and the nine
    parts meet without a smoothed seam."""
    pictures = FakePictures()
    item = SDrawItem(
        "image", (0.25, 0.0, 0.0, 0.25, 0.0, 0.0), (64.0, 64.0), picture=SPictureRef("frame", "frame"), nine=(0.25,) * 4
    )
    canvas.render(SFrame((64.0, 64.0), [item]), pictures, phoenixdraw.DRAWING, zoom=2.0)
    assert ("frame", (128, 128)) in pictures.m_asked
    stretched = SDrawItem(
        "image", (1.37, 0.0, 0.0, 1.37, 0.3, 0.3), (40.0, 40.0), picture=SPictureRef("frame", "frame"), nine=(0.3,) * 4
    )
    image = canvas.render(SFrame((64.0, 64.0), [stretched]), FakePictures(), phoenixdraw.DRAWING, background=(0, 0, 0))
    assert {image.pixelColor(x, 27).red() for x in range(2, 53)} == {255}


def test_a_soft_masked_layer_holds_the_screens_device_pixels():
    from PySide6.QtGui import QColor, QImage, QPainter

    clip = SClip(
        (1.0, 0.0, 0.0, 1.0, 0.0, 0.0),
        (32.0, 32.0),
        picture=SPictureRef("solid", "solid"),
        soft={"AlphaThreshold": 0.0},
    )
    item = SDrawItem(
        "image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (7.0, 32.0), picture=SPictureRef("icon", "icon"), clips=[clip]
    )
    target = QImage(64, 64, QImage.Format.Format_ARGB32_Premultiplied)
    target.setDevicePixelRatio(2.0)
    target.fill(QColor(0, 0, 0))
    painter = QPainter(target)
    canvas.draw(
        SFrame((32.0, 32.0), [item]),
        canvas.CPainterCanvas(painter, phoenixdraw.DRAWING),
        FakePictures(),
        phoenixdraw.DRAWING,
        zoom=2.0,
    )
    painter.end()
    assert [target.pixelColor(x, 20).red() for x in (12, 13, 14)] == [255, 255, 0]  # sharp at the device pixel


def test_a_stretched_mask_picture_is_sampled_smoothly():
    """The object menus' 128-pixel glow stretched to 6000 units: a narrow step over it must be a smooth edge, not
    blocks as wide as a coarse filter's steps."""
    rgba = np.zeros((1, 2, 4), np.uint8)
    rgba[0, 1, 3] = 255
    clip = SClip((400.0, 0.0, 0.0, 400.0, 0.0, 0.0), (2.0, 1.0), soft={"AlphaThreshold": 0.5, "AlphaGradient": 0.5})
    from PySide6.QtGui import QTransform

    cover = canvas._layer_mask(clip, SPicture("ramp", rgba), QTransform(), (800, 1), effects.soft_step)[0]
    middle = cover[300:500]
    assert (np.diff(middle) > 0).all()  # every pixel a step of its own
    assert cover[0] == 0.0 and cover[-1] == 1.0
