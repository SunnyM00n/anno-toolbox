"""A 2070 widget's quads: background, icon, picture box, progress bar and overlay, and the page drawing them."""

from __future__ import annotations

import os

import pytest

pytest.importorskip("numpy")

from annotoolbox.guiold import backgrounds, pictures2070
from annotoolbox.guiold.color2070 import EShader, SPaint
from annotoolbox.guiold.files import SLook, STile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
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


def test_a_disabled_button_without_a_disabled_state_dims_its_icon_and_one_with_it_greys_it():
    plain = pictures2070.widget_pictures(_sources(), _subject(background="", props={"DISABLE": "1"}, icon=ICON))
    assert [item.paint.alpha for item in plain.under] == [pictures2070.DISABLED_ICON_ALPHA]
    ready = {**BUTTON, "Normal+Disabled": _look("Normal+Disabled", 5)}
    own = pictures2070.widget_pictures(_sources(b=ready), _subject(props={"DISABLE": "1"}, icon=ICON))
    assert [item.paint.alpha for item in own.under][-1] == pictures2070.GREYED_ICON_ALPHA
    lacking = pictures2070.widget_pictures(_sources(b=BUTTON), _subject(props={"DISABLE": "1"}, icon=ICON))
    assert [item.paint.alpha for item in lacking.under][-1] == pictures2070.DISABLED_ICON_ALPHA
    enabled = pictures2070.widget_pictures(_sources(), _subject(background="", icon=ICON))
    assert [item.paint.alpha for item in enabled.under] == [1.0]


def test_a_blending_button_draws_the_old_picture_fading_over_the_new():
    items, look = pictures2070.background_items(
        _sources(b=BUTTON), _subject(state="Normal+MouseOver"), previous="Normal", elapsed_ms=75.0
    )
    assert look.name == "Normal+MouseOver"
    assert [(item.source[0], item.paint.alpha) for item in items] == [(1.0, 1.0), (0.0, 0.75)]
    for subject in (_subject(state="Normal+MouseOver", props={"BLEND_BKG": "0"}), _subject(state="Normal+Disabled")):
        items, _ = pictures2070.background_items(_sources(b=BUTTON), subject, previous="Normal", elapsed_ms=75.0)
        assert len(items) == 1  # at once


def test_a_disabled_state_greys_the_icon_whatever_its_picture():
    same = {**BUTTON, "Normal+Disabled": _look("Normal+Disabled", 0)}  # the same tile as "Normal"
    greyed = pictures2070.widget_pictures(_sources(b=same), _subject(props={"DISABLE": "1"}, icon=ICON)).under[-1]
    assert greyed.paint.alpha == pictures2070.GREYED_ICON_ALPHA
    assert greyed.paint.shader == EShader.HSV and greyed.paint.color == (0.0, pictures2070.GREYED_SATURATION, 1.0)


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
    )  # [I] the ware buttons of a screenshot of the game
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


def test_a_round_gauge_draws_no_bar():
    subject = _subject("CIRCULARLYPROGRESSBAR", {"CURRENTVALUE": "50", "MAXVALUE": "100"})
    assert [item.source[0] for item in pictures2070.widget_pictures(_sources(b=GAUGE), subject).under] == [0.0, 2.0]


def test_the_page_draws_the_quads_tinted_mirrored_and_past_the_clip(tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QApplication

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
    painter.setClipRect(QRect(0, 0, 24, 8))
    source = (0.0, 0.0, 8.0, 8.0)
    stage.draw_items(
        painter,
        [
            backgrounds.SItem("a.png", source, (0.0, 0.0, 8.0, 8.0), SPaint(EShader.ICON, (0.5, 1.0, 1.0))),
            backgrounds.SItem("a.png", source, (16.0, 0.0, 8.0, 8.0), is_flipped_x=True),
            backgrounds.SItem("a.png", source, (32.0, 0.0, 8.0, 8.0), is_unclipped=True),
            backgrounds.SItem("none.png", source, (8.0, 0.0, 8.0, 8.0)),
        ],
    )
    painter.end()
    assert image.pixelColor(6, 4).getRgb()[:3] == (100, 100, 50)  # red halved
    assert image.pixelColor(17, 4).getRgb()[:3] == (200, 100, 50)  # mirrored: the right half comes first
    assert image.pixelColor(38, 4).getRgb()[:3] == (200, 100, 50)  # outside the clip
    assert image.pixelColor(10, 4).getRgb()[:3] == (0, 0, 0)
    stage.close()
