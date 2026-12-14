"""The island's land tiles as readers see them (islands/islandgrid.py ``land_tiles``)."""

import numpy as np
from tests.islands.islandlandfakes import SIZE
from tests.islands.islandlandfakes import land_session as _session

from annotoolbox.islands.islandgrid import is_land_the_build_area, land_tiles


def test_the_land_is_the_water_grids_bits_of_a_surface_island():
    land = land_tiles(_session(True))
    assert land.sum() == 4 * SIZE and land[0, 10] and not land[0, 8]


def test_an_underwater_island_with_no_land_bits_has_its_build_area_as_land():
    land = land_tiles(_session(False))
    assert land.sum() == 12 * SIZE and land[0, 8] and not land[0, 20]


def test_the_build_area_is_the_land_only_when_the_water_bits_are_empty():
    assert is_land_the_build_area(_session(False))
    assert not is_land_the_build_area(_session(True))
    no_water = _session(True)
    no_water.children = [child for child in no_water.children if child.name != "WorldManager"]
    assert not is_land_the_build_area(no_water)


def test_no_land_bits_and_no_area_grid_is_no_land():
    session = _session(False)
    session.children = [child for child in session.children if child.name != "AreaIDs"]
    assert not land_tiles(session).any() and land_tiles(session).dtype == np.bool_
