"""The trade routes system of the reference sheet: the ships' routes between stations, the traders of the participants
and the passive and active trade (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "trade-routes",
        "trade",
        "Trade routes: the routes of the player's ships between stations, the trade piers and kontors, the traders of "
        "the participants (the active trade) and the goods that sell by themselves (the passive trade)",
        features=(
            SSelector("TradeRouteFeature"),
            SSelector("PassiveTradeFeature"),
            SSelector("PassiveTradeAllGoods"),
            SSelector("TradeBuilding"),
            SSelector("UiConfigActiveTrade"),
            SSelector("KontorFeature"),
        ),
        ui_features=(
            SSelector("TradeRouteScene"),
            SSelector("ObjectMenuTradePier"),
            SSelector("TransferGoodsScene"),
        ),
        tags=(
            "Trader",
            "ItemTrader",
            "ShipTrader",
            "GoodsTrader",
            "IsBarterTrader",
            "TradeBudgets",
            "TradeBudgetsPerDifficulty",
            "TradeDutySlots",
            "TradeDutyShipPresets",
            "TraderDefaultItemRerollCosts",
            "TradeRules",
            "TradeShipRatio",
            "IsAffectedByEmperorTradeEmbargo",
            "IsAffectedByEmperorRerollEmbargo",
            "SectorProjectTrader",
            "TradeRouteVehicle",
            "TradeShipPoints",
            "TradeShipUpgrade",
            "ActiveTradePriceInPercent",
            "AreaPassiveTradeUpgrade",
            "PassiveTradeProfitModifier",
            "PassiveTradeReward",
            "TradePrice",
            "CanBeSoldToTrader",
            "ConditionTradeRouteCount",
            "ConditionActiveTrade",
            "TradeRouteCount",
            "FilterTradeRouteStations",
            "FilterTradeRouteStationCount",
            "FilterTradeRouteTransportationType",
            "FilterTradedGoods",
            "SetupTraderPassiveTradeBudget",
            "SetupTraderPassiveTradeStock",
            "SetupTraderRefillRate",
            "SetupTraderTraderPrices",
            "TraderPassiveTradeBudget",
            "TraderPassiveTradeStock",
            "TraderRefillRate",
            "TraderTradePrices",
        ),
        lua=(r"Trade", r"Trader"),
        kinds=(),
        facts=(
            "No asset is a route: a route is the player's own data in the session (the Lua classes CSessionTradeRoute and"
            " the route manager). The feature asset TradeRouteFeature holds what the engine reads for every route: the"
            " 16 warnings (a warning or a notification each: no ships, no valid pier, goods that do not match, ...),"
            " the default names, the ship to rent (a NavalUnit) and the session lines' texture.",
            "A ship takes part through its TradeRouteVehicle block (15 naval units, with TradeShipPoints) and its"
            " TradeShipUpgrade buffs (118 ship buffs, 11 with ActiveTradePriceInPercent); a route's stations are piers:"
            " the three harbor piers are TradeBuilding assets of the building type Warehouse with the GUI type"
            " TradePier.",
            "One asset, PassiveTradeFeature (named TradeBalancing), holds three blocks: GenericTradeFeature,"
            " PassiveTradeFeature and ActiveTradeFeature; the active trade's embargo, better-price and reroll gates are"
            " UnlockableAssetNamed assets it names, so research and quests switch them (research-and-techs).",
            "A trader is a participant: the third parties and the pirate carry a Trader block (item, ship and goods"
            " traders; offered and preferred goods and offered items, each with an unlock condition; the kontor"
            " building; a budget per difficulty; the duty's slots and ship presets; the reroll costs of the items).",
            "The passive trade is raised by area buffs (AreaPassiveTradeUpgrade, 271; its profit modifier and reward on"
            " 16); the difficulty sets the traders' budget, stock, refill rate and prices and the setup assets take them"
            " per level; every item carries a TradePrice (505).",
            "The panels are scene assets (TradeRouteScene, ObjectMenuTradePier, TransferGoodsScene) and the active trade's"
            " texts (UiConfigActiveTrade) over the Lua classes of the routes, the trade data and the trade pier.",
        ),
    ),
)
