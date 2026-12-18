"""A 2070 widget's quads: background, icon, picture box, progress bar and overlay, and the page drawing them."""

from __future__ import annotations

from dataclasses import replace

import pytest

pytest.importorskip("numpy")

from annotoolbox.guiold import backgrounds, pictures2070
from annotoolbox.guiold.color2070 import EShader, SPaint
from annotoolbox.guiold.files import SLook, STile

ICON = STile("icons.png", 3, -1, 16, 16)


def _look(name: str, x: int = 0) -> SLook:
    return SLook(name, 1, 1, (STile("a.png", x, 0, 8, 8, 68, True, True),))


def _sources(**files) -> pictures2070.SPictureSources:
    return pictures2070.SPictureSources(lambda path: files.get(path, {}), lambda value: None)


BUTTON = {name: _look(name, x) for x, name in enumerate(("Normal", "Normal+MouseOver", "Overlay_Normal"))}


def _subject(kind="BUTTON", props=None, background="b", **options) -> pictures2070.SSubject:
    rect = options.pop("rect", (10.0, 20.0, 100.0, 40.0))
    return pictures2070.SSubject(kind, props or {}, background, rect, options.pop("client", rect), **options)


def test_a_widget_gives_its_background_then_its_icon_and_a_buttons_overlay_over_the_text():
    found = pictures2070.widget_pictures(_sources(b=BUTTON), _subject(icon=ICON, state="Normal+MouseOver"))
    assert [item.atlas for item in found.under] == ["a.png", "icons.png"] and found.look.name == "Normal+MouseOver"
    assert found.over == []  # no overlay for the hover state
    rest = pictures2070.widget_pictures(_sources(b=BUTTON), _subject())
    assert [item.source[0] for item in rest.over] == [2.0]
    nothing = pictures2070.widget_pictures(_sources(), _subject(background="", props={}))
    assert (nothing.under, nothing.over, nothing.look) == ([], [], None)


def test_a_disabled_widget_or_ancestor_asks_for_the_disabled_state():
    assert pictures2070.asked_state(_subject(props={"DISABLE": "1"})) == "Normal+Disabled"
    assert pictures2070.asked_state(_subject(is_disabled=True, state="Normal+MouseOver")) == "Normal+Disabled"


@pytest.mark.parametrize("background", ["", "b", "ready"])
def test_every_disabled_widget_draws_its_icon_grey_and_at_most_at_0_4(background):
    ready = {**BUTTON, "Normal+Disabled": replace(_look("Normal+Disabled", 5), icon_tint=(90.0, 0.5, 0.5, 1.0))}
    sources = _sources(b=BUTTON, ready=ready)
    subject = _subject(background=background, props={"DISABLE": "1", "RGBCOLOR": "x"}, icon=ICON)
    red = pictures2070.SPictureSources(sources.looks, lambda _value: (255, 0, 0))
    paint = pictures2070.widget_pictures(red, subject).under[-1].paint
    assert paint == SPaint(EShader.ICON, (1.0, 1.0, 1.0), 0.4)  # the grey of the widget colour's value, no state tint
    faint = replace(subject, alpha=0.25)
    assert pictures2070.widget_pictures(red, faint).under[-1].paint.alpha == 0.25  # capped, not set
    enabled = pictures2070.widget_pictures(red, _subject(background=background, props={"RGBCOLOR": "x"}, icon=ICON))
    assert enabled.under[-1].paint.color == (1.0, 0.0, 0.0)


def test_a_disabled_icon_of_the_hsv_operation_loses_its_saturation_only():
    props = {"COLOROPERATION": "3", "COLOR": "HSV;10;100;50", "DISABLE": "1"}
    (item,) = pictures2070.icon_items(_sources(), _subject(props=props, icon=ICON), None)
    assert item.paint == SPaint(EShader.HSV, (10.0, 0.0, 0.5), 0.4)


def test_a_blending_button_draws_the_old_picture_fading_over_the_new():
    items, look = pictures2070.background_items(
        _sources(b=BUTTON), _subject(state="Normal+MouseOver"), previous="Normal", elapsed_ms=75.0
    )
    assert look.name == "Normal+MouseOver"
    assert [(item.source[0], item.paint.alpha) for item in items] == [(1.0, 1.0), (0.0, 0.75)]
    for subject in (_subject(state="Normal+MouseOver", props={"BLEND_BKG": "0"}), _subject(state="Normal+Disabled")):
        items, _ = pictures2070.background_items(_sources(b=BUTTON), subject, previous="Normal", elapsed_ms=75.0)
        assert len(items) == 1  # at once


