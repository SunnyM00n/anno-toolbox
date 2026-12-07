import struct
import zlib

import numpy as np
import pytest
from tests.ddsfiles import make_bc7_dds, make_dxt1_dds, rgba8_dds

from annotoolbox.models.textures.imagehead import PNG_SIGNATURE, CImageHeadError, kind_of, read_head


def png_file(width: int, height: int, color_type: int, *, has_trns: bool = False) -> bytes:
    """A PNG's signature, IHDR (and a tRNS chunk) and an empty IDAT: what the head reader looks at."""

    def chunk(name: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    trns = chunk(b"tRNS", bytes(6)) if has_trns else b""
    return PNG_SIGNATURE + chunk(b"IHDR", ihdr) + trns + chunk(b"IDAT", b"") + chunk(b"IEND", b"")


def tga_file(width: int, height: int, bits: int, descriptor: int = 0) -> bytes:
    return struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, width, height, bits, descriptor)


def test_a_dds_head_gives_size_format_color_space_alpha_and_blocks():
    plain = read_head(rgba8_dds(np.zeros((8, 16, 4), np.uint8), is_srgb=True), "dds")
    assert (plain.size_px, plain.texel_format, plain.is_srgb, plain.has_alpha) == ((16, 8), "RGBA8", True, True)
    assert not plain.is_block_compressed
    dxt1 = read_head(make_dxt1_dds(8, 4), "dds")
    assert (dxt1.texel_format, dxt1.has_alpha, dxt1.is_block_compressed) == ("DXT1", False, True)
    assert read_head(make_bc7_dds(64, 32), "dds").has_alpha


def test_a_png_head_gives_alpha_by_color_type_or_a_trns_chunk():
    assert read_head(png_file(30, 20, 6), "png").has_alpha
    assert not read_head(png_file(30, 20, 2), "png").has_alpha
    assert read_head(png_file(30, 20, 2, has_trns=True), "png").has_alpha
    assert read_head(png_file(30, 20, 2), "png").size_px == (30, 20)


def test_a_tga_head_gives_alpha_by_its_bits_or_descriptor():
    assert read_head(tga_file(64, 32, 32), "tga").has_alpha
    assert not read_head(tga_file(64, 32, 24), "tga").has_alpha
    assert read_head(tga_file(64, 32, 16, descriptor=1), "tga").has_alpha


@pytest.mark.parametrize(
    ("data", "kind"),
    [
        (b"", "dds"),
        (b"DDS " + bytes(20), "dds"),
        (b"XXXX" + bytes(200), "dds"),
        (b"", "png"),
        (PNG_SIGNATURE + bytes(30), "png"),
        (png_file(0, 4, 6), "png"),
        (bytes(10), "tga"),
        (tga_file(4, 4, 32)[:2] + bytes([7]) + tga_file(4, 4, 32)[3:], "tga"),
        (tga_file(0, 4, 32), "tga"),
        (bytes(200), "jpg"),
    ],
)
def test_a_head_that_does_not_read_raises_its_own_error(data, kind):
    with pytest.raises(CImageHeadError):
        read_head(data, kind)


def test_the_kind_comes_from_the_suffix():
    assert kind_of("data/x/icons_0.DDS") == "dds"
    assert kind_of("a/b.png") == "png"
    assert kind_of("a/b.jpg") is None
    assert kind_of("a/noext") is None
