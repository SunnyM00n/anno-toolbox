"""The island checks (islands/islandchecks.py): those that read land, on a surface and on an underwater island, and
the reads the attribute renames had left on the old spelling (each drives the reader with the real class, or a
stand-in carrying the real class's names)."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
from tests.islands.islandlandfakes import land_session

from annotoolbox.formats import filedb
from annotoolbox.islands import islandchecks
from annotoolbox.islands.islandchecks import CIslandChecks
from annotoolbox.islands.islandgrid import land_tiles


class _CChecked(CIslandChecks):
    def __init__(self, is_land: bool, herd: tuple[int, int] | None = None) -> None:
        self.game_session_manager = land_session(is_land, herd)
        self.land = land_tiles(self.game_session_manager)

    def splines(self):
        return [("CoastLine", [], [])]


def test_the_coast_check_finds_the_sea_tiles_of_a_surface_island_in_the_island_area():
    report = _CChecked(True).check_coast_area()
    assert report[0].startswith("OK 1 coast lines, ") and "water tiles in the island area" in report[0]


def test_the_coast_check_skips_an_underwater_island_whose_land_is_its_build_area():
    # its build area is all land, so the sea count read 0 and a coast line failed the island
    report = _CChecked(False).check_coast_area()
    assert len(report) == 1 and report[0].startswith("INFO coast area not judged") and "underwater" in report[0]


def test_the_herd_share_of_an_underwater_island_is_taken_of_its_build_area():
    report = _CChecked(False, herd=(8, 19)).check_herds()
    assert report[0].startswith("OK herds: 1 areas") and "(100% of the land" in report[0]


def test_the_herd_share_of_a_surface_island_is_taken_of_its_land_bits():
    report = _CChecked(True, herd=(10, 11)).check_herds()
    assert "(50% of the land" in report[0]


def test_the_island_checks_read_the_material_weights_through_the_builders_method():
    class CBuilder(CIslandChecks):
        material_set = "data/m.xml"
        files = SimpleNamespace(m_game="", where=lambda path: "game")

        def materials(self):
            return {3: {"file": "data/m3.xml", "maps": {}}}

        def weights(self):
            return np.array([3, 5]), np.array([1.0, 0.0])

    builder = CBuilder()
    bits = filedb.SAttrib("UsedMaterialBits", (1 << 3).to_bytes(4, "little"))
    builder.rd3d = filedb.STag("", [filedb.STag("Terrain", [bits])])
    report = builder.check_materials()
    assert any(line.startswith("OK material maps use [3]") for line in report), report


def test_a_file_the_game_lacks_is_not_in_the_game_and_a_fault_of_the_reader_surfaces():
    def reading(error: BaseException):
        def read(path: str) -> bytes:
            raise error

        return SimpleNamespace(m_game=SimpleNamespace(read=read))

    assert islandchecks._in_game(SimpleNamespace(m_game=SimpleNamespace(read=lambda path: b"x")), "data/a.xml")
    for missing in (FileNotFoundError("a"), KeyError("a"), ValueError("not an archive")):
        assert not islandchecks._in_game(reading(missing), "data/a.xml")
    with pytest.raises(AttributeError):
        islandchecks._in_game(reading(AttributeError("a bug")), "data/a.xml")
