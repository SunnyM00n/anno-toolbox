import pytest
from tests.mod.sheet2205fakes import sheet_tree

from annotoolbox.gamedata.patterns.game2205 import pattern2205, patternsystem2205
from annotoolbox.gamedata.patterns.game2205.systems import goods, modules, population, science, trade, unlocks

NAMES = ("goods-economy", "trade-routes", "population-needs", "building-modules", "science", "unlocks-progress")
GOODS = (
    "<Group><Assets>"
    "<Asset><Template>Goods</Template><Values><Standard><GUID>40</GUID><Name>rice</Name></Standard>"
    "<Goods><ProductType>Rice</ProductType><WorldMarketTradeable>1</WorldMarketTradeable>"
    "<TraderRefill><EarlyGame><Rate>341336</Rate></EarlyGame></TraderRefill></Goods><Locked /></Values></Asset>"
    "<Asset><Template>Trader</Template><Values><Standard><GUID>41</GUID><Name>trader</Name></Standard>"
    "<Trader><Tradingpool><Item><Product>40</Product><OfferWeight>8192</OfferWeight>"
    "<TraderAvailability>OfferOnly</TraderAvailability></Item></Tradingpool></Trader></Values></Asset>"
    "</Assets></Group>"
)


def part(file, tag):
    return next(row for row in file["participants"] if row["tag"] == tag)


def stored(name):
    file = patternsystem2205.read(name)
    assert file is not None, name
    return file


@pytest.fixture
def sheet():
    return pattern2205.load(sheet_tree(**{"data/config/game/asset/goods.xml": GOODS}), "1.8 data18")


def test_the_six_systems_are_found_with_their_areas_and_are_kebab_case():
    found = {system.name: system.area for system in patternsystem2205.discover()}
    assert {name: found[name] for name in NAMES} == {
        "goods-economy": "goods",
        "trade-routes": "trade",
        "population-needs": "population",
        "building-modules": "modules",
        "science": "science",
        "unlocks-progress": "unlocks",
    }
    for module in (goods, trade, population, modules, science, unlocks):
        assert all(system.facts and system.tags and system.features for system in module.SYSTEMS)


@pytest.mark.parametrize("name", NAMES)
def test_each_stored_file_holds_many_assets(name):
    file = stored(name)  # the version and no Lua: test_patternsystem2205
    assert sum(row["assets"] for row in file["features"]) > 30


def test_a_value_and_a_field_tag_of_the_goods_system_read_a_good_and_a_trader(sheet):
    system = next(s for s in goods.SYSTEMS)
    file = patternsystem2205.build(system, patternsystem2205.collect(sheet, [system])[system.name], "x")
    assert [row["assets"] for row in file["features"] if row["template"] == "Goods"] == [1]
    assert part(file, "ProductType")["values"] == {"Rice": 1}
    assert part(file, "WorldMarketTradeable")["assets"] == 1 and part(file, "TraderRefill")["assets"] == 1
    assert part(file, "GlobalShared")["assets"] == 0  # a tag no asset carries is listed with no assets


def test_the_trade_system_counts_the_offers_of_a_trader(sheet):
    system = trade.SYSTEMS[0]
    file = patternsystem2205.build(system, patternsystem2205.collect(sheet, [system])[system.name], "x")
    assert part(file, "OfferWeight")["templates"] == {"Trader": 1}
    assert part(file, "TraderAvailability")["values"] == {"OfferOnly": 1}
    assert part(file, "Tradingpool")["assets"] == 1


def test_the_goods_economy_in_the_install(request):
    file = stored("goods-economy")
    goods_row = next(row for row in file["features"] if row["template"] == "Goods")
    assert goods_row["assets"] == 81 and part(file, "WorldMarketTradeable")["assets"] == 5
    assert part(file, "CentralStorageGoods")["templates"] == {"Region": 4}
    assert part(file, "SpawnLogistic")["values"]["BasicNeed1"] == 4


def test_the_trade_routes_in_the_install():
    file = stored("trade-routes")
    assert part(file, "TradeRouteFeedback")["assets"] == 23 and part(file, "Tradingpool")["templates"] == {"Trader": 6}
    assert part(file, "TraderAvailability")["values"] == {"OfferOnly": 13, "RequestOnly": 3}
    assert next(row for row in file["features"] if row["template"] == "TraderouteVehicle")["assets"] == 18
    assert part(file, "=RouteLimit")["assets"] == 0  # named in the engine's lists, used by no asset


def test_the_population_and_the_modules_in_the_install():
    file = stored("population-needs")
    assert next(r for r in file["features"] if r["template"] == "PopulationLevel")["assets"] == 12
    assert part(file, "SatisfactionLevels")["assets"] == 12 and part(file, "ConsumptionNeeds")["assets"] == 12
    modules_file = stored("building-modules")
    assert next(r for r in modules_file["features"] if r["template"] == "ModulePool")["assets"] == 36
    assert part(modules_file, "IsPrimaryModule")["assets"] == 78
    assert part(modules_file, "PrimaryModulesLimit")["templates"]["FactoryBuilding"] == 46


def test_the_science_and_the_unlocks_in_the_install():
    file = stored("science")
    assert next(r for r in file["features"] if r["template"] == "ScienceResearch")["assets"] == 80
    required = part(file, "RequiredResearches_OR")  # 75 researches list their alternatives, 130 entries in all
    assert required["links"]["ScienceResearch/RequiredResearches_OR/*/Research"] == {"asset:ScienceResearch": 130}
    assert part(file, "=UnlockAsset")["assets"] == 10 and part(file, "=ReduceConstructionCost")["assets"] == 0
    file = stored("unlocks-progress")
    assert part(file, "=ActionUnlockAsset")["assets"] > 200 and part(file, "AccountwideLock")["assets"] == 80
    assert {r["template"] for r in file["features"]} >= {"ProgressLevel", "IntermediateLevel", "Trigger"}