def test_a_stretched_icon_fills_the_client_area_less_its_insets_and_another_keeps_its_size_at_them():
    space = {"ICONLEFT": "3", "ICONTOP": "4", "ICONWIDTH": "5", "ICONHEIGHT": "6"}
    stretched = _subject(props={"ICONSTRETCH": "1", "ICONSPACE": space}, client=(0.0, 0.0, 50.0, 40.0), icon=ICON)
    assert pictures2070.icon_rect(stretched, ICON) == (3.0, 4.0, 42.0, 30.0)
    at_the_insets = _subject(props={"ICONSPACE": space}, client=(0.0, 0.0, 50.0, 40.0), icon=ICON)
    assert pictures2070.icon_rect(at_the_insets, ICON) == (
        3.0,
        4.0,
        16.0,
        16.0,
    )  # read from the program
    old_names = _subject(props={"ICONSTRETCH": "1", "ICONSPACE": {"LEFT": "10"}}, client=(0.0, 0.0, 50.0, 40.0))
    assert pictures2070.icon_rect(old_names, ICON) == (10.0, 0.0, 40.0, 40.0)


@pytest.mark.parametrize(("weight", "drawn"), [("1.0", 0.8), ("0.8", 0.84), ("0", 1.0)])
def test_iconscale_says_how_much_of_the_widgets_scale_the_icon_follows(weight, drawn):
    subject = _subject(props={"ICONSCALE": weight}, client=(0.0, 0.0, 16.0, 16.0), scale=(0.8, 0.8))
    width = pictures2070.icon_rect(subject, ICON)[2]
    assert width * 0.8 == pytest.approx(16.0 * drawn)  # as the painter's scale leaves it


def test_iconclip_0_draws_past_the_parent_and_a_widget_without_an_icon_draws_none():
    (item,) = pictures2070.icon_items(_sources(), _subject(props={"ICONCLIP": "0"}, icon=ICON), None)
    assert item.is_unclipped and item.source == (3.0, -1.0, 16.0, 16.0)
    assert not pictures2070.icon_items(_sources(), _subject(icon=ICON), None)[0].is_unclipped
    assert pictures2070.icon_items(_sources(), _subject(), None) == []
    assert pictures2070.icon_items(_sources(), _subject(icon=STile("", 0, 0, 0, 0)), None) == []


def test_the_icon_takes_the_widgets_color_and_the_states_icon_tint():
    look = SLook("Normal", 1, 1, (), icon_tint=(90.0, 0.5, 1.0, 1.0))
    subject = _subject(props={"COLOROPERATION": "3", "COLOR": "HSV;10;100;50"}, icon=ICON)
    (item,) = pictures2070.icon_items(_sources(), subject, look)
    assert item.paint == SPaint(EShader.HSV, (100.0, 0.5, 0.5))


def test_a_picture_box_stretches_its_loose_picture_over_itself():
    subject = _subject("PICTUREBOX", {"PICTURE": "p.jpg"}, background="")
    (item,) = pictures2070.widget_pictures(_sources(), subject, (940.0, 552.0)).under
    assert (item.atlas, item.source, item.target) == ("p.jpg", (0.0, 0.0, 940.0, 552.0), subject.rect)
    assert pictures2070.picture_items(subject, None) == []  # no such file
    assert pictures2070.picture_items(_subject("PICTUREBOX", {}), (1.0, 1.0)) == []


GAUGE = {name: _look(name, x) for x, name in enumerate(pictures2070.GAUGES)}


def test_a_progress_bar_cuts_its_bar_at_the_value_between_trough_and_outline():
    props = {"CURRENTVALUE": "25", "MAXVALUE": "100"}
    items = pictures2070.widget_pictures(_sources(b=GAUGE), _subject("PROGRESSBAR", props)).under
    assert [item.source[0] for item in items] == [0.0, 1.0, 2.0]
    assert items[1].target == (10.0, 20.0, 25.0, 40.0) and items[1].source[2] == 2.0  # cut, not squeezed
    upright = pictures2070.progress_items(
        _sources(b=GAUGE), _subject("PROGRESSBAR", {**props, "PROGRESSBAR_VERTICAL": "1"})
    )
    assert upright[1].target == (10.0, 50.0, 100.0, 10.0)


@pytest.mark.parametrize(("value", "most", "share"), [("50", "100", 0.5), ("200", "100", 1.0), ("5", "0", 0.0),
                                                      ("x", "y", 0.0), ("-3", "10", 0.0)])  # fmt: skip
def test_the_filled_share_stays_between_0_and_1(value, most, share):
    assert pictures2070.progress_share({"CURRENTVALUE": value, "MAXVALUE": most}) == share


def _round(share: int, **angles: str) -> list[backgrounds.SItem]:
    props = {"CURRENTVALUE": str(share), "MAXVALUE": "100", **angles}
    return pictures2070.widget_pictures(_sources(b=GAUGE), _subject("CIRCULARLYPROGRESSBAR", props)).under


def test_a_round_gauge_cuts_its_bar_to_the_sector_between_its_edges():
    trough, bar, outline = _round(25, A1="-90", A2="-90", B1="-90", B2="90")
    assert (trough.wedge, outline.wedge) == (None, None)  # drawn whole
    assert bar.target == (10.0, 20.0, 100.0, 40.0)  # the picture stays in place
    assert bar.wedge == backgrounds.SWedge((60.0, 40.0), -90.0, -45.0)


