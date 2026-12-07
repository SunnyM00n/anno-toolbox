"""The GUI balancing tables: icons, the resource order and the levels the residents reach, the add-on over the base."""

from __future__ import annotations

import pytest
from tests.fakes import FakeTree

from annotoolbox.sources import balancingfiles, guibalancing2070

BASE = (
    "<P><ProductIconGUID><Tools><icon>1</icon></Tools><Wood><icon>0</icon></Wood></ProductIconGUID>"
    "<ResourceOrder><Item><Type>Oil</Type></Item></ResourceOrder>"
    "<SortedLevels><Ecos1><levels><Item><ResidentCount>5</ResidentCount>"
    "<IntermediateLevel>IntermediateTea</IntermediateLevel></Item></levels></Ecos1></SortedLevels></P>"
)
ADDON = (
    "<P><ProductIconGUID><Tools><icon>2</icon></Tools></ProductIconGUID>"
    "<ResourceOrder><Item><Type>Basalt</Type></Item></ResourceOrder><ResourceOrder><Type>Coal</Type></ResourceOrder></P>"
)


def test_the_addon_lies_over_the_base_game():
    tree = FakeTree({balancingfiles.BASE: BASE, balancingfiles.ADDON: ADDON})
    assert guibalancing2070.icon_tables(tree)["ProductIconGUID"] == {"Tools": 2}  # icon 0 is left out
    assert guibalancing2070.resource_order(tree) == ["Basalt"]  # the schema's block without items is not a list
    assert guibalancing2070.sorted_levels(BASE) == {"Ecos1": [(5, "IntermediateTea")]}


def test_an_asset_category_is_named_by_the_text_of_its_group():
    names = (
        "<P><PlayerColors><Name>0</Name></PlayerColors><AssetCategoryNames>"
        "<EcoWareProduction><Name>1206547</Name></EcoWareProduction><Hospital><Name>1206549</Name></Hospital>"
        "<Unregistered><Name>5</Name></Unregistered></AssetCategoryNames></P>"
    )
    groups = (
        "<A><Group><Name>EcoWareProduction</Name><GUID>-1822219540</GUID><AssetCategory>EcoWareProduction</AssetCategory>"
        "<GroupType>7</GroupType></Group><Group><Name>Hospital</Name><GUID>12</GUID><AssetCategory>Hospital</AssetCategory>"
        "</Group><Group><Name>Plain</Name><GUID>99</GUID><AssetCategory>Other</AssetCategory></Group></A>"
    )
    tree = FakeTree({balancingfiles.BASE: names, guibalancing2070.ASSETS: groups})
    # the group of a category carries its name twice; a name no group registers, and a group of another kind, are out
    assert guibalancing2070.category_texts(tree) == {-1822219540: 1206547, 12: 1206549}


def test_a_missing_assets_file_names_no_category():
    tree = FakeTree({balancingfiles.BASE: "<P><AssetCategoryNames><A><Name>1</Name></A></AssetCategoryNames></P>"})
    with pytest.warns(UserWarning, match="asset categories"):
        assert guibalancing2070.category_texts(tree) == {}


def test_empty_input_gives_empty_tables():
    tree = FakeTree({balancingfiles.BASE: ""})
    assert guibalancing2070.icon_tables(tree) == {name: {} for name in guibalancing2070.ICON_BLOCKS}
    assert guibalancing2070.resource_order(tree) == [] and guibalancing2070.sorted_levels("") == {}
