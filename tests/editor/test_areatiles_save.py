"""``AreaTiles`` follows an edit of the area grid when an island is saved (the edited island build and the port's area
write), and ``areatiles`` keeps the kind order the game indexes it by."""

from __future__ import annotations

import struct

import numpy as np
from tests.fakes import FakeFiles
from tests.islands.islandfakes import ISLAND117_SOURCE as SOURCE
from tests.islands.islandlandfakes import SIZE, land_session

from annotoolbox.formats import filedb
from annotoolbox.formats.filedb import SAttrib, STag
from annotoolbox.formats.rda import write_v22
from annotoolbox.islandkit.formats.a7m import edit117 as a7m_edit117
from annotoolbox.islandkit.ports import gametransfer
from annotoolbox.islands import areatiles, islandedits

ISLAND, SEA = 0x2001, 0x0001
ISLAND_TILES = 12 * SIZE  # land_session: the build area on 12 of 32 columns


def _pairs(*counts: tuple[int, int]) -> STag:
    kids = []
    for kind, count in counts:
        kids += [SAttrib("#32768", struct.pack("<H", kind)), SAttrib("#32768", struct.pack("<I", count))]
    return STag("AreaTiles", kids)


def _session() -> STag:
    session = land_session(True)
    area = filedb.write(STag("doc", []))
    session.children.append(
        STag(
            "AreaManagerData",
            [
                SAttrib("#32768", struct.pack("<H", ISLAND)),
                STag("#1", [SAttrib("Data", area)]),
                SAttrib("#32768", struct.pack("<H", SEA)),
                STag("#1", [SAttrib("Data", area)]),
            ],
        )
    )
    return session


def _files(with_tiles: bool = True) -> FakeFiles:
    gamedata = filedb.write(STag("root", [_session()]))
    rd3d = filedb.write(STag("root", [STag("Terrain", []), STag("PropGrid", [])]))
    info = STag("", [_pairs((0, SIZE * SIZE - ISLAND_TILES), (1, ISLAND_TILES))] if with_tiles else [])
    a7m = write_v22({"gamedata.data": gamedata, "rd3d.data": rd3d})
    return FakeFiles({SOURCE: a7m, SOURCE[:-4] + ".a7minfo": filedb.write(info)})


def _stored(done: a7m_edit117.SEdited) -> list[tuple[int, int]]:
    return areatiles.stored(filedb.read(done.info))


def test_an_area_edit_recounts_the_tiles_of_each_area_in_the_saved_info():
    edits = {**islandedits.empty(), "area": {"2,2": 1, "3,2": 1}}  # two sea tiles become the island's
    done = a7m_edit117.apply(_files(), SOURCE, edits, template=None)
    assert done.report["AreaTiles recounted"] is True
    assert _stored(done) == [(0, SIZE * SIZE - ISLAND_TILES - 2), (1, ISLAND_TILES + 2)]


def test_an_edit_that_leaves_the_area_grid_alone_keeps_the_info_unwritten():
    done = a7m_edit117.apply(_files(), SOURCE, {**islandedits.empty(), "area": {}}, template=None)
    assert "AreaTiles recounted" not in done.report and done.info is None


def test_an_island_whose_info_holds_no_area_tiles_gets_none():
    edits = {**islandedits.empty(), "area": {"2,2": 1}}
    done = a7m_edit117.apply(_files(with_tiles=False), SOURCE, edits, template=None)
    assert "AreaTiles recounted" not in done.report and done.info is None


def test_the_ports_area_write_recounts_the_tiles_by_kind_and_leaves_the_info_alone_without_one():
    session, info = _session(), STag("", [_pairs((0, 1), (1, 1))])
    values = np.full((SIZE, SIZE), SEA, np.uint16)
    values[:3, :4] = ISLAND
    values[5, 5] = 0x4001  # no record: fitted into the island's first area
    gametransfer.set_area_values(session, values, a7minfo=info)
    assert areatiles.stored(info) == [(0, SIZE * SIZE - 13), (1, 13)]
    gametransfer.set_area_values(session, values)  # no info given: nothing to write, no failure


def test_the_tiles_are_listed_in_kind_order_whatever_order_the_records_come_in():
    info = STag("", [_pairs((0, 0))])
    assert areatiles.fill(info, [0x4001, ISLAND, SEA], [[ISLAND, SEA, 0x4001, 0x4001]])
    assert areatiles.stored(info) == [(0, 1), (1, 1), (2, 2)]
    assert not areatiles.fill(STag("", []), [SEA], [[SEA]])
