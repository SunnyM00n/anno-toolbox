"""The island checks that read land, on a surface and on an underwater island (islands/islandchecks.py)."""

from __future__ import annotations

from tests.islands.islandlandfakes import land_session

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
