"""The energy systems of 2205's reference sheet: the energy, the transfer of it between sessions and the workforce.

2205 keeps energy and workforce in one shape: both are goods of the engine's product list with no storage, both are
made by factories and paid by maintenance lists, and both are counted per session (docs/reference/asset-patterns.md, "Anno 2205").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "energy",
        "energy",
        "Energy: the Energy good, the plants and projects that make it, the buildings that pay it, the session's "
        "balance and the signs of a shortage",
        features=(
            SSelector("Goods", "^energy$"),
            SSelector("BasicNeed", "^energy radius$"),
            SSelector("InfoLayerIcon", "Energy"),
            SSelector("NotificationConfiguration", "EnergyMissing"),
            SSelector("EnergyBuilding"),
            SSelector("AstronautCamp"),
            SSelector("InfoBarFrame"),
        ),
        ui_features=(SSelector("InfoTip", "Energy"), SSelector("Icon", "Energy"), SSelector("MenuFrame", "Energy")),
        tags=(
            "=Energy",
            "Energy",
            "EnergyPercent",
            "EnergyTooltip",
            "ValidForDifficultyDCOutput",
            "=ResidentsGenerateEnergy",
            "=EnergyOverlaps",
            "=IsEnergyBalanceNegative",
            "=IsEnergyBuilding",
            "=HasEnergyFromWarehouse",
            "=HasEnergyFromSectorProject",
            "=HasEnergyFromScience",
            "=AboutToBuildEnergyBuilding",
            "=StrategicViewEnergyFilterActive",
            "=EnergyRadius",
        ),
        movies=(r"Globalbar|Infobar|CentralStorage|BuildingsOverview|InfoTip",),
        kinds=("building-energy", "goods-goods", "building-factory", "building-distribution", "ui-infolayer-icon"),
        facts=(
            "Energy is a Goods asset of the product type Energy (no storage, a capacity of 1,000,000): the engine's product"
            " list is fixed, so the good cannot be made by data. Workforce is its twin (the Workforce good).",
            "A building makes energy through its Factory output list (a Type and an Amount per entry): the power plants"
            " (EnergyBuilding, the slot, arctic and moon factories that name Energy as their output) and the sector"
            " projects (BalanceProject).",
            "A building pays energy through its Maintenance lists (ActiveCosts and InactiveCosts: a Type and an Amount per"
            " entry); a building module changes the share (FactoryUpgrade/Maintenance/EnergyPercent).",
            "The distribution center (the warehouse of a session) gives a base supply: its output list holds Credits,"
            " Energy and Workforce for each of three levels (Plenty, Medium, Spare, the difficulty of the supply).",
            "A research makes energy from the residents (ScienceEffectType ResidentsGenerateEnergy); EnergyOverlaps is in"
            " the list of effect types and no asset uses it.",
            "The interface counts the sources apart: the text tags give the session's production, consumption, import,"
            " export and balance and the three free sources (warehouse, sector project, science), and the energy tip"
            " shows a source only when the session has it (HasEnergyFrom...).",
            "A shortage is shown by two icons over a building (Energy missing, Energy critically low), a side"
            " notification (WarningEnergyMissing) and a warning row in the pause tip (IsEnergyBalanceNegative); the"
            " data holds no number for how much a shortage slows a building.",
            "An old radius model is in the data and not used by the plants: an Energy block with a radius, a need"
            " 'energy radius' in each region's public needs, and an Energy entry in the logistic types.",
        ),
    ),
    SSystem(
        "energy-transfer",
        "energy",
        "Energy transfer: the energy routes between sessions, the space port that allows them, the interface of a"
        " route and the limits",
        features=(
            SSelector("SpacePort"),
            SSelector("SpacePortMeta"),
            SSelector("Trigger", "Energy"),
            SSelector("MainQuest", "Energy Transfer"),
            SSelector("Achievement", "energy transfer"),
        ),
        ui_features=(
            SSelector("InfoTip", "Energy Transfer|Energy Route"),
            SSelector("MenuFrame", "Routes"),
            SSelector("WorldMarketFrame"),
        ),
        tags=(
            "CanTransferEnergy",
            "AllowedTradeRouteDestinations",
            "TradeRouteFeedback",
            "=SessionEnergyTransmitting",
            "=IsExportingImportingEnergy",
            "=EnergyTransferButton",
            "=ChangeWorldMarketRouteLimit",
            "=IncreaseWorldMarketRouteDuration",
            "=RouteLimit",
            "=CorporationHasTradeRouteUpkeep",
        ),
        movies=(r"Routes|WorldMarket|WorldMarketNews|ObjectmenuTrader",),
        kinds=("building-spaceport", "session-earth", "session-moon", "session-polar"),
        facts=(
            "A route is the engine's trade route with the Energy product: a standing amount from one session to"
            " another, not a ship. The data holds only the permission and the limits; the amounts are the player's.",
            "The permission is a flag of the space port (SpacePort/CanTransferEnergy), set on the highest level of the"
            " port of each region only; the destinations a port may send to are a flag set of regions"
            " (AllowedTradeRouteDestinations: Earth, Tundra, Arctic, Meta, Moon, Orbit).",
            "A route needs the main quest 'Energy Transfer' first: a trigger on the quest unlocks the 'Energy Routes'"
            " menu frame, and the tutorial highlights the energy transfer button.",
            "Energy cannot be routed to the orbital station or to the world market (an info tip says so for each).",
            "The session's counters keep the transfer apart from the production: SESSION_ENERGY_IMPORT and"
            " SESSION_ENERGY_EXPORT are text tags, and the energy tip shows their rows only while the session imports or"
            " exports (IsExportingImportingEnergy; SessionEnergyTransmitting is in the engine's list of tip conditions"
            " and no asset uses it).",
            "The route limit and the upkeep are corporation values shared with the goods routes (a tip names the upkeep;"
            " the engine's lists also name a RouteLimit reward and research effects on the world-market route limit, and no"
            " asset of this build uses them); an achievement asks for one energy transfer route.",
        ),
    ),
    SSystem(
        "workforce",
        "energy",
        "Workforce: the Workforce good, the residents that make it, the buildings that pay it and the session's balance",
        features=(
            SSelector("Goods", "^workforce$"),
            SSelector("InfoLayerIcon", "Workforce"),
            SSelector("NotificationConfiguration", "WorkforceMissing"),
            SSelector("PopulationGroup"),
        ),
        ui_features=(SSelector("InfoTip", "Workforce"),),
        tags=(
            "=Workforce",
            "Workforce",
            "WorkforcePercent",
            "WorkforceTooltip",
            "ValidForDifficultyWorkforce",
            "ValidForDifficultyDCOutput",
            "=AndroidsGenerateWorkforce",
            "=IsWorkforceBalanceNegative",
            "=HasWorkforceFromWarehouse",
            "=HasWorkforceFromSectorProject",
            "=HasWorkforceFromScience",
            "=FactoryHasWorkforceModule",
        ),
        movies=(r"Globalbar|Infobar|CentralStorage|BuildingsOverview|InfoTip",),
        kinds=("goods-goods", "goods-population-level", "goods-population-group", "building-distribution"),
        facts=(
            "Workforce is a Goods asset of the product type Workforce (no storage), made by the residents: every"
            " population level lists a Workforce output per supply level (ValidForDifficultyWorkforce: Plenty, Medium,"
            " Sparse), beside its Credits.",
            "A building pays workforce through the same Maintenance lists as energy; a module changes the share"
            " (FactoryUpgrade/Maintenance/WorkforcePercent); a research makes workforce from androids.",
            "The distribution center gives a base supply of workforce in the same three levels as energy.",
            "The tip, the counters and the sources follow the energy's shape: production, consumption and balance of the"
            " session and the three free sources (warehouse, sector project, science); a shortage shows the same two"
            " icons (LowWorkforce, WorkforceCritical) and a side notification (WarningWorkforceMissing).",
            "There is no workforce transfer between sessions in the data; only energy has routes.",
        ),
    ),
)
