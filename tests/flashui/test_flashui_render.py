"""The Flash UI preview's drawing rules on small synthetic movies: colour transforms, masks, blend modes, pictures
the code colours or the game renders, missing pictures and clipped bitmap fills."""

import struct

import pytest
from tests.flashui.flashuifakes import cxform_bytes, image_tag, one_frame_movie, place_bytes, rect_shape, solid_picture

from annotoolbox.formats import feuread
from annotoolbox.formats.feuread import SMatrix, STag
from annotoolbox.formats.feuwrite import encode_matrix

SWATCH = "ExtractedFireFiles\\pngs\\ComponentLibraryAssets\\Textures\\ColorScheme\\color_base_light.png"
ICON = "ExtractedFireFiles\\pngs\\UIAssets\\icon_white.png"
LIVE = "ExtractedFireFiles\\pngs\\rtt_PortraitHome.png"


@pytest.fixture(scope="module")
def qt():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    # a widgets application: a later test in the same worker builds widgets on whatever instance stands
    app = QApplication.instance() or QApplication([])
    from annotoolbox.flashui import uirender

    return uirender, app


def test_a_placement_reads_its_clip_depth_and_blend_mode():
    body = bytes([0x46, 0x02]) + struct.pack("<HH", 3, 9) + encode_matrix(SMatrix()) + struct.pack("<H", 5) + bytes([3])
    p = feuread.read_placement(STag(feuread.PLACE_OBJECT3, body))
    assert (p.depth, p.char_id, p.clip_depth, p.blend) == (3, 9, 5, 3)


def test_a_color_transform_colors_solid_fills_and_composes_through_sprites(qt):
    uirender, _ = qt
    cx = feuread.SColorTransform((0.0, 0.0, 0.0, 1.0), (0, 0, 255, 0))
    movie = one_frame_movie(
        STag(feuread.DEFINE_SHAPE, rect_shape(1, (255, 0, 0))),
        STag(feuread.PLACE_OBJECT2, place_bytes(1, 1, cxform=cxform_bytes((0, 0, 0, 256), (0, 0, 255, 0)))),
    )
    image, _ = uirender.render(movie)
    assert image.pixelColor(1, 1).getRgb() == (0, 0, 255, 255)  # mult 0 and add 255 turn red into blue
    half = feuread.SColorTransform((0.5, 0.5, 0.5, 1.0), (10, 10, 10, 0))
    both = uirender.compose(half, cx)  # the sprite's transform seen through its parent's
    assert both.multipliers[:3] == (0.0, 0.0, 0.0) and both.offsets[:3] == (
        10,
        10,
        10 + 128 - 0,
    )  # 0.5 * 255 + 10 = 138
    assert uirender.tint(half, (200, 100, 0, 255)) == (110, 60, 10, 255)


def test_a_move_keeps_the_color_transform_mask_depth_and_blend_it_was_placed_with(qt):
    uirender, _ = qt
    move = bytes([0x05]) + struct.pack("<H", 1) + encode_matrix(SMatrix(tx=100))  # move + matrix, nothing else
    movie = one_frame_movie(
        STag(feuread.DEFINE_SHAPE, rect_shape(1, (255, 0, 0))),
        STag(feuread.PLACE_OBJECT2, place_bytes(1, 1, cxform=cxform_bytes((0, 0, 0, 256), (0, 0, 255, 0)))),
        STag(feuread.PLACE_OBJECT2, move),
    )
    image, _ = uirender.render(movie)
    assert image.pixelColor(6, 1).getRgb() == (0, 0, 255, 255)  # moved to x 5 and still blue
    old = feuread.read_placement(STag(feuread.PLACE_OBJECT3, bytes([0x46, 0x02]) + struct.pack("<HH", 3, 9)
                                      + encode_matrix(SMatrix()) + struct.pack("<H", 5) + bytes([3])))  # fmt: skip
    after = uirender.moved(old, feuread.read_placement(STag(feuread.PLACE_OBJECT2, move)))
    assert (after.clip_depth, after.blend, after.char_id) == (5, 3, 9)
    assert after.flags & feuread.PLACE_HAS_CLIP_DEPTH and after.flags & feuread.PLACE3_HAS_BLEND


