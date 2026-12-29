import re

import pytest

from annotoolbox.gamedata.patterns.game117.kinds import units


def _selector(kind_name):
    return next(k for k in units.KINDS if k.name == kind_name).selectors[0]


@pytest.mark.parametrize(
    ("name", "is_picked"),
    [("Flagship Admiral", True), ("ModularShip Frigate", True), ("Cargo Barge", False)],
)
def test_the_ship_kind_picks_the_ships_by_their_names(name, is_picked):
    assert bool(re.search(_selector("unit-naval-ship").names, name)) is is_picked


def test_the_naval_kinds_share_one_template_and_the_buff_kinds_one_too():
    assert _selector("unit-naval-ship").template == _selector("unit-naval-object").template == "NavalUnit"
    names = {kind.name for kind in units.KINDS}
    assert "unit-ship-buff" in names and "unit-item-buff" not in names
