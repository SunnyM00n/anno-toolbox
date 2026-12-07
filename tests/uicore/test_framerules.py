"""``uicore/framerules``: a text wider than its box and a picture past a screen-sized frame, each finding with the
rectangles it judged; synthetic frames and a measure of 10 a character."""

from __future__ import annotations

import pytest

pytest.importorskip("numpy")

from annotoolbox.uicore import framerules
from annotoolbox.uicore.drawlist import SDrawItem, SFrame, SPictureRef
from annotoolbox.uicore.matrices import translate
from annotoolbox.uicore.textstyle import STextStyle


def measure(text, style, width_px):
    return 10.0 * len(text), 20.0


def test_text_wider_than_its_box_is_found_and_a_wrapping_or_cutting_label_is_not():
    assert framerules.text_overflow(110, 100, is_wrapping=False, cut="")
    assert not framerules.text_overflow(100.5, 100, is_wrapping=False, cut="")
    assert not framerules.text_overflow(300, 100, is_wrapping=True, cut="")
    assert not framerules.text_overflow(300, 100, is_wrapping=False, cut="ellipsis")
    assert not framerules.text_overflow(300, 0, is_wrapping=False, cut="")


def test_a_picture_past_a_screen_sized_frame_is_found_and_a_widgets_glow_is_not():
    screen = (1920.0, 1080.0)
    assert framerules.outside((0, 0, 1990, 100), screen)
    assert framerules.outside((-30, 0, 100, 100), screen)
    assert not framerules.outside((-4, -4, 100, 100), screen)
    assert not framerules.outside((-30, -30, 100, 100), (60.0, 76.0))


def test_a_frame_gives_its_findings_with_what_they_judged():
    style = STextStyle(plane=(50.0, 20.0))
    wide = SDrawItem("text", translate(10, 10), (50.0, 20.0), text="Harbour", style=style)
    made_up = SDrawItem("text", translate(10, 40), (50.0, 20.0), text=framerules.PLACEHOLDER, style=style)
    past = SDrawItem("image", translate(1900, 0), (100.0, 50.0), picture=SPictureRef("pic", "pic"))
    frame = SFrame((1920.0, 1080.0), [wide, made_up, past], notes=["a note"])
    found = framerules.frame_findings(measure, frame)
    assert [finding.check for finding in found] == ["note", "text", "outside"]
    assert found[1].where == ((10.0, 10.0, 60.0, 30.0),) and found[1].signature == ("text", "Harbour", 50)
    assert found[2].signature == ("outside", "pic", 100, 50)
    assert [finding.check for finding in framerules.frame_findings(measure, frame, is_placed=True)] == ["note", "text"]


def test_an_empty_frame_and_an_item_without_a_picture_give_no_signature_name():
    assert framerules.frame_findings(measure, SFrame((1920.0, 1080.0))) == []
    past = SDrawItem("image", translate(1900, 0), (100.0, 50.0))
    (found,) = framerules.frame_findings(measure, SFrame((1920.0, 1080.0), [past]))
    assert found.signature == ("outside", None, 100, 50)