def test_the_alpha_offset_is_added_after_the_multiplier_not_scaled_by_it(qt):
    uirender, _ = qt
    inner = feuread.SColorTransform((1.0, 1.0, 1.0, 0.5), (0, 0, 0, 51))
    both = uirender.compose(uirender.SAME, inner)
    assert both.offsets[3] == pytest.approx(102)  # the painter's 0.5 then makes 51: a * 0.5 + 51
    assert uirender.compose(uirender.SAME, feuread.SColorTransform((1, 1, 1, 0.0), (0, 0, 0, 40))).offsets[3] == 0


def test_a_text_in_a_rotated_placement_is_drawn_rotated(qt):
    uirender, _ = qt
    from PySide6.QtGui import QColor, QImage, QPainter, QTransform
    from tests.flashui.flashuifakes import TEXT

    renderer = uirender.CRenderer(one_frame_movie())
    image = QImage(120, 120, QImage.Format_ARGB32)
    image.fill(QColor(255, 255, 255))
    painter = QPainter(image)
    painter.setTransform(
        QTransform().translate(60, 10).rotate(90).scale(0.05, 0.05)
    )  # twips: the 100 x 20 px box stands
    renderer.draw_text(painter, TEXT)
    painter.end()
    dark = [(x, y) for x in range(120) for y in range(120) if image.pixelColor(x, y).lightness() < 200]
    assert dark and max(y for _, y in dark) - min(y for _, y in dark) > max(x for x, _ in dark) - min(
        x for x, _ in dark
    )


def test_a_picture_beyond_the_size_limit_is_cut_and_said(qt, monkeypatch):
    uirender, _ = qt
    monkeypatch.setattr(uirender, "MAX_PICTURE", 16)
    image, r = uirender.render(one_frame_movie(), scale=2.0)  # 40 x 20 px
    assert image.width() == 16 and any("picture larger than 16" in reason for reason in r.m_unsupported)


def test_a_color_transform_colors_pictures_and_keeps_their_alpha(qt):
    uirender, _ = qt
    from PySide6.QtGui import QColor

    img = solid_picture(2, 1, (200, 100, 50, 128))
    out = uirender.tinted(img, feuread.SColorTransform((0.5, 1.0, 0.0, 1.0), (0, 0, 40, 0)))
    c = QColor(out.pixelColor(0, 0))
    assert (c.red(), c.green(), c.blue(), c.alpha()) == (100, 100, 40, 128)
    assert uirender.tinted(img, uirender.SAME) is img


def test_a_mask_clips_the_depths_it_covers_and_is_not_drawn_itself(qt):
    uirender, _ = qt
    movie = one_frame_movie(
        STag(feuread.DEFINE_SHAPE, rect_shape(1, (255, 0, 0))),
        STag(feuread.DEFINE_SHAPE, rect_shape(2, (0, 255, 0))),
        STag(feuread.PLACE_OBJECT2, place_bytes(2, 1, SMatrix(0.5, 0, 0, 1.0), clip=2)),  # the mask: the left half
        STag(feuread.PLACE_OBJECT2, place_bytes(1, 2)),
        STag(feuread.PLACE_OBJECT2, place_bytes(1, 3, SMatrix(tx=200))),  # above the mask's range: not clipped
    )
    image, _ = uirender.render(movie)
    assert image.pixelColor(0, 1).getRgb() == (255, 0, 0, 255)
    assert image.pixelColor(3, 1).alpha() == 0  # clipped away
    assert image.pixelColor(11, 1).getRgb() == (255, 0, 0, 255)  # depth 3 is outside the mask


