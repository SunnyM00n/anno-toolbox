"""The texture view's logic without a window: levels, faces, the cross, a channel and the facts rows."""

from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image
from tests.ddsfiles import make_bc7_dds

from annotoolbox.infra.i18n import tr
from annotoolbox.models.textures import textureinfo
from annotoolbox.models.textures.ddsdecode import CDdsFile, CUnsupportedDds


def test_a_level_that_is_small_already_has_no_preview():
    dds = CDdsFile(make_bc7_dds(1024, 1024, mip_count=11))
    assert textureinfo.preview_level(dds, 1) is None and textureinfo.preview_level(dds, 10) is None
    assert textureinfo.preview_level(CDdsFile(make_bc7_dds(1024, 1024)), 0) is None  # no smaller level in the file
    assert textureinfo.preview_level(dds, 0) == 1


def test_the_checkerboard_is_the_same_everywhere_and_an_opaque_picture_skips_it():
    pixels = np.zeros((40, 50, 4), np.uint8)
    pixels[..., 3] = 0
    board = textureinfo.channel_image(pixels, "RGBA")[..., 0]
    y, x = np.mgrid[0:40, 0:50]
    assert (board == np.where(((x // 8) + (y // 8)) % 2 == 0, 200, 150)).all()
    pixels[..., :3], pixels[..., 3] = 77, 255
    assert (textureinfo.channel_image(pixels, "RGBA") == 77).all()


def test_a_channel_is_grey_and_rgb_drops_the_alpha():
    pixels = np.array([[[10, 20, 30, 40]]], np.uint8)
    assert textureinfo.channel_image(pixels, "B")[0, 0].tolist() == [30, 30, 30]
    assert textureinfo.channel_image(pixels, "RGB")[0, 0].tolist() == [10, 20, 30]


def test_level_pixels_gives_one_face_or_the_cube_as_a_cross():
    dds = CDdsFile(make_bc7_dds(4, 4))  # one block of payload
    request = textureinfo.SLevelRequest(dds, 0, False, None)
    assert textureinfo.level_pixels(request, 0).shape == (4, 4, 4)
    with pytest.raises(IndexError):  # the file has one level only
        textureinfo.level_pixels(request, 1)
    with pytest.raises(CUnsupportedDds):
        textureinfo.level_pixels(textureinfo.SLevelRequest(CDdsFile(make_bc7_dds(4, 4)[:-8]), 0, False, None), 0)
    faces = [np.full((2, 2, 4), k, np.uint8) for k in range(6)]
    cross = textureinfo.cube_cross(faces)
    assert cross.shape == (6, 8, 4) and cross[0, 2, 0] == 2 and cross[0, 0, 3] == 0


def test_a_picture_reads_as_rgba_and_a_broken_one_raises_its_error():
    png = io.BytesIO()
    Image.new("RGB", (3, 2), (1, 2, 3)).save(png, "PNG")
    assert textureinfo.picture_pixels(png.getvalue()).shape == (2, 3, 4)
    with pytest.raises(OSError):
        textureinfo.picture_pixels(b"not a picture")


def test_the_facts_of_a_texture_say_the_format_the_size_and_why_a_file_is_not_read():
    dds_rows = dict(textureinfo.describe(make_bc7_dds(8, 8, mip_count=2)))
    assert dds_rows[tr("viewer.size")] == "8 x 8" and dds_rows[tr("viewer.mip_levels")] == "2"
    png = io.BytesIO()
    Image.new("RGB", (3, 2)).save(png, "PNG")
    assert dict(textureinfo.describe(png.getvalue()))[tr("viewer.size")] == "3 x 2"
    assert textureinfo.describe(b"")[0][0] == tr("viewer.format") and len(textureinfo.describe(b"")) == 1
