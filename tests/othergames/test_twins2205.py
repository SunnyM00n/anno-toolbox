from __future__ import annotations

import struct

import pytest

from annotoolbox.othergames import twins2205


def _dds(width: int, height: int, pixels: bytes, mips: int = 1) -> bytes:
    """An uncompressed 32-bit DDS; ``pixels`` is the first level, the others are a plain repeat of its first byte."""
    header = bytearray(128)
    header[:4] = b"DDS "
    struct.pack_into("<7I", header, 4, 124, 0x1007, height, width, width * 4, 0, mips)
    struct.pack_into("<2I", header, 76, 32, 0x41)  # pixel format: size, RGB + alpha
    struct.pack_into("<5I", header, 88, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
    body = bytearray(pixels)
    w, h = width, height
    for _ in range(mips - 1):
        w, h = max(1, w // 2), max(1, h // 2)
        body += bytes([pixels[0]]) * (w * h * 4)
    return bytes(header) + bytes(body)


def _picture(size: int, seed: int) -> bytes:
    out = bytearray()
    for y in range(size):
        for x in range(size):
            value = ((x * (seed + 3)) ^ (y * 7)) & 0xFF
            out += bytes((value, 255 - value, (value * 3) & 0xFF, 255))
    return bytes(out)


def test_asset_folder_skips_part_folders_and_roots():
    assert twins2205.asset_folder("data/graphics/units/ecos/x/rdm/x_lod0.rdm") == "graphics/units/ecos/x"
    assert twins2205.asset_name("addondata/graphics/vehicles/y/maps/y_diff_0.dds") == "y"


def test_name_twins_need_a_shared_file_name():
    a = ["data/graphics/animals/land/cat/rdm/cat_lod0.rdm", "data/graphics/props/box/maps/box_diff_0.dds"]
    b = ["data/graphics/units/earth/wildlife/cat/rdm/cat_lod0.rdm", "data/graphics/props/box/maps/other.dds"]
    found = twins2205.name_twins(a, b)
    assert [(t.name, t.shared) for t in found] == [("cat", 1)]


def test_dds_info_and_signature_of_a_mip_chain():
    pytest.importorskip("PIL")  # the signature is None without Pillow
    data = _dds(64, 64, _picture(64, 1), mips=7)
    info = twins2205.dds_info(data)
    assert (info.width, info.height, info.mips, info.format) == (64, 64, 7, "RGBA")
    signature = twins2205.dds_signature(data)
    assert signature is not None and len(signature) == twins2205.THUMBNAIL**2
    assert twins2205.dds_info(b"nope") is None


def test_signature_similarity_ranks_the_same_picture_first():
    pytest.importorskip("numpy")
    a = twins2205.dds_signature(_dds(32, 32, _picture(32, 1)))
    same = twins2205.dds_signature(_dds(32, 32, _picture(32, 1)))
    other = twins2205.dds_signature(_dds(32, 32, _picture(32, 9)))
    assert twins2205.signature_similarity(a, same) == pytest.approx(1.0)
    assert twins2205.signature_similarity(a, other) < 0.9


def test_mesh_stats_rejects_what_is_not_a_mesh():
    assert twins2205.mesh_stats(b"RDM") is None


def test_every_block_compressed_dxgi_format_has_its_block_size():
    eight = (70, 71, 72, 79, 80, 81)  # BC1 and BC4: 8 bytes a block; BC2, BC3, BC5, BC6H and BC7: 16
    assert all(twins2205.DXGI_BLOCK_BYTES[number] == 8 for number in eight)
    assert all(
        twins2205.DXGI_BLOCK_BYTES[number] == 16
        for number in (*range(73, 79), 82, 83, 84, *range(94, 100))
        if number != 79
    )
