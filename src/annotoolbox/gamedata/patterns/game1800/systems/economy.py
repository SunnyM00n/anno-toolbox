"""The economy and trade systems the games share: the maintenance and the income, the difficulty and the
settlement rights, the trade routes and the traders (docs/system-patterns-1800.md, "The shared systems").
Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "economy",
        "economy",
        "Economy: the maintenance and income categories, the counters, the difficulty and the settlement rights",
        features=(
            SSelector("EconomyFeature"),
            SSelector("EconomyStatisticFeature"),
            SSelector("DifficultyBalancing"),
            SSelector("DifficultySetup"),
            SSelector("SettlementRightsFeature"),
            SSelector("WinLoseFeature"),
            SSelector("PlayerCounterConfig"),
            SSelector("PlayerCounterContextPool"),
            SSelector("GoodValueBalancing"),
            SSelector("MaintenanceBarConfig"),
        ),
        ui_features=(SSelector("StatisticsMenu"),),
        tags=(
            "Maintenance",
            "Maintenances",
            "MaintenanceUpgrade",
            "IncomeCategory",
            "PlayerCounter",
            "SettlementRightsClaimIsland",
            "SettlementRightsSeizeIsland",
            "EconomyRules",
            "MoneyValue",
        ),
        kinds=("feature-economy", "game-setup"),
        facts=(
            "A building's upkeep is a Maintenance block (a list in Maintenances) that upgrades change (MaintenanceUpgrade)"
            " and that an income category (IncomeCategory) groups for the statistics.",
            "The player counters (PlayerCounter, a pool of 151 contexts) are what the quests and the score read; the"
            " settlement rights say what an island may be claimed or seized for (SettlementRightsClaimIsland,"
            " SettlementRightsSeizeIsland).",
        ),
    ),
    SSystem(
        "trade-routes",
        "trade",
        "Trade: the route, contract and passive trade features, the trade ships and the traders",
        features=(
            SSelector("TradeRouteFeature"),
            SSelector("TradeContractFeature"),
            SSelector("PassiveTradeFeature"),
            SSelector("ScenarioItemTradeFeature"),
            SSelector("WorldMarketFeature"),
        ),
        ui_features=(
            SSelector("SessionTradeRoutesScene"),
            SSelector("SessionTradeRouteOverviewScene"),
            SSelector("ActiveTradeScene"),
            SSelector("PassiveTradePopup"),
            SSelector("NegotiationPopup"),
            SSelector("SessionTradeTransferScene"),
        ),
        tags=(
            "TradeRouteVehicle",
            "TradeShipPoints",
            "TradeShipUpgrade",
            "PassiveTradeGoodGenUpgrade",
            "TradePrice",
            "Trader",
            "ActiveTrade",
            "PassiveTrade",
            "ShipTrader",
            "GoodsTrader",
        ),
        kinds=("feature-trade", "unit-trade-ship"),
        facts=(
            "The route and the contract are two features (TradeRouteFeature, TradeContractFeature); the passive trade feature"
            " holds the active trade block too.",
            "A trade ship carries points (TradeShipPoints) that upgrades raise (TradeShipUpgrade); prices are TradePrice"
            " entries and a trader is a ship trader or a goods trader.",
        ),
    ),
)
