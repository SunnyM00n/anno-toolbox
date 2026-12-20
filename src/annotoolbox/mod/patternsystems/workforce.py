"""The workforce and the city status of the reference sheet (docs/reference/asset-patterns.md,
"Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "workforce",
        "workforce",
        "Workforce: the goods that are people, how a population level connects to one, the buildings that need it, "
        "the buffs that change it and the panel's display order",
        features=(SSelector("UIConfigWorkforce"),),
        tags=(
            "ConnectedWorkforce",
            "PopulationToWorkforceFactor",
            "IsWorkforce",
            "Workforce",
            "WorkforceGUID",
            "AdditionalWorkforces",
            "ReplaceWorkforce",
            "OldWorkforce",
            "NewWorkforce",
            "WorkforceModifierInPercent",
            "WorkforceMaintenanceFactorUpgrade",
            "NeededWorkforceAmount",
            "ShowLowWorkforceInfolayer",
            "LoadingSpeedWillBeAffectedByWorkforce",
            "WorkforceFactor",
            "WorkforceTotal",
            "WorkforceDelta",
            "MissingWorkforce",
            "WorkforceThresholdInPercent",
            "EmergencyWorkforceThresholdPercent",
            "LowWorkforce",
        ),
        lua=(r"Workforce",),
        kinds=("goods-product", "goods-population-level"),
        facts=(
            "A workforce is a Product with IsWorkforce (14 of them); a PopulationLevel names the one it provides"
            " (ConnectedWorkforce) and how much per resident (PopulationToWorkforceFactor).",
            "A building asks for workforce through its Maintenance list (a Product and an Amount per entry; the product"
            " is the workforce good); a buff changes the amount (WorkforceModifierInPercent,"
            " WorkforceMaintenanceFactorUpgrade), adds workforces (AdditionalWorkforces) or swaps one for another"
            " (MaintenanceUpgrade/ReplaceWorkforce with OldWorkforce and NewWorkforce).",
            "An area buff can add workforce to the whole area (a Workforce list under AreaMaintenanceUpgrade, 31 buffs).",
            "Workforce also reaches the military: the unit feature's morale config has a LowWorkforce threat, and a"
            " monument event names the workforce amount it needs (NeededWorkforceAmount).",
            "The economy feature holds the shortage thresholds (MissingWorkforce, WorkforceThresholdInPercent,"
            " EmergencyWorkforceThresholdPercent); the player counters hold the totals (WorkforceTotal, WorkforceDelta).",
            "The panel is UIConfigWorkforce (one asset): the display order of the 14 workforces and the text style.",
        ),
    ),
    SSystem(
        "city-status",
        "workforce",
        "City status: the 105 levels a city reaches, what each does to the attributes, the incident intervals and the "
        "military takeover, and what reads the level",
        features=(SSelector("CityStatus"),),
        tags=(
            "CityStatus",
            "CityStatusName",
            "IncidentInterval",
            "AssemblySeatPrice",
            "MilitaryTakeoverResilience",
            "AttributeEffectsRoman",
            "AttributeEffectsMixed",
            "AttributeEffectsRegional",
            "ConditionCityStatus",
            "TargetCityStatus",
            "CityStatusFeature",
            "CityStatusList",
            "CityStatusNotificationCooldown",
            "CityStatusLevel",
            "NegativeCityStatusAttributes",
            "SetupNegativeCityStatusAttributes",
            "MinCityStatus",
            "MinimumMajorIncidentCityStatus",
            "CityStatusInfoTip",
            "IsCityStatusNotification",
        ),
        lua=(r"CityStatus",),
        facts=(
            "A city status is a CityStatus asset (105, named by region and level, for example 'City Status Roman 01');"
            " the economy feature lists them per region (CityStatusFeature, a CityStatusList for Roman, Celtic and"
            " Egyptian) in the order a city climbs.",
            "A level sets the attribute effects (AttributeEffectsRoman, AttributeEffectsMixed and"
            " AttributeEffectsRegional, one value per attribute: belief, fire safety, happiness, health, knowledge,"
            " prestige), the interval of each incident (IncidentInterval: disease, fire, inferno, plague), the price of"
            " an assembly seat and the resilience against a military takeover.",
            "What reads the level: triggers, achievements and story lines (ConditionCityStatus, TargetCityStatus,"
            " 22 assets), the difficulty setups (the negative attributes, the incident interval factor, the minimum"
            " status of a major incident), the visitors feature and the notification configuration.",
        ),
    ),
)
