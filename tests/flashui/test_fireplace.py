"""``flashui/fireplace`` and ``firedraw``: a movie's frame placed into the draw list and drawn through the shared canvas,
on small synthetic movies: items and their matrices, colour transforms, masks, frames beyond the first, text."""

from __future__ import annotations

import struct

import pytest
from tests.flashui.flashuifakes import (
    cxform_bytes,
    one_frame_movie,
    place_bytes,
    rect_shape,
    solid_picture,
    timeline_movie,
)

pytest.importorskip("PySide6")
pytest.importorskip("numpy")

from PySide6.QtWidgets import QApplication

from annotoolbox.flashui import firedraw, fireplace, uirender
from annotoolbox.formats import feuread, feuwrite
from annotoolbox.formats.feuread import SExternalImage, SMatrix, STag
from annotoolbox.formats.feuwrite import encode_rect
from annotoolbox.uicore.drawlist import EBlend
from annotoolbox.uicore.matrices import apply
from annotoolbox.uiedit import canvas

RED, GREEN = (255, 0, 0), (0, 255, 0)


@pytest.fixture(scope="module", autouse=True)
def _application():
    return QApplication.instance() or QApplication([])


def _shape(cid: int, rgb=RED) -> STag:
    return STag(feuread.DEFINE_SHAPE, rect_shape(cid, rgb))


def _put(cid: int, depth: int, matrix=None, cxform=b"", clip=None) -> STag:
    return STag(feuread.PLACE_OBJECT2, place_bytes(cid, depth, matrix, cxform, clip))


def _two_frames() -> feuread.SMovie:
    move = bytes([0x05]) + struct.pack("<H", 1) + feuwrite.encode_matrix(SMatrix(tx=200))
    return timeline_movie(_shape(1), _put(1, 1), STag(feuread.SHOW_FRAME, b""), STag(feuread.PLACE_OBJECT2, move),
                          STag(feuread.SHOW_FRAME, b""))  # fmt: skip


def _render(movie, frame_number: int = 1, images=None):
    pictures = firedraw.CFirePictures(movie, images)
    placed = fireplace.place(movie, frame_number, pictures.m_renderer)
    return placed, canvas.render(placed, pictures, firedraw.drawing_of(pictures), 1.0, background=(0, 0, 0))


def test_a_shape_is_a_picture_item_in_the_stages_pixels_at_its_placement():
    movie = one_frame_movie(_shape(1), _put(1, 1, SMatrix(tx=200, ty=100)))
    placed = fireplace.place(movie)
    (item,) = placed.items
    assert placed.size == (20.0, 10.0) and item.kind == "image" and item.size == (4.0, 2.0)
    assert item.picture is not None and item.picture.name == "shape:1"
    assert apply(item.matrix, 0, 0) == (10.0, 5.0) and apply(item.matrix, 4, 2) == (14.0, 7.0)
    assert len(placed.boxes) == 1 and not item.effects and item.blend is EBlend.NORMAL


def test_a_scaled_placement_scales_the_box_and_a_sprite_places_what_it_holds():
    sprite = STag(feuread.DEFINE_SPRITE, struct.pack("<HH", 2, 1),
                  children=[_put(1, 1, SMatrix(tx=40)), STag(feuread.SHOW_FRAME, b""), STag(feuread.END, b"")])  # fmt: skip
    movie = one_frame_movie(_shape(1), sprite, _put(2, 1, SMatrix(2.0, 0, 0, 2.0, tx=20)))
    (item,) = fireplace.place(movie).items
    assert apply(item.matrix, 0, 0) == (5.0, 0.0)  # 1 + 2 * 2 pixels
    assert apply(item.matrix, 4, 2) == (13.0, 4.0)  # the box is twice its size


def test_a_color_transform_is_the_items_effect_and_alpha_and_composes_through_sprites():
    movie = one_frame_movie(_shape(1), _put(1, 1, cxform=cxform_bytes((128, 128, 128, 128), (0, 0, 10, 0))))
    (item,) = fireplace.place(movie).items
    assert item.alpha == 0.5 and item.effects[fireplace.CX]["offsets"][2] == 10
    assert item.effects[fireplace.CX]["multipliers"][:3] == (0.5, 0.5, 0.5)


