"""2070's build menu data: the entries and chain tiers of a frame, the last balancing that holds one, bad input."""

from __future__ import annotations

from tests.fakes import FakeTree

from annotoolbox.sources import balancingfiles, buildmenudata2070

FRAME = (
    "<BuildmenuFrame><BuildingFaction><Eco><BuildingConstructionSettings><Level1><GroupInfo><Production><Buildings>"
    "<Item><BuildingGUID>5</BuildingGUID><Tier1><Item><Tier2><Item><Building>6</Building></Item></Tier2></Item></Tier1>"
    "</Item></Buildings></Production></GroupInfo></Level1></BuildingConstructionSettings></Eco></BuildingFaction>"
    "<BuildingConstructionGroup><Production><Name>9</Name></Production></BuildingConstructionGroup></BuildmenuFrame>"
)
EMPTY = "<BuildmenuFrame><BuildingFaction /></BuildmenuFrame>"


def test_a_frame_is_read_and_the_last_whole_menu_wins():
    tree = FakeTree({balancingfiles.BASE: f"<P>{EMPTY}{FRAME}</P>", balancingfiles.ADDON: f"<P>{EMPTY}</P>"})
    menu = buildmenudata2070.read_menu(tree)
    assert menu is not None and menu.source == balancingfiles.BASE
    (faction, category, group, item), *rest = list(buildmenudata2070.items(menu))
    assert not rest and (faction.faction, category.key, group.key, group.name) == ("Ecos", "Level1", "Production", 9)
    assert item.guid == 5 and item.members == [6] and item.chain == [[6]]


def test_no_menu_is_none():
    assert buildmenudata2070.parse("") is None and buildmenudata2070.parse(f"<P>{EMPTY}</P>") is None
    assert buildmenudata2070.read_menu(FakeTree({balancingfiles.BASE: "<P />"})) is None
