"""A ``GameSessionManager`` of land grids for the tests of what reads an island's land (surface or underwater)."""

import struct

from annotoolbox.formats import filedb
from annotoolbox.islands.islandgrid import AREA_ISLAND, AREA_NONE, write_bits, write_sparse

SIZE = 32


def land_session(is_land: bool, herd: tuple[int, int] | None = None) -> filedb.STag:
    """Water bits on columns 10-13 when ``is_land`` (else none: an underwater island), the build area on columns
    8-19 and, with ``herd`` (first, last column), a ``HerdGrid`` with the one ``HerdAreas`` record it makes."""
    u32 = struct.Struct("<I").pack
    water = filedb.STag(
        "Water",
        [filedb.SAttrib("x", u32(SIZE)), filedb.SAttrib("y", u32(SIZE)), filedb.SAttrib("bits", bytes(SIZE * 4))],
    )
    header = filedb.STag("block", [filedb.SAttrib("x", struct.pack("<H", 16))])
    areas = filedb.STag("AreaIDs", [filedb.SAttrib("x", u32(SIZE)), filedb.SAttrib("y", u32(SIZE)), header])
    write_sparse(areas, [[AREA_ISLAND if 8 <= x < 20 else AREA_NONE for x in range(SIZE)] for _ in range(SIZE)])
    if is_land:
        write_bits(water, [[1 if 10 <= x < 14 else 0 for x in range(SIZE)] for _ in range(SIZE)])
    children = [filedb.STag("WorldManager", [water]), areas]
    if herd is not None:
        first, last = herd
        grid = filedb.STag(
            "HerdGrid",
            [filedb.SAttrib("x", u32(SIZE)), filedb.SAttrib("y", u32(SIZE)), filedb.SAttrib("bits", bytes(SIZE * 4))],
        )
        write_bits(grid, [[1 if first <= x <= last else 0 for x in range(SIZE)] for _ in range(SIZE)])
        record = filedb.STag("HerdArea", [filedb.SAttrib("CellsCount", u32((last - first + 1) * SIZE))])
        children.append(filedb.STag("AnimalManager", [grid, filedb.STag("HerdAreas", [record])]))
    return filedb.STag("GameSessionManager", children)
