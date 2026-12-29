"""The economy kinds of 2205's asset sheet: the goods, the population, and the balancing and feature assets of the economy.

There are no product assets: a ``Goods`` asset maps a GUID to one ``ProductType`` of the engine's list
(``Energy`` and ``Workforce`` among them), and a population level is an asset with its needs.
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "economy"

KINDS = (
    kind("goods-goods", AREA, "a good: one ProductType, with its trade values", "Goods", "ConvertibleGood"),
    kind("goods-population-level", AREA, "a population level with its needs and outputs", "PopulationLevel"),
    kind("goods-population-group", AREA, "a group of population levels", "PopulationGroup"),
    kind("goods-need", AREA, "a basic need and a need category", "BasicNeed", "NeedCategory"),
    kind("economy-fertility", AREA, "a fertility of the ground", "Fertility"),
    kind("economy-module-pool", AREA, "a pool of building modules", "ModulePool"),
    kind(
        "economy-balancing",
        AREA,
        "the balancing assets of the economy: industry lists, shares, bidding, scaling, costs, the simulation",
        "IndustryTypeList",
        "IndustryTypeProductList",
        "NpcEconomyScaling",
        "ShareMarket",
        "AIBidding",
        "ScalingCost",
        "SimpleCost",
        "SimulationFeature",
        "WorldMarketFeature",
        "PlayerCorporation",
        "DifficultyBalancing",
    ),
    kind(
        "economy-espionage",
        AREA,
        "the economic warfare feature and its espionage actions",
        "EconomicWarfareFeature",
        "EspionageFeature",
        "BadRating",
        "Cyberattack",
        "Innovation",
        "Insider",
        "ProductRecall",
    ),
)
