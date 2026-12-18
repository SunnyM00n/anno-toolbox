"""``guiold/drawing2070``: the old interface's effect, picture source and sizes for the shared backends, and the page
drawing a dialog through them. Synthetic pictures only."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("numpy")

import numpy as np
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

from annotoolbox.guiold import color2070, drawing2070, placeframe
from annotoolbox.guiold.backgrounds import SItem
from annotoolbox.guiold.view import CAtlases, CStage
from annotoolbox.sources import gametree
from annotoolbox.uicore.drawlist import SPictureRef


@pytest.fixture
def atlases(tmp_path):
    QApplication.instance() or QApplication([])
    picture = QImage(8, 4, QImage.Format.Format_ARGB32)
    picture.fill(QColor(200, 100, 50))
    for y in range(4):
        picture.setPixelColor(0, y, QColor(0, 0, 200))
    picture.save(str(tmp_path / "a.png"))
    return CAtlases(gametree.loose_tree(tmp_path))


def test_the_colour_operation_is_the_shaders_and_nothing_else_changes_a_picture():
    rgba = np.full((2, 2, 4), (200, 100, 50, 255), np.uint8)
    halved = color2070.SPaint(color2070.EShader.ICON, (0.5, 1.0, 1.0))
    shown = drawing2070.EFFECTS.apply(rgba, {placeframe.COLOR_OPERATION: {"paint": halved}})
    assert shown.dtype == np.uint8 and tuple(shown[0, 0]) == (100, 100, 50, 255)
    assert drawing2070.EFFECTS.apply(rgba, {}) is rgba and not drawing2070.EFFECTS.moving({"x": {}})
    assert drawing2070.EFFECTS.apply_linear(rgba, {}).dtype == np.float32


def test_the_pictures_are_the_atlases_whole_or_cut_to_a_names_pixels(atlases):
    pictures = drawing2070.COldPictures(atlases)
    whole = pictures.get(SPictureRef("a.png", placeframe.ORIGIN))
    part = pictures.get(SPictureRef(placeframe.crop_name("a.png", (0, 0, 2, 4)), placeframe.ORIGIN))
    assert whole.rgba.shape == (4, 8, 4) and tuple(whole.rgba[0, 0]) == (0, 0, 200, 255)
    assert part.rgba.shape == (4, 2, 4) and tuple(part.rgba[0, 1]) == (200, 100, 50, 255)
    assert pictures.get(SPictureRef("none.png")) is None and pictures.get(None) is None and pictures.sample("x") is None
    assert pictures.get(SPictureRef("a.png", placeframe.ORIGIN)) is whole  # kept


def test_a_pictures_sizes_are_the_decoded_ones_and_the_games(atlases):
    sizes = drawing2070.geometry_of(atlases)
    assert sizes("a.png") == ((8, 4), (8, 4)) and sizes("none.png") is None


def test_the_stage_draws_a_frame_through_the_shared_backend(atlases):
    stage = CStage(atlases)
    builder = stage.new_frame()
    builder.quads(placeframe.SPlacing(), [SItem("a.png", (0.0, 0.0, 8.0, 4.0), (0.0, 0.0, 8.0, 4.0))])
    image = QImage(8, 4, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0))
    painter = QPainter(image)
    stage._draw_frame(painter, builder.frame())
    painter.end()
    assert image.pixelColor(0, 0).getRgb()[:3] == (0, 0, 200) and image.pixelColor(5, 2).getRgb()[:3] == (200, 100, 50)
    stage.close()


def test_the_kept_pictures_leave_one_at_a_time_the_least_recently_used_first(atlases, monkeypatch):
    monkeypatch.setattr(drawing2070, "KEPT_PICTURES", 2)
    pictures = drawing2070.COldPictures(atlases)
    pictures._m_kept = type(pictures._m_kept)(2)
    names = [placeframe.crop_name("a.png", (x, 0, 1, 4)) for x in range(3)]
    first = pictures.get(SPictureRef(names[0]))
    pictures.get(SPictureRef(names[1]))
    assert pictures.get(SPictureRef(names[0])) is first  # used again: now the newest
    pictures.get(SPictureRef(names[2]))
    assert names[1] not in pictures._m_kept and names[0] in pictures._m_kept and len(pictures._m_kept) == 2


def test_a_whole_picture_is_a_view_of_the_decoded_atlas_not_a_copy_of_it(atlases):
    whole = drawing2070.COldPictures(atlases).get(SPictureRef("a.png", placeframe.ORIGIN))
    assert (
        not whole.rgba.flags.owndata and whole.rgba.flags.c_contiguous and tuple(whole.rgba[0, 0]) == (0, 0, 200, 255)
    )


def test_the_old_engines_shaded_pictures_have_a_cache_of_their_own(atlases):
    from annotoolbox.uiedit import canvas

    picture = drawing2070.COldPictures(atlases).get(SPictureRef("a.png", placeframe.ORIGIN))
    paint = color2070.SPaint(color2070.EShader.ICON, (0.5, 1.0, 1.0))
    effects = {placeframe.COLOR_OPERATION: {"paint": paint}}
    before = len(canvas._g_effected)
    made = canvas.with_effects(picture, effects, drawing2070.EFFECTS)
    assert canvas.with_effects(picture, effects, drawing2070.EFFECTS) is made
    assert len(drawing2070.EFFECTS.cache) >= 1 and len(canvas._g_effected) == before  # not the Phoenix engine's cache
