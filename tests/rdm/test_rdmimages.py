"""The textures an export carries (``rdm/images.py``): a DDS keeps a PNG copy beside it for modelling tools."""

import pytest
from tests import ddsfiles

from annotoolbox.formats import imagewrite
from annotoolbox.rdm import images


def test_a_dds_carries_its_png_copy_as_the_fallback_and_names_no_mesh_file():
    pytest.importorskip("numpy")
    texture, note = images.texture_of(ddsfiles.make_dxt1_dds(), "wall_diff.dds", "wall")
    assert note == "" and texture.mime == "image/vnd-ms.dds" and texture.material == "wall"
    assert texture.file is None  # the copy once landed here, after a field was added in front of it
    assert texture.fallback is not None and texture.fallback[1] == "image/png"
    assert texture.fallback[0][:8] == imagewrite.PNG_MAGIC


def test_a_png_is_carried_as_it_is():
    png = imagewrite.png_bytes(1, 1, bytes(4), level=1)
    texture, note = images.texture_of(png, "icon.png")
    assert (texture.data, texture.mime, texture.fallback, note) == (png, "image/png", None, "")
