"""2070's look (render/light2070): the island's light set from the ambient map, and the copied table without it."""

from types import SimpleNamespace

import pytest
from tests.fakes import installed
from tests.sources.sourcesfakes import ambient_map

from annotoolbox.render import light, light2070
from annotoolbox.sources import ambient2070, overlay

SURFACE = "data/levels/islands/normal/n_l03.isd"
UNDER = "data\\levels\\islands\\underwater\\u_m14_rift.isd"
MAP = ambient_map(
    {"NorthIsland": "North", "Underwater_Island_North": "Underwater_Island"},
    {"North": 2.0, "Underwater_Island": 1.0, "Underwater_Void": 3.0},
)


class FakeAmbientTree:
    def __init__(self, text: str = MAP) -> None:
        self.m_text = text

    def read_text(self, path: str, encoding: str = "utf-8") -> str:
        assert path == ambient2070.AMBIENT_MAP
        return self.m_text


def _options(**over) -> SimpleNamespace:
    """The fields of a view's options ``light.light`` reads."""
    fields = {"look2070": True, "underwater": False, "caustics": False, "game_light": False, "light2070": None}
    return SimpleNamespace(**{**fields, "scheme": "light", **over})


def test_an_island_files_folder_picks_one_of_two_names():
    assert overlay.by_folder("data\\Islands\\South\\s.isd", "south", ("North", "South")) == "South"
    assert overlay.by_folder("data/islands/southern.isd", "south", ("North", "South")) == "North"


def test_a_2070_island_lies_in_the_ambient_area_of_its_kind():
    assert light2070.area_of(SURFACE) == "NorthIsland" and light2070.area_of(UNDER) == "Underwater_Island_North"
    assert light2070.area_of("") == "NorthIsland"  # an island edited for 2070 from another game


def test_the_islands_setting_is_its_areas_sets_first_variant():
    ambient = ambient2070.parse(MAP)
    assert light2070.island_setting(ambient, UNDER) is ambient.sets["Underwater_Island"][0]


def test_the_look_is_the_islands_light_set_and_the_open_seas_sun_under_water():
    surface = light2070.read(FakeAmbientTree(), SURFACE)
    assert surface.sun == (1.0, 0.5, 2.0) and surface.ambient == (0.75, 0.75, 0.75)
    assert surface.elevation_deg == pytest.approx(45.0) and surface.fall_off == 9.8
    assert surface.horizon == pytest.approx((0.4, 0.8, 1.0)) and surface.zenith == (0.3, 0.5, 0.6)
    assert surface.mood == (0.4, 0.4, 0.4, 0.2)  # the colour times its power, the alpha as stored
    assert surface.underwater_light == (1.5, 0.75, 3.0)
    assert light2070.read(FakeAmbientTree(), UNDER).sun == (0.5, 0.25, 1.0)


def test_a_map_without_the_islands_area_or_the_open_sea_is_named_not_guessed():
    with pytest.raises(KeyError, match="Underwater_Island_North"):
        light2070.read(FakeAmbientTree(ambient_map({"NorthIsland": "North"}, {"North": 2.0})), UNDER)
    with pytest.raises(KeyError, match="Underwater_Void"):
        light2070.read(FakeAmbientTree(ambient_map({"NorthIsland": "North"}, {"North": 2.0})), SURFACE)


def test_the_frame_takes_the_look_the_options_carry_and_the_copied_table_without_one():
    read = light2070.read(FakeAmbientTree(), SURFACE)
    given = light.light(_options(underwater=True, light2070=read), 200)
    assert given["uwLight"] == read.underwater_light and given["mood"] == read.mood
    assert given["flatAmbient"] == pytest.approx(light.lin(read.ambient))
    assert given["sky"] == (2, light.lin(read.zenith), light.lin(read.horizon), read.fall_off)
    copied = light.light(_options(), 200)
    assert copied["flatAmbient"] == pytest.approx(light.lin(light2070.LOOK2070.ambient))
    assert copied["mood"] == light2070.LOOK2070.mood


def test_the_installed_games_northern_set_is_the_copied_table():
    tree = installed("anno2070")
    if tree is None:
        pytest.skip("needs an installed Anno 2070")
    read = light2070.read(tree, SURFACE)
    for name in ("sun", "ambient", "zenith", "horizon", "mood", "underwater_light"):
        assert getattr(read, name) == pytest.approx(getattr(light2070.LOOK2070, name), abs=5e-4), name
    assert read.elevation_deg == pytest.approx(light2070.LOOK2070.elevation_deg, abs=0.05)
    assert read.fall_off == pytest.approx(light2070.LOOK2070.fall_off, abs=5e-4)
