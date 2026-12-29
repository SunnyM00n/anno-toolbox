import re

from annotoolbox.gamedata.patterns.game117.kinds import buildings


def test_the_production_kind_picks_the_roman_production_buildings():
    selector = next(k for k in buildings.KINDS if k.name == "building-production").selectors[0]
    assert selector.template == "Production"
    assert re.search(selector.names, "Production Roman Excavator")
    assert not re.search(selector.names, "Production Lumberjack")


def test_the_warehouse_kinds_keep_one_kind_for_the_warehouse_and_none_for_the_guild_house():
    names = {kind.name for kind in buildings.KINDS}
    assert "building-warehouse" in names and "building-ark" not in names
