"""The port systems of 2205's reference sheet: the space ports and the distribution centers of a session.

A session starts with a space port and a distribution center; the port is the gate to trade between sessions and the
center is the free base supply (docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was
run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "spaceports",
        "ports",
        "Space ports: the port of a session in its levels, what an upgrade costs, which sessions it may send to and the"
        " sector that starts with one",
        features=(SSelector("SpacePort"), SSelector("SpacePortMeta"), SSelector("Sector")),
        ui_features=(SSelector("InfoTip", "(?i)space ?port"),),
        tags=(
            "SpacePort",
            "SpacePortLevel",
            "SimulatedUpgrade",
            "UpgradeTarget",
            "UpgradeTime",
            "StartNextUpgradeImmediately",
            "ProductCosts",
            "AllowedDistributionCenter",
            "AllowedTradeRouteDestinations",
            "CanTransferEnergy",
            "StartSpacePort",
            "StartSpacePortUnlock",
            "PercentageTradeFeedbackSpaceport",
            "=SpaceportOccupation",
        ),
        movies=(
            r"StrategicView|SessionSelection|SessionTitle|SessionOvertake|SessionOvertakePopup|RerollConfirmation|Docks|RightClickMenu",
        ),
        kinds=("building-spaceport", "session-sector"),
        facts=(
            "A space port is a SpacePort asset (16) with the Warehouse block (a product capacity of 0: it stores nothing)"
            " and a SimulatedUpgrade block; the levels of one port are separate assets, each pointing at the next"
            " through SimulatedUpgrade/UpgradeTarget (11 of the 16 have a target; the top levels have none).",
            "An upgrade is simulated: it costs goods keyed by product name (ProductCosts/<Product>/Amount) and takes a"
            " time (UpgradeTime); the engine's product list is fixed, so a cost names engine products. The same three"
            " fields are on the bridges and the geysers (33 each) and the orbit base: it is the general upgrade of a"
            " building by level, not a port rule. StartNextUpgradeImmediately is in the schema; no asset sets it.",
            "SpacePort/SpacePortLevel numbers the level (12 of 16 set it); SpacePort/AllowedDistributionCenter is how many"
            " distribution centers the player may build (the schema's words), on every port and on the orbit base.",
            "The sessions a port may send to are a flag set (AllowedTradeRouteDestinations: Earth, Tundra, Arctic, Meta,"
            " Orbit; nine of the twelve that set it add the Moon). CanTransferEnergy is set on the top level of four"
            " ports (the energy-transfer system).",
            "A Sector asset names the level its port gets when the player enters it (StartSpacePort) and the unlock that"
            " switches this automatic upgrade on in the optional sectors (StartSpacePortUnlock).",
            "A military sector effect of the type SpaceportOccupation holds how much of the trade feedback still reaches"
            " the port (PercentageTradeFeedbackSpaceport); the sector effects are their own system.",
            "SpacePortMeta is the port of the meta session (the world map): the block only, no building.",
        ),
    ),
    SSystem(
        "distribution-centers",
        "ports",
        "Distribution centers: the free base supply of a session (Credits, Energy, Workforce by supply level), its"
        " logistic base and its shield",
        features=(SSelector("DistributionBuilding"), SSelector("DistributionCenterMarker")),
        ui_features=(SSelector("InfoTip", "(?i)distribution"),),
        tags=(
            "DistributionCenter",
            "DistributionCenterMarker",
            "ValidForDifficultyDCOutput",
            "NetworkBase",
            "LogisticCapacity",
            "ShieldGenerator",
            "ShieldedRadius",
            "PercentageTradeFeedbackDistributioncenter",
            "AllowedDistributionCenter",
        ),
        movies=(r"ObjectMenuDistribution|OnScreenDCM",),
        kinds=("building-distribution", "building-shield"),
        facts=(
            "A distribution center is a DistributionBuilding (4 assets) with the DistributionCenter and Logistic blocks; a"
            " DistributionCenterMarker (3) is its marker.",
            "Its Factory output list is the base supply: each entry has a Type (Credits, Energy or Workforce), an Amount"
            " and the supply level it is valid for (ValidForDifficultyDCOutput: Plenty, Medium, Spare), so the"
            " difficulty picks the entry that counts.",
            "Logistic/NetworkBase (4 of 4, on no other asset) marks it as the base of the logistic network, and"
            " LogisticCapacity gives the capacity by logistic type, the shape the storage buildings use (14).",
            "Each Region asset names its center (Region/DistributionCenter, 4); two of the four centers carry a"
            " ShieldGenerator block, which is also on the arctic factories, their modules and the geysers (70 assets); the"
            " schema says the shielded radius is where residences may be built on the Moon.",
            "SpacePort/AllowedDistributionCenter limits how many the player may build; a military sector effect holds how"
            " much of the trade feedback still reaches an occupied center (PercentageTradeFeedbackDistributioncenter).",
        ),
    ),
)
