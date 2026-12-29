"""The trade system of 2070's reference sheet: prices, passive trade, the traders, the merchant fleets and the ship sales.

A ware's base price is a section of the base game's balancing (``game:PriceBalancing/ProductPrices``); the traders are
the third-party characters (their ``PassiveTrade`` block holds the percentages and the stock per progress level, the
``Trader`` block the visit times of the black market trader and the Raider, ``ShipTrade`` the ships they sell) and the
three faction leaders (``MerchantFleet``). Trade routes and the world price have no asset. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "trade",
        "trade",
        "Trade: the base prices and their limits, the trade slots of a warehouse, the third-party traders with their"
        " percentages and stock, the merchant fleets of the leaders, the black market trader and the Raider, the ship"
        " sales and the diplomacy that changes a price",
        features=(
            SSelector("TradingShip"),
            SSelector("BlackMarketShip"),
            SSelector("Submarine", "^Devi_MerchantFleetShip$"),
            SSelector("ThirdPartyWarehouse"),
            SSelector("ThirdpartyTradeUpgrade"),
            SSelector("PriceDumpingAction"),
            SSelector("TradingRouteAgreementAction"),
            SSelector("DiplomacyActionBlockTrade"),
            SSelector("BlackMarketTrader"),
            SSelector("Raider"),
            SSelector("Pirate"),
            SSelector("Rival"),
            SSelector("OilBaron"),
            SSelector("Supporter"),
            SSelector("Aquanaut"),
            SSelector("Scientist"),
            SSelector("Eco Warrior"),
            SSelector(
                "DefaultValues",
                "^game:(PriceBalancing/|Balancing/(MaxPlayerTraderouteCount|ShipValues)$|ThirdPartyTrade/|TradePartner/"
                "|TradingPrice/|Warehouse/TradeMouseRadius$|GlobalUpgrades/ThirdpartyItemSellPrice$"
                "|GUIBalancing/(MaxPassiveTradeSlots|TradeIndicatorConfig|ContextTradeRadius)$)",
            ),
            SSelector(
                "DefaultValues",
                "^ai:(Trader/|MerchantFleet/|PassiveTrade/|ShipTrade/|ShipProduction/Trading|Balancing/TradeReactionsGoldAmount$)",
            ),
            SSelector(
                "DefaultValues",
                "^features:(ThirdpartyTradeUpgrade/|ShipTradeUpgrade/|TradingPrice/"
                "|GlobalUpgrade/Product(Min|Max)PriceUpgradeBase$|DiplomacyUpgrade/CorsairTradeDuration$)",
            ),
            SSelector(
                "DataSetItem",
                "^(TraderouteType|TraderouteEfficiency|WarehousePassiveTradeSizes)/"
                "|^PlayerFlag/DisableTrade$|^PlayerFunction/ActiveTrade$|^BankBook/(Trade|PassiveTrade)$"
                "|^ShipTask/(TradeRoute|ActiveTrade|ProductTrade|UseTradeItem)$|^ThirdPartyReaction/(Enable|Disable)ShipTrade$"
                "|^NewsMessage/Traderoute|^PlayerCounter/(Trade|UsedPriceDumping|UsedTradingrouteAgreement)",
            ),
        ),
        tags=(
            "TradingPrice",
            "BaseGoldPrice",
            "MinTradingPriceFactor",
            "DemandSupplyFactor",
            "PriceCalculatingInterval",
            "TradePartner",
            "CanTradeWithShip",
            "PassiveTradeSlots",
            "PassiveTrade",
            "LevelTradeData",
            "ProductCountAtStart",
            "ItemSlots",
            "ItemsAtStart",
            "PreferredWares",
            "PreferredWareSellPrice",
            "ItemBuyPrice",
            "ItemSellPrice",
            "MerchantFleet",
            "MerchantFleetShip",
            "MerchantFleetStartTime",
            "ProductWeights",
            "RouteDelay",
            "Trader",
            "TraderStartTime",
            "TraderIntervall",
            "TraderLiveTime",
            "TraderShip",
            "ShipTrade",
            "ShipPool",
            "ShipCountPerLevel",
            "ShipSellCooldown",
            "ShipBuyPricePercentage",
            "ShipSellPricePercentage",
            "ShipTradeEnabled",
            "SellShipsPlayerAlreadyOwns",
            "ShipTradeTime",
            "EmptyTraderouteRoundCount",
            "ShipTradingDistance",
            "TradeRateOffset",
            "TradingPlayerProfile",
            "BlockedFunction",
            "ProductMinPriceUpgradeBase",
            "ProductMaxPriceUpgradeBase",
        ),
        kinds=(
            "unit-trading-ship",
            "building-warehouse",
            "building-third-party",
            "building-harbor",
            "ai-character",
            "ai-faction",
            "diplomacy-action",
            "item-economy",
            "upgrade-global",
            "quest-race",
            "ark-ark",
        ),
        facts=(
            "The base prices are one section of the base game's balancing, game:PriceBalancing/ProductPrices: 75 wares, each with"
            " BaseGoldPrice and a MinTradingPriceFactor of 90 (Fish 4, Wood 9, Tools 20, Steel 59, Carbon 115,"
            " Pharmaceuticals 500, BioSuites 1265); the same section names no maximum factor and no BaseHonourPrice, and no"
            " asset holds a MaxTradingPriceFactor or a PassiveTradeBasePriceFactor.",
            "The rest of PriceBalancing is single values: DemandSupplyFactor 2, PriceCalculatingInterval 180,"
            " HitpointsToGoldFactor 200, ManPowerToGoldFactor 10000 and ItemMinPriceFactor and ItemMaxPriceFactor of 80 and"
            " 120 for both Credits and Licences; the world price itself (what a surplus does to a price) is in no asset,"
            " the data holds the factor and the interval.",
            "TradingPrice is a block of 1,386 assets (ships, buildings and items; a ship, a unit or a building carries a"
            " BaseGoldPrice, an item a BasePrice per currency); the three player trading ships are the container ship"
            " (BaseGoldPrice 2500, 6 x 60 t, 900 hit points), the medium trading ship (2000, 4 x 50 t, 400) and the small"
            " one (1500, 300); the oil baron's tanker is 12000 with 8 x 60 t.",
            "A warehouse names its passive trade slots in Warehouse/PassiveTradeSlots on eight assets: the warehouse, its"
            " second and third tier and the three underwater ones hold 2, 4 and 8, the Ecos' Ark 2 and the oil baron's"
            " headquarter 2; GUIBalancing/MaxPassiveTradeSlots is 8, and the Ark of the other factions holds no count.",
            "Ten character templates hold a PassiveTrade block (29 assets; most characters come in Easy, Medium and Hard):"
            " the leaders, the three gurus, the black market trader, Pirates, Rival, Oil Baron, Supporter, Aquanauts,"
            " Scientist and Eco Warrior; all but the gurus have BuyPrice and SellPrice percentages (black market trader 500"
            " and 150, Pirates 85 and 85, Rival 500 and 85, Oil Baron 400 and 125, the others 125 and 125) and a"
            " PreferredWareSellPrice (160 for the black market trader, 125 for the gurus, else 150).",
            "A character's stock is LevelTradeData, always the four levels EarlyGame, MidGame, LateGame and EndGame, each"
            " with a list of products (ProductCount cap, ProductCountAtStart, ProductionTimeMin and Max in ms) and"
            " ItemProductionTimeMin and Max for its items; the Tycoon Leader's EarlyGame lists Tools (cap 40, 20 at start,"
            " every 60 s) and a second ware, the black market trader's lists BuildingModules and Tools (cap 80, 20 at"
            " start); ItemSlots name item pools and ItemsAtStart the first items.",
            "Items have their own percentages (ItemBuyPrice and ItemSellPrice; Pirates 85, Eco Warrior 90, Oil Baron and"
            " Rival 110, black market trader 125); Supporter, Aquanauts, Scientist, the leaders and the gurus hold none.",
            "The black market trader's Trader block says start 2100000 ms (35 minutes), interval 4500000 (75) and live time"
            " 2700000 (45); ai:Trader's own defaults are 60000, 600000 and 360000, and the black market trader's ship is"
            " a BlackMarketShip warehouse (20008, capacity 100, CanTradeWithShip).",
            "The Raider is the other Trader: interval 36000000 ms (10 hours), live time 0, start 12600000 (3.5 hours) in"
            " Medium, 16200000 (4.5) in Easy and 9000000 (2.5) in Hard; the Easy and Hard Raider also name a TraderShip"
            " (20153, 20154).",
            "Three leaders hold a MerchantFleet: Tycoon Leader (ship 20172, start 720000 ms, RouteDelay 900000, 51"
            " ProductWeights), Eco Leader (20173, 540000, 1500000, 40 weights) and Tech Leader (20174, a submarine asset,"
            " 900000, 2400000, 38 weights); a weight is a Buy and Sell percent per ware, and the four levels give ShipCount"
            " 1, 1, 2, 3, SlotCount 4, 6, 8, 8, SlotCapacity 15, 25, 35, 40, BuyBudget 2000, 4000, 8000, 12000 and"
            " SellBudget 300, 600, 1000, 2000 in all three.",
            "MerchantFleet is on 25 assets and holds content on 14; the Tycoon Guru names a ship (20068) and 64 weights, the black market"
            " trader a ship (20007) and 63, with a slot and budget table per level and no ShipCount; the Oil Baron's holds"
            " three weights, the Eco Warrior's none.",
            "ShipTrade sells ships by pool: Pirates pool 2400097 (1, 2, 3, 3 ships per level, cooldown 300000 ms, buy 40"
            " and sell 300 percent), the Aquanauts pool 2400448 (2 at LateGame, 3 at EndGame, 60 and 120), the Raider"
            " pool 2400009 (40 and 200, ShipTradeEnabled 0, 5 at EndGame in Easy), the Eco Leader pool 4490061; the Eco"
            " Warrior has ShipTradeEnabled 0, and the default ai:ShipTrade has no pool and"
            " SellShipsPlayerAlreadyOwns 1.",
            "Diplomacy changes a price: three PriceDumping actions (2028 and 2077 TradeRateOffset 25, 2134 the pirates'"
            " 50), two Tradingroute Agreement actions (a player flag), the Multiplayer Embargo (2039) blocks the player"
            " function ActiveTrade, and three ThirdpartyTradeUpgrade items (40000153-5) take 25 percent off the"
            " Licences item price at the three leaders (TradingPlayerProfile).",
            "Trade routes have no asset: the balancing holds MaxPlayerTraderouteCount 256 and ShipValues"
            " (ShipTradeTime 15000 ms, EmptyTraderouteRoundCount 3, ShipTradingDistance 28), and datasets name the route"
            " types (StrictTimetable, ExactTrade, OneShot) and efficiencies (Low, Medium, High); no asset holds a route, a"
            " price per route or a trade log.",
            "The data holds the percentages, the stock rules, the budgets and the visit times; how a world price falls,"
            " how a slot is served, how the merchants choose a slot and what a ship sale is worth are not in any asset.",
        ),
    ),
)
