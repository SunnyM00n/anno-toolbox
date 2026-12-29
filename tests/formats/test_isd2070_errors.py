"""The island reader's failure paths: a cut or odd file raises ``CIsdError``, never a raw error."""

from __future__ import annotations

import pytest

from annotoolbox.formats import errors, isd2070


def test_a_binary_value_longer_than_the_file_is_refused():
    data = b"<A><B>CDATA[" + (100).to_bytes(4, "little") + b"xyz]</B></A>"  # says 100 bytes, holds 4
    with pytest.raises(isd2070.CIsdError):
        isd2070.parse(data)


def test_a_binary_value_without_its_closing_bracket_is_refused():
    data = b"<A>CDATA[" + (2).to_bytes(4, "little") + b"abX</A>"
    with pytest.raises(isd2070.CIsdError):
        isd2070.parse(data)


def test_the_island_error_is_a_format_error():
    assert issubclass(isd2070.CIsdError, errors.CFormatError)
    assert issubclass(isd2070.CIsdError, ValueError)


def test_an_island_without_terrain_raises_the_readers_error():
    island = isd2070.CIsland(b"<Width>1</Width>")
    with pytest.raises(isd2070.CIsdError):
        island.heightmap()


def test_a_height_map_of_the_wrong_length_raises_the_readers_error():
    height_map = isd2070.SNode(
        "HeightMap", children=[isd2070.SNode("Width", "3"), isd2070.SNode("Data", data=b"\0" * 8)]
    )
    chunk_map = isd2070.SNode(
        "ChunkMap",
        children=[
            isd2070.SNode("Width", "1"),
            isd2070.SNode("Height", "1"),
            isd2070.SNode("Element", children=[height_map]),
        ],
    )
    terrain = isd2070.SNode(
        "Terrain", children=[isd2070.SNode("TileCountX", "2"), isd2070.SNode("TileCountZ", "2"), chunk_map]
    )
    island = isd2070.CIsland.from_tree(isd2070.SNode("", children=[terrain]))
    with pytest.raises(isd2070.CIsdError):
        island.heightmap()


def test_a_chunk_count_of_zero_raises_the_readers_error():
    chunk_map = isd2070.SNode("ChunkMap", children=[isd2070.SNode("Width", "0"), isd2070.SNode("Height", "0")])
    terrain = isd2070.SNode(
        "Terrain", children=[isd2070.SNode("TileCountX", "2"), isd2070.SNode("TileCountZ", "2"), chunk_map]
    )
    island = isd2070.CIsland.from_tree(isd2070.SNode("", children=[terrain]))
    with pytest.raises(isd2070.CIsdError):
        island.heightmap()
    with pytest.raises(isd2070.CIsdError):
        list(island.texture_chunks())


def test_a_second_node_of_one_name_is_refused_where_one_is_expected():
    root = isd2070.SNode("", children=[isd2070.SNode("m_GOPManager"), isd2070.SNode("m_GOPManager")])
    with pytest.raises(isd2070.CIsdError):
        root.only("m_GOPManager/Objects")


def test_the_record_guard_turns_raw_errors_into_the_readers_error():
    @errors.reads_records(isd2070.CIsdError)
    def read(raw: bytes) -> int:
        return raw[3]

    with pytest.raises(isd2070.CIsdError):
        read(b"ab")
