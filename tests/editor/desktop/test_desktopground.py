"""The 3D view's ground layers (editor/desktop/desktopground.py): a texture that cannot be had is drawn in its stand-in
colour, and a fault of the reader surfaces."""

from __future__ import annotations

import io

import pytest

Image = pytest.importorskip("PIL.Image")

from annotoolbox.editor.desktop import desktopground  # noqa: E402
from annotoolbox.models.textures.texturelayer import CTextureConversionError  # noqa: E402


def _png(size_px: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (size_px, size_px), (200, 10, 10)).save(out, "PNG")
    return out.getvalue()


class FakeEditor:
    """``texture_png`` over a few textures: one there, the others missing, not decoding or needing texconv."""

    def __init__(self, fault: BaseException | None = None) -> None:
        self.m_fault = fault

    def texture_png(self, path: str, **_options) -> bytes:
        if self.m_fault is not None:
            raise self.m_fault
        if path == "big.psd":
            return _png(384)
        if path == "junk.psd":
            return b"not a picture"
        if path == "texconv.psd":
            raise CTextureConversionError("no texconv")
        raise FileNotFoundError(path)


class FakeGround(desktopground.CGroundDraw):
    def __init__(self, editor: FakeEditor) -> None:
        self.m_editor = editor


def test_a_texture_that_cannot_be_had_is_drawn_in_its_stand_in_color():
    ground = FakeGround(FakeEditor())
    materials = [{"diffuse": name} for name in ("gone.psd", "junk.psd", "texconv.psd", None)]
    assert ground._texture_size(materials) == 256
    assert ground._texture_size([{"diffuse": "big.psd"}]) == 384
    rgba, normal = ground._layer_pixels({"diffuse": "gone.psd", "normal": "junk.psd"}, 2)
    assert rgba == bytes((128, 128, 128, 255)) * 4 and normal == bytes((128, 128, 255)) * 4


def test_a_fault_of_the_reader_surfaces():
    ground = FakeGround(FakeEditor(AttributeError("a bug in the reader")))
    with pytest.raises(AttributeError):
        ground._texture_size([{"diffuse": "big.psd"}])
    with pytest.raises(AttributeError):
        ground._layer_pixels({"diffuse": "big.psd", "normal": None}, 2)
