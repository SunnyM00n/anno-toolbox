"""2070's needs per population level: weights, colours, quotas and the public categories' buildings, the add-on's
balancing over the base game's."""

from __future__ import annotations

from tests.fakes import FakeTree

from annotoolbox.sources import balancingfiles, needs2070

BASE = """<P>
<DemandEfficiency />
<DemandEfficiency>
 <Ecos1><Fish>20</Fish><Tea>100</Tea><Meat>80</Meat></Ecos1>
 <Techs3 />
 <TotalResidents />
</DemandEfficiency>
<DemandColor><Fish><Color>-3035044</Color></Fish><Tea><Color>-1</Color></Tea></DemandColor>
<ProductCategory><Fish><Category>Food</Category></Fish><Tea><Category>Drink</Category></Tea></ProductCategory>
<CategoryQuotes><Ecos1><Category>
 <Food><Citysize><Small><UpgradeQuote>80</UpgradeQuote></Small></Citysize><Needed>LevelMaintaining</Needed></Food>
 <Drink><Citysize /><Needed>NotNeeded</Needed></Drink>
</Category></Ecos1></CategoryQuotes>
<Categories><Food><Demands><Item><Ware>Fish</Ware></Item></Demands></Food>
 <Activity><Demands><Item><Building>171</Building></Item><Item><Building>147</Building></Item></Demands></Activity>
</Categories>
</P>"""
ADDON = "<P><DemandEfficiency><Techs3><Algae>100</Algae></Techs3></DemandEfficiency></P>"


def test_the_tables_are_read_with_the_addon_over_the_base_game():
    needs = needs2070.read(FakeTree({balancingfiles.BASE: BASE, balancingfiles.ADDON: ADDON}))
    assert list(needs.weights["Ecos1"]) == ["Fish", "Tea", "Meat"]  # the file's order breaks ties
    assert needs.weights["Techs3"] == {"Algae": 100}
    assert needs.colors == {"Fish": -3035044, "Tea": -1}
    assert needs.categories == {"Fish": "Food", "Tea": "Drink"}
    assert needs.quotas["Ecos1"] == {"Food": ("LevelMaintaining", 80), "Drink": ("NotNeeded", 100)}
    assert needs.buildings == {"Activity": [171, 147]}  # a goods category names none


def test_a_tree_without_the_tables_gives_empty_ones():
    needs = needs2070.read(FakeTree({balancingfiles.BASE: "<P/>"}))
    assert (needs.weights, needs.colors, needs.quotas, needs.buildings) == ({}, {}, {}, {})


def test_a_levels_goods_of_a_category_come_heaviest_first():
    needs = needs2070.read(FakeTree({balancingfiles.BASE: BASE}))
    needs.categories["Meat"] = "Food"
    assert needs.goods("Ecos1", "Food") == [("Meat", 80), ("Fish", 20)]
    assert needs.needed("Ecos1") == ["Food"]
