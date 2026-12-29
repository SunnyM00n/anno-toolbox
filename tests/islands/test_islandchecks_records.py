"""The island file's consistency check of its areas: ``AreaTiles`` against ``AreaIDs`` by kind, the tag on a 448-tile
island, an object's folder against its area's folder tree, and the start coast of an island with a coast line."""

from __future__ import annotations

import struct

from tests.islands.islandlandfakes import SIZE, land_session

from annotoolbox.formats import filedb
from annotoolbox.formats.filedb import SAttrib, STag
from annotoolbox.islands import areatiles, islandchecks
from annotoolbox.islands.islandchecks import CIslandChecks

ISLAND, SEA = 0x2001, 0x0001
ISLAND_TILES, SEA_TILES = 12 * SIZE, 20 * SIZE  # land_session: the build area on 12 of 32 columns


def u32(value: int) -> bytes:
    return struct.pack("<I", value)


def tiles(*pairs: tuple[int, int]) -> STag:
    """An ``AreaTiles`` tag as the game writes it: a kind (u16) and a count (u32) for each area."""
    kids = []
    for kind, count in pairs:
        kids += [SAttrib("#32768", struct.pack("<H", kind)), SAttrib("#32768", u32(count))]
    return STag("AreaTiles", kids)


def area_doc(folders: list[int], objects: dict[int, int]) -> bytes:
    """An area document: the folder tree lists ``folders``, each object (guid -> its ``ObjectFolderID``) names one."""
    tree = STag("Filter", [STag("#1", [SAttrib("FolderID", u32(folder))]) for folder in folders])
    placed = [
        STag("#1", [SAttrib("guid", u32(guid)), SAttrib("ObjectFolderID", u32(f))]) for guid, f in objects.items()
    ]
    manager = STag(
        "AreaObjectManager",
        [STag("ObjectGroupFilterCollection", [STag("Root", [tree])]), STag("GameObject", [STag("objects", placed)])],
    )
    return filedb.write(STag("doc", [manager]))


class _CRecords(CIslandChecks):
    def __init__(
        self,
        pairs: tuple[tuple[int, int], ...] | None,
        size: int = 64,
        folders: list[int] | None = None,
        objects: dict[int, int] | None = None,
        coast: bytes | None = None,
        coast_lines: bool = False,
    ) -> None:
        session = land_session(True)
        session.children.append(
            STag(
                "AreaManagerData",
                [
                    SAttrib("#32768", struct.pack("<H", ISLAND)),
                    STag("#1", [SAttrib("Data", area_doc(folders or [], objects or {}))]),
                    SAttrib("#32768", struct.pack("<H", SEA)),
                    STag("#1", [SAttrib("Data", area_doc([], {}))]),
                ],
            )
        )
        self.game_session_manager = session
        info = [] if pairs is None else [tiles(*pairs)]
        meta = (
            [] if coast is None else [STag("ObjectMetaInfo", [STag("StartCoastDirection", [SAttrib("value", coast)])])]
        )
        if coast == b"":
            meta = [STag("ObjectMetaInfo", [STag("StartCoastDirection", [])])]
        self.a7minfo = STag("info", info + meta)
        self.size = size
        self.m_coast_lines = coast_lines

    def splines(self):
        return [("CoastLine", [], [])] if self.m_coast_lines else []


GOOD = ((0, SEA_TILES), (1, ISLAND_TILES))


def lines(**kwargs) -> list[str]:
    return _CRecords(**kwargs).check_area_records()


def test_the_area_records_pass_where_the_files_agree():
    rep = lines(pairs=GOOD, folders=[1, 2], objects={7: 2})
    assert [line.split(" ")[0] for line in rep] == ["OK", "OK"], rep
    assert "check_area_records" in islandchecks.PARTS


def test_an_area_tiles_count_that_drifted_from_the_area_ids_fails_naming_both():
    rep = lines(pairs=((0, SEA_TILES), (1, ISLAND_TILES - 5)), folders=[1])
    assert rep[0].startswith("FAIL AreaTiles of the .a7minfo do not match AreaIDs")
    assert str(ISLAND_TILES - 5) in rep[0] and str(ISLAND_TILES) in rep[0]
    swapped = lines(pairs=((1, ISLAND_TILES), (0, SEA_TILES)), folders=[1])  # the kind order is the game's index
    assert swapped[0].startswith("FAIL AreaTiles")


def test_a_448_tile_island_without_area_tiles_fails_and_a_small_one_needs_none():
    assert lines(pairs=None, size=448)[0].startswith("FAIL a 448-tile island has no AreaTiles")
    assert lines(pairs=None, size=64)[0].startswith("OK AreaTiles agree")


def test_an_object_in_a_folder_its_area_does_not_list_is_named_with_the_count():
    rep = lines(pairs=GOOD, folders=[1], objects={7: 8, 8: 8, 9: 1, 10: 0})  # 0 is no folder: vanilla islands use it
    assert rep[1].startswith("WARN objects name folders their area does not list: 0x8 (2)"), rep


def test_an_area_without_a_folder_tree_is_not_judged_on_its_folders():
    assert lines(pairs=GOOD, folders=[], objects={7: 8})[1].startswith("OK every object's folder")


def test_an_island_with_a_coast_line_and_no_start_coast_says_the_world_turns_it():
    rep = lines(pairs=GOOD, folders=[1], coast=b"", coast_lines=True)
    assert rep[-1].startswith("INFO the island has coast lines but no StartCoastDirection")
    assert len(lines(pairs=GOOD, folders=[1], coast=struct.pack("<f", 1.0), coast_lines=True)) == 2
    assert len(lines(pairs=GOOD, folders=[1], coast=b"", coast_lines=False)) == 2


def test_the_area_tiles_reader_leaves_a_kind_without_a_count_out_and_none_for_no_tag():
    info = STag("info", [STag("AreaTiles", [SAttrib("#32768", struct.pack("<H", 2))])])
    assert areatiles.stored(info) == [] and areatiles.stored(STag("info", [])) is None
    assert areatiles.mismatch(STag("info", []), [ISLAND], [[ISLAND]]) == ""
    assert areatiles.expected([ISLAND, SEA], [[ISLAND, ISLAND, SEA]]) == [(0, 1), (1, 2)]
