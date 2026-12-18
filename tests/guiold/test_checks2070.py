"""``guiold/checks2070`` and ``uicore/boxcompare``: the shared checks and the pixel comparison over a placed old
dialog's draw list. Synthetic frames."""

from __future__ import annotations

import pytest

pytest.importorskip("numpy")

import numpy as np

from annotoolbox.guiold import checks2070
from annotoolbox.uicore import boxcompare, pixelcompare
from annotoolbox.uicore.drawlist import SClip, SDrawItem, SFrame, SPictureRef
from annotoolbox.uicore.matrices import translate


def test_a_text_wider_than_its_box_is_noted_unless_it_wraps_or_is_cut_with_dots():
    assert "is 120 wide in a box of 100" in checks2070.overflow_note("A long label", 120.0, 100.0, False, False)
    assert checks2070.overflow_note("A long label", 120.0, 100.0, True, False) is None
    assert checks2070.overflow_note("A long label", 120.0, 100.0, False, True) is None
    assert checks2070.overflow_note("fits", 99.0, 100.0, False, False) is None


def test_the_findings_are_the_notes_and_the_pictures_past_a_screen_sized_frame():
    inside = SDrawItem("image", translate(0.0, 0.0), (100.0, 100.0), picture=SPictureRef("a.png", "old"))
    past = SDrawItem("image", translate(1900.0, 0.0), (100.0, 100.0), picture=SPictureRef("b.png", "old"))
    glyphs = SDrawItem("text", translate(0.0, 0.0), (50.0, 10.0), text="Hello")  # no style: left to the page's notes
    frame = SFrame((1920.0, 1080.0), [inside, past, glyphs], notes=["'Hi' is 9 wide in a box of 4"])
    found = checks2070.findings(frame)
    assert [item.check for item in found] == ["note", "outside"] and "(1900, 0)" in found[1].message


def test_each_widget_that_draws_gets_a_box_where_its_pictures_show_after_their_clips():
    clip = SClip(translate(0.0, 0.0), (30.0, 100.0))
    frame = SFrame((200.0, 100.0), [
        SDrawItem("image", translate(10.0, 10.0), (40.0, 20.0), picture=SPictureRef("a", "old"), clips=[clip], owner=1),
        SDrawItem("fill", translate(0.0, 50.0), (20.0, 10.0), owner=1),
        SDrawItem("image", translate(100.0, 0.0), (10.0, 10.0), owner=2, is_mask=True),
        SDrawItem("image", translate(100.0, 0.0), (10.0, 10.0), alpha=0.0, owner=3),
    ])  # fmt: skip
    boxes = boxcompare.compare_boxes(frame, "dialog", 2.0, lambda owner: f"w{owner}")
    assert boxes == [pixelcompare.SCompareBox("w1", "dialog", (0, 20, 60, 120))]  # the picture cut at 30


def test_a_dialog_is_compared_with_the_picture_it_is_held_against():
    ours = np.zeros((40, 40, 3), np.uint8)
    ours[10:30, 10:30] = (200, 100, 50)
    cover = np.zeros((40, 40), np.float32)
    cover[10:30, 10:30] = 1.0
    box = pixelcompare.SCompareBox("w", "dialog", (10, 10, 30, 30))
    same = pixelcompare.compare(ours, ours.copy(), cover, [box])
    other = ours.copy()
    other[10:30, 10:30] = (20, 20, 20)
    assert same.passed and not pixelcompare.compare(ours, other, cover, [box]).passed
