"""The economy system of the reference sheet: the economy balancing, the upkeep and land tax blocks, the money
attribute, the income categories and the bankruptcy rules (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "economy",
        "economy",
        "The economy: money, the upkeep and the land tax, the income categories, the settlement rights, the statistics "
        "and the balance (starting credits, bankruptcy)",
        features=(
            SSelector("EconomyFeature"),
            SSelector("EconomyStatisticFeature"),
            SSelector("DiplomacyImpactMoneyCost"),
            SSelector("WinLoseFeature"),
            SSelector("DifficultyBalancing"),
            SSelector("DifficultySetup"),
            SSelector("PlayerCounterConfig"),
            SSelector("MetaBuff"),
            SSelector("SettlementRight"),
        ),
        ui_features=(
            SSelector("StatisticsMenu"),
            SSelector("GovernorsBarScene"),
            SSelector("ObjectmenuSettlementRightsScene"),
        ),
        tags=(
            "Maintenance",
            "Maintenances",
            "MaintenanceUpgrade",
            "MaintenanceFactorUpgrade",
            "WorkforceMaintenanceFactorUpgrade",
            "AreaMaintenanceUpgrade",
            "MaintenancePerUnitLength",
            "LandTax",
            "LandTaxPerRegion",
            "MeshGraphUpkeep",
            "IncomeCategory",
            "StatisticScreenMoneyCategory",
            "Money",
            "AdditionalMoneyIncome",
            "MetaEconomyBuff",
            "PassiveTradeProfitModifier",
            "SettlementRightsCost",
            "SettlementRightsCostIncreasePercentage",
            "ConstructionCostInPercent",
            "ConditionMaintenance",
            "RisingCosts",
        ),
        lua=(r"Economy", r"Money", r"Maintenance", r"Finance", r"StatisticsGovernance", r"LandTax"),
        kinds=("world-difficulty-preset",),
        facts=(
            "One asset (EconomyFeature) holds the economy's numbers: how fast a factory's productivity rises and falls"
            " (Factories), the missing-workforce warning (thresholds in percent, interval), the saturation tracking"
            " of the population's consumption, the fuel products, the city status notification cooldown and the"
            " construction area sizes (Small to Continental: the tile limit, the land tax per region and the"
            " settlement rights each costs); EconomyStatisticFeature holds the statistics' history interval and"
            " length.",
            "Upkeep is a Maintenance block of a building (a Maintenances list, with an IncomeCategory the statistics"
            " sort it under), changed by buffs: MaintenanceUpgrade (with a factor and a workforce factor) on building,"
            " ship, troop and defence buffs and AreaMaintenanceUpgrade (with LandTax and MeshGraphUpkeep) on area"
            " buffs; a street, a canal, a wall and an aqueduct connector pay per unit of length"
            " (MeshGraphStyle/MaintenancePerUnitLength).",
            "Money is also an attribute: a need gives it (Need/NeedAttributes/Money) and a buff adds it"
            " (BuildingUpgrade/AdditionalAttributes/Money); a meta buff (MetaBuff, 8) has a MetaEconomyBuff block with"
            " extra money income and a percentage on the settlement rights' cost.",
            "The statistics sort every source of income and cost into a category: a building names its category"
            " (IncomeCategory: MilitaryBuildings, Ruins, InfrastructureBuildings, WarShips, PublicServiceBuildings;"
            " StatisticScreenMoneyCategory: Infrastructure) and the statistics menu names the categories"
            " (IncomeCategoryNames).",
            "The balance is the difficulty's: DifficultyBalancing holds a table of levels per setting (taxes,"
            " maintenance, start credits, money bailout, settlement cost, need consumption, goods overflow and more),"
            " each DifficultySetup preset (5) picks a level per setting by name; WinLoseFeature holds the bankruptcy:"
            " the bailout threshold, money and cooldown, the bankruptcy threshold and timer and the warning.",
            "The settlement rights (SettlementRight, 3) have rising costs (RisingCosts); what a right costs per"
            " construction area size is in EconomyFeature (SettlementRightsCost), and meta buffs raise it by a"
            " percentage (SettlementRightsCostIncreasePercentage).",
            "A diplomacy impact can cost money (DiplomacyImpactMoneyCost, 4); loans belong to the diplomacy system and"
            " the trade routes to theirs (PassiveTradeProfitModifier on area buffs is only the economy's side).",
            "The panels are the statistics menu, the governor's bar and the settlement rights' object menu scene over"
            " the Lua classes of the area and meta economy and money managers, the maintenance property and the"
            " statistics' governance data.",
        ),
    ),
)
