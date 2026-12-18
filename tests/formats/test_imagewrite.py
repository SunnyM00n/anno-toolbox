"""The TGA reader of ``formats.imagewrite``: what it reads and what it refuses with the module's own error."""

import struct

import pytest

from annotoolbox.formats import imagewrite


def _tga(
    kind: int, bits: int, body: bytes, width: int = 1, height: int = 1, map_bits: int = 0, map_len: int = 0
) -> bytes:
    head = struct.pack(
        "<BBBHHBHHHHBB", 0, 1 if map_len else 0, kind, 0, map_len, map_bits, 0, 0, width, height, bits, 0x20
    )
    return head + body


def test_a_true_colour_pixel_is_read_as_rgba():
    assert imagewrite.read_tga(_tga(2, 24, bytes([3, 2, 1]))) == (1, 1, bytes([1, 2, 3, 255]))


@pytest.mark.parametrize("bits", [0, 1, 7, 9, 40, 255])
def test_a_pixel_size_the_reader_does_not_decode_is_the_readers_error(bits):
    # with 0 bits a 65,535 x 65,535 picture once looped for ever over an empty body
    with pytest.raises(imagewrite.CImageError, match="bits"):
        imagewrite.read_tga(_tga(2, bits, b"", width=0xFFFF, height=0xFFFF))


def test_a_colour_map_entry_size_the_reader_does_not_decode_is_the_readers_error():
    with pytest.raises(imagewrite.CImageError, match="colour map"):
        imagewrite.read_tga(_tga(1, 8, b"\0", map_bits=0, map_len=1))


@pytest.mark.parametrize("map_bits", [15, 16, 24, 32])
def test_a_colour_map_cut_short_is_the_readers_error_not_an_index_error(map_bits):
    with pytest.raises(imagewrite.CImageError, match="cut short"):
        imagewrite.read_tga(_tga(1, 8, b"\0", map_bits=map_bits, map_len=2))  # the map holds no bytes of its own


@pytest.mark.parametrize("kind", [2, 3, 10])
def test_pixel_data_cut_short_is_the_readers_error(kind):
    with pytest.raises(imagewrite.CImageError, match="cut short"):
        imagewrite.read_tga(_tga(kind, 16, b"\1", width=2))