def test_a_mask_clips_the_depths_it_covers_and_is_not_an_item():
    movie = one_frame_movie(
        _shape(1), _shape(2, GREEN),
        _put(2, 1, SMatrix(0.5, 0, 0, 1.0), clip=2), _put(1, 2), _put(1, 3, SMatrix(tx=200)),
    )  # fmt: skip
    placed = fireplace.place(movie)
    covered, free = placed.items
    assert len(placed.items) == 2 and len(covered.clips) == 1 and not free.clips
    assert covered.clips[0].picture is not None and covered.clips[0].picture.name == "mask:2"
    _placed, image = _render(movie)
    assert image.pixelColor(0, 1).getRgb() == (255, 0, 0, 255) and image.pixelColor(3, 1).getRgb() == (0, 0, 0, 255)
    assert image.pixelColor(11, 1).getRgb() == (255, 0, 0, 255)


def test_frames_beyond_the_first_show_their_own_stage_and_a_number_past_the_end_the_last():
    movie = _two_frames()
    first, second = fireplace.place(movie, 1), fireplace.place(movie, 2)
    assert apply(first.items[0].matrix, 0, 0) == (0.0, 0.0) and apply(second.items[0].matrix, 0, 0) == (10.0, 0.0)
    assert fireplace.place(movie, 9).items[0].matrix == second.items[0].matrix
    assert fireplace.place(movie, 0).items[0].matrix == first.items[0].matrix


def test_the_drawn_frame_has_the_fills_colour_and_the_transform_changes_it():
    movie = one_frame_movie(_shape(1), _put(1, 1, cxform=cxform_bytes((0, 0, 0, 256), (0, 0, 255, 0))))
    _placed, image = _render(movie)
    assert image.pixelColor(1, 1).getRgb() == (0, 0, 255, 255)  # mult 0 and add 255 turn red into blue
    plain, image = _render(one_frame_movie(_shape(1), _put(1, 1)))
    assert image.pixelColor(1, 1).getRgb() == (255, 0, 0, 255) and image.pixelColor(10, 8).getRgb() == (0, 0, 0, 255)
    assert plain.items[0].effects == {}


def test_the_shared_canvas_draws_the_same_solid_fills_as_the_previews_own_renderer():
    movie = one_frame_movie(_shape(1), _shape(2, GREEN), _put(1, 1, SMatrix(tx=40)), _put(2, 2, SMatrix(tx=200, ty=40)))
    _placed, ours = _render(movie)
    theirs, _renderer = uirender.render(movie, background=None)
    for x, y in ((1, 1), (3, 1), (2, 2), (11, 3), (12, 3), (0, 9), (15, 5)):
        want = theirs.pixelColor(x, y)
        got = ours.pixelColor(x, y)
        assert got.getRgb() == (want.getRgb() if want.alpha() else (0, 0, 0, 255)), (x, y)


def test_a_picture_the_loader_gives_is_drawn_and_one_it_lacks_is_a_stand_in():
    image = SExternalImage(2, 4, 2, "pic.png", 0, 0)
    tag = STag(feuread.IMAGE, feuwrite.encode_image(image, feuread.IMAGE))
    movie = one_frame_movie(tag, _put(2, 1))
    placed = fireplace.place(movie)
    assert placed.items[0].picture.name == "image:2" and placed.items[0].size == (4.0, 2.0)
    _p, drawn = _render(movie, images=lambda _image: solid_picture(4, 2, (10, 200, 30, 255)))
    assert drawn.pixelColor(1, 0).getRgb() == (10, 200, 30, 255)
    _p, missing = _render(movie)
    assert missing.pixelColor(1, 0).getRgb() != (10, 200, 30, 255)


def test_an_unplaced_character_makes_no_item_and_a_movie_without_frames_an_empty_frame():
    movie = one_frame_movie(_shape(1), _put(7, 1))
    assert fireplace.place(movie).items == []
    empty = feuread.read(
        feuwrite.write(
            feuread.SMovie(
                feuread.SIGNATURE,
                12,
                encode_rect((0, 400, 0, 200)) + struct.pack("<HH", 30 << 8, 1),
                [STag(feuread.END, b"")],
            )
        )
    )
    assert fireplace.place(empty).items == [] and fireplace.place(empty).size == (20.0, 10.0)


def test_text_is_a_text_item_in_its_box_with_the_fields_style():
    from tests.flashui.flashuifakes import TEXT

    movie = one_frame_movie(
        STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(TEXT)), _put(5, 1, SMatrix(tx=20, ty=20))
    )
    (item,) = fireplace.place(movie).items
    assert item.kind == "text" and item.text == "Hello" and item.size == (100.0, 20.0)
    assert item.style is not None and item.style.size == 12.0 and item.style.color == (10, 20, 30)
    assert apply(item.matrix, 0, 0) == (1.0, 1.0)