def test_a_blend_mode_composes_and_one_qt_lacks_is_named(qt):
    uirender, _ = qt
    movie = one_frame_movie(
        STag(feuread.DEFINE_SHAPE, rect_shape(1, (100, 100, 100))),
        STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)),
        STag(
            feuread.PLACE_OBJECT3,
            bytes([0x06, 0x02]) + struct.pack("<HH", 2, 1) + encode_matrix(SMatrix()) + bytes([8]),
        ),
        STag(
            feuread.PLACE_OBJECT3,
            bytes([0x06, 0x02]) + struct.pack("<HH", 3, 1) + encode_matrix(SMatrix(tx=100)) + bytes([10]),
        ),
    )
    image, r = uirender.render(movie)
    assert image.pixelColor(1, 1).red() == 200  # "add" doubles the grey
    assert r.m_unsupported == {"blend mode 10"}


def test_a_white_base_the_code_colors_is_tinted_blue_grey_with_its_reason_not_a_white_box(qt):
    uirender, _ = qt
    movie = one_frame_movie(image_tag(1, SWATCH, 4, 4), image_tag(2, ICON, 4, 4),
                   STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)),
                   STag(feuread.PLACE_OBJECT2, place_bytes(2, 2, SMatrix(tx=100))))  # fmt: skip
    solid = solid_picture(4, 4, (229, 229, 229, 255))
    icon = solid_picture(4, 4, (255, 255, 255, 255))
    icon.setPixelColor(0, 0, icon.pixelColor(0, 0).fromRgb(255, 255, 255, 0))  # an icon has transparent corners
    image, r = uirender.render(movie, images=lambda img: solid if img.path == SWATCH else icon)
    assert uirender.REASONS[uirender.SWATCH] in r.m_unsupported and len(r.m_unsupported) == 1
    r_, g_, b_ = image.pixelColor(2, 2).getRgb()[:3]
    assert b_ > r_ and (r_, g_, b_) != (229, 229, 229)  # the placeholder blue-grey, its shade kept
    assert image.pixelColor(7, 2).getRgb() == (255, 255, 255, 255)  # the icon stays as it is
    assert not uirender._flat_white(solid) and uirender._flat_white(solid, 200)


def test_a_picture_the_game_renders_live_is_hatched_and_crossed(qt):
    uirender, _ = qt
    movie = one_frame_movie(image_tag(1, LIVE, 8, 8), STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)))
    image, r = uirender.render(movie, images=lambda img: solid_picture(8, 8, (255, 255, 255, 255)))
    assert r.m_unsupported == {uirender.REASONS[uirender.LIVE]}
    assert image.pixelColor(3, 3).getRgb()[:3] != (255, 255, 255)


def test_a_missing_picture_is_a_crossed_placeholder_and_is_counted(qt):
    uirender, _ = qt
    movie = one_frame_movie(image_tag(1, ICON, 8, 8), STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)))
    image, r = uirender.render(movie, images=lambda img: None)
    assert r.m_missing == {ICON}
    assert image.pixelColor(4, 4).red() > image.pixelColor(4, 4).blue()  # the red cross crosses the middle


def test_a_clipped_bitmap_fill_is_drawn_once_and_extends_its_edge_pixels(qt):
    uirender, _ = qt
    movie = one_frame_movie(image_tag(2, ICON, 2, 2), STag(feuread.DEFINE_SHAPE, rect_shape(1, bitmap=2, size=(160, 40))),
                   STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)))  # fmt: skip
    pic = solid_picture(2, 2, (10, 20, 30, 255))
    pic.setPixelColor(1, 0, pic.pixelColor(1, 0).fromRgb(200, 0, 0, 255))  # the right column of the top row
    image, _ = uirender.render(movie, images=lambda img: pic)
    assert image.pixelColor(0, 0).getRgb() == (10, 20, 30, 255)
    assert image.pixelColor(1, 0).getRgb() == (200, 0, 0, 255)
    assert image.pixelColor(6, 0).getRgb() == (200, 0, 0, 255)  # beyond the picture: its edge, not a second tile
    assert image.pixelColor(6, 1).getRgb() == (10, 20, 30, 255)