@pytest.mark.parametrize(
    ("share", "angles", "edges"),
    [
        (25, {}, (90.0, 360.0)),  # the defaults: what is left of a cooldown
        (50, {"A1": "360", "B1": "0", "A2": "0", "B2": "0"}, (0.0, 180.0)),  # the cooldown templates' half ring
        (50, {"A1": "0", "B1": "90", "A2": "180", "B2": "360"}, (45.0, 270.0)),  # each end between its own two
        (150, {"A1": "0", "B1": "0", "A2": "0", "B2": "90"}, (0.0, 135.0)),  # the value is not limited
        (0, {"A1": "120", "A2": "240", "B1": "240", "B2": "240"}, (120.0, 240.0)),  # one share of a wheel
    ],
)
def test_the_edges_of_a_round_gauge_move_with_its_value(share, angles, edges):
    bar = _round(share, **angles)[1]
    assert (bar.wedge.start_deg, bar.wedge.end_deg) == edges


def test_a_round_gauge_no_code_wrote_shows_the_arc_of_its_stored_value():
    stored = {"CURRENTVALUE": "204800", "MAXVALUE": "409600", "A1": "-90", "B1": "-90", "A2": "-90", "B2": "90"}
    items = pictures2070.widget_pictures(_sources(b=GAUGE), _subject("CIRCULARLYPROGRESSBAR", stored)).under
    assert (items[1].wedge.start_deg, items[1].wedge.end_deg) == (-90.0, 0.0)


def test_a_straight_bar_with_a_maximum_below_2_draws_no_fill():
    props = {"CURRENTVALUE": "1", "MAXVALUE": "1"}
    items = pictures2070.progress_items(_sources(b=GAUGE), _subject("PROGRESSBAR", props))
    assert [item.source[0] for item in items] == [0.0, 2.0]


def test_a_round_gauge_draws_nothing_at_no_width_and_the_whole_picture_at_a_full_turn():
    assert [item.source[0] for item in _round(100)] == [0.0, 2.0]  # the edges meet
    assert _round(0)[1].wedge is None  # 0 to 360


def test_the_page_draws_the_quads_tinted_mirrored_and_past_the_clip(tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QApplication

    from annotoolbox.guiold import placeframe
    from annotoolbox.guiold.view import CAtlases, CStage
    from annotoolbox.sources import gametree

    QApplication.instance() or QApplication([])
    picture = QImage(8, 8, QImage.Format.Format_ARGB32)
    picture.fill(QColor(200, 100, 50))
    for y in range(8):
        for x in range(4):
            picture.setPixelColor(x, y, QColor(0, 0, 200))
    picture.save(str(tmp_path / "a.png"))
    stage = CStage(CAtlases(gametree.loose_tree(tmp_path)))
    image = QImage(40, 8, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0))
    painter = QPainter(image)
    source = (0.0, 0.0, 8.0, 8.0)
    builder = stage.new_frame()  # the widget's clip is the frame's: the quad past it is the one that says so
    builder.quads(
        placeframe.SPlacing(clip=(0.0, 0.0, 24.0, 8.0)),
        [
            backgrounds.SItem("a.png", source, (0.0, 0.0, 8.0, 8.0), SPaint(EShader.ICON, (0.5, 1.0, 1.0))),
            backgrounds.SItem("a.png", source, (16.0, 0.0, 8.0, 8.0), is_flipped_x=True),
            backgrounds.SItem("a.png", source, (32.0, 0.0, 8.0, 8.0), is_unclipped=True),
            backgrounds.SItem("none.png", source, (8.0, 0.0, 8.0, 8.0)),
        ],
    )
    stage._draw_frame(painter, builder.frame())
    painter.end()
    assert image.pixelColor(6, 4).getRgb()[:3] == (100, 100, 50)  # red halved
    assert image.pixelColor(17, 4).getRgb()[:3] == (200, 100, 50)  # mirrored: the right half comes first
    assert image.pixelColor(38, 4).getRgb()[:3] == (200, 100, 50)  # outside the clip
    assert image.pixelColor(10, 4).getRgb()[:3] == (0, 0, 0)
    stage.close()


def test_the_page_draws_a_sector_clockwise_from_the_top(tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QApplication

    from annotoolbox.guiold.view import CAtlases, CStage
    from annotoolbox.sources import gametree

    QApplication.instance() or QApplication([])
    picture = QImage(8, 8, QImage.Format.Format_ARGB32)
    picture.fill(QColor(200, 100, 50))
    picture.save(str(tmp_path / "a.png"))
    stage = CStage(CAtlases(gametree.loose_tree(tmp_path)))
    image = QImage(40, 40, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0))
    painter = QPainter(image)
    quarter = backgrounds.SWedge((20.0, 20.0), 0.0, 90.0)  # from the top to the right
    stage.draw_items(painter, [backgrounds.SItem("a.png", (0.0, 0.0, 8.0, 8.0), (0.0, 0.0, 40.0, 40.0), wedge=quarter)])
    painter.end()
    drawn = [image.pixelColor(x, y).red() > 0 for x, y in ((30, 10), (30, 30), (10, 30), (10, 10), (37, 3))]
    assert drawn == [True, False, False, False, True]  # the corner too: the wedge is not cut to a circle
    stage.close()
