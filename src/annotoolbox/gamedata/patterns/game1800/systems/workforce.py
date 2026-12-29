"""The workforce system of 1800's reference sheet: the goods that are people, what a population produces, the buildings
that need them, the workforce transfer, the workforce menu and the research crafting that takes a workforce.

(docs/reference/asset-patterns.md, "Anno 1800".)
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "workforce",
        "workforce",
        "Workforce: the goods that are people, how a population level produces them, the buildings that need them, the "
        "buffs that change it, the transfer between islands and the menu that spreads it",
        features=(
            SSelector("WorkforceConnector"),
            SSelector("WorkforceTransferFeature"),
            SSelector("AirshipPlatformModuleWorkforceTransfer"),
        ),
        ui_features=(SSelector("WorkforceMenu"), SSelector("WorkforceConsoleScene")),
        tags=(
            "IsWorkforce",
            "CanUseWorkforceTransfer",
            "PopulationOutputs",
            "LowWorkforceInfolayer",
            "CriticalWorkforceInfolayer",
            "WorkforceAmountFactor",
            "CanRequestAdditionalWorkforce",
            "CanBeAffectedByAdditionalWorkforce",
            "RangeIncreasePerHundredAdditionalWorkforce",
            "WorkforceAmountUpgrade",
            "WorkforceModifierInPercent",
            "ReplacingWorkforce",
            "NeededWorkforceAmount",
            "MaxUsableWorkforceAmount",
            "MissingWorkforce",
            "WorkforceThresholdInPercent",
            "WorkforceTransfer",
            "WorkforceTransferShip",
            "WorkforceData",
            "WorkforceGUID",
            "WorkforceValue",
            "WorkforceList",
            "BoostableFactories",
            "SliderScaleOvertime",
            "SliderScaleStress",
            "DistributionWorkforce",
            "SetupDistributionWorkforce",
            "MinimumWorkforceAmount",
            "MaximumWorkforceAmount",
            "ItemCraftingWorkforce",
            "WorkforceStressIcon",
            "LowWorkforceIcon",
            "CriticalWorkforceIcon",
        ),
        kinds=("good-product", "population-group", "building-simple", "unit-airship"),
        facts=(
            "The research centre uses workforce as a cost: a Godlike item is crafted over a time that falls between a minimum"
            " and a maximum amount of workforce (Godlike/CraftingConfig, 11 assets, and ItemCraftingWorkforce in the research"
            " feature); a monument event needs workforce (NeededWorkforceAmount, MaxUsableWorkforceAmount: 18 events).",
        ),
    ),
)
