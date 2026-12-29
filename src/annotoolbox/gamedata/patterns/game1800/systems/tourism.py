"""The attractiveness and tourism systems of 1800's reference sheet: what makes an island attractive, and the visitors it
draws (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "attractiveness",
        "tourism",
        "Attractiveness: the island's score from its buildings, nature and events, the named levels, the buffs that raise "
        "it and everything that reads it",
        features=(
            SSelector("AttractivenessFeature"),
            SSelector("AttractivenessPopup"),
            SSelector("CityAttractivenessNewsTracker"),
        ),
        ui_features=(SSelector("AttractivenessConsoleScene"),),
        tags=(
            "Attractiveness",
            "Attractivity",
            "AttractivenessLevel",
            "AttractivenessThreshold",
            "AttractivenessUpgrade",
            "AttractivenessUpgradePercent",
            "AttractivenessPerSetUpgrade",
            "CultureAttractivenessUpgradeKey",
            "BonusAttractiveness",
            "AttractivenessNameMapping",
            "OrnamentAttractiveness",
            "AttractivenessMultiplicatorLimit",
            "AttractivenessMultiplicatorSteepness",
            "AttractivenessPerRuin",
            "AttractivenessNatureBaseMin",
            "AttractivenessNatureBaseMax",
            "AttractivenessNaturePerTile",
            "AttractivenessNatureMinPercent",
            "AttractivenessWarThreshold",
            "AttractivenessWarMin",
            "AttractivenessWarMax",
            "DisasterTourism",
            "DisplayedAttractivenessTypes",
            "AttractivenessNotification",
            "AttractivenessIcon",
            "AttractivenessInfotip",
            "AttractivenessInfoTip",
            "AttractivenessButton",
            "HasAttractiveness",
            "AttractivityDependentMurmur",
            "IslandAttractivityDependentMurmur",
            "AttractivenessConfig",
            "HappinessPerAttractivenessLevelDif",
            "RequiredAttractivenessLevel",
            "CulturalBuildingAttractivenessHigherThan",
            "AttractivenessCheckSpecificBuilding",
            "AttractivenessSessionOrRegion",
            "AttractivenessComparisonOp",
            "IncidentAttractiveness",
            "InsecurityAttractiveness",
            "TopAttractiveness",
            "TotalAttractivenessScore",
            "MostAttractiveIsland",
            "AttractivenessFactor",
            "AttractivenessStatusIncreasedArticle",
            "AttractivenessStatusMaximumReachedArticle",
            "MuseumHighAttractiveness",
            "TouristsHighAttractiveness",
        ),
        kinds=(
            "feature-economy",
            "building-ornament",
            "building-culture",
            "item-culture",
            "item-guildhouse",
            "item-townhall",
            "buff-townhall",
            "ui-popup",
            "ui-scene",
            "newspaper-tracker",
        ),
        facts=(
            "One score per island: AttractivenessFeature (one asset) names 21 levels by a lower threshold, from Hideous"
            " (the lowest integer) and Revolting (-1,000) over Dreary (-100), Fair (100), Pleasant (700) and Attractive"
            " (1,750) to Exquisite (7,600); the level Ordinary, which the palace and the city status lists name, has no"
            " stored threshold (a default is not stored).",
            "The score is a sum over sources. A building's Culture block carries an Attractiveness number (323 assets:"
            " 182 ornaments, 49 campaign objects, 30 harbor attackers, 14 ornament ruins; the heavy factories carry a"
            " negative one, for example -10, next to HasPollution), a tower restaurant 250 and a quest church 400.",
            "TourismFeature names the sources the sum shows (AttractivenessNameMapping: 33 names for the culture, monuments,"
            " factories, incidents, war, ruins, nature, events, the palace, docklands and 15 ornament sets) and tunes"
            " them: each ornament set counts with a limit of 0.2 and a steepness of 0.5 (diminishing returns), a ruin"
            " counts -20, nature 50 to 150 plus 0.0075 per tile, war from a threshold of 90 down to -500 or -5,000.",
            "Buffs add to it: AttractivenessUpgrade (476 assets: 351 culture items, 48 guild house items, 45 town hall"
            " items, 14 town hall buffs), a percent form (6), a bonus per completed culture set and a festival's"
            " BonusAttractiveness.",
            "Readers of the score: the palace's ministries and paragon levels, monument events (needed attractiveness per"
            " reward), the happiness feature (a level difference gives happiness), unlock conditions (a level in a session"
            " or region, or at a specific building), the city status names of the tourism feature, ambient murmurs of the"
            " zoo, the visitor pier and the museum, the highscore and a news tracker (four articles).",
            "The popup shows six cards (culture, nature, events and three negative ones: ruins and military, factories,"
            " war and incidents) and a pollution card that lists up to 100 factories; an island bar button and a"
            " console scene open it.",
        ),
    ),
    SSystem(
        "tourism",
        "tourism",
        "Tourism: the visitors an attractive island draws, the visitor pier, the specialists they bring, and the "
        "restaurants, malls and hotel",
        features=(
            SSelector("TourismFeature"),
            SSelector("VisitorPier"),
            SSelector("VisitorPierColony"),
            SSelector("TowerRestaurant"),
            SSelector("Restaurant"),
            SSelector("Mall"),
            SSelector("ResidenceBuilding7_Hotel"),
        ),
        ui_features=(SSelector("ObjectmenuVisitorHarborScene"),),
        tags=(
            "CitySize",
            "CityStati",
            "CityStatusFluff",
            "VisitorTiers",
            "VisitorCapacity",
            "VisitorShip",
            "VisitorDecreaseRate",
            "VisitorBalanceFactor",
            "VisitorAmount",
            "MaxVisitorMinDeltaPerSecond",
            "MaxIdleTouristsWaitingAtHarbor",
            "MinUnloadingTime",
            "IntervalDuration",
            "SpecialistSpawnProbability",
            "RegionSpecialistPools",
            "SpecialistPools",
            "UnlockableSpecialistPools",
            "SpecialistPoolsThroughSets",
            "TotalUnlockablePoolLikeliness",
            "SpecialistAsset",
            "SpecialistNotification",
            "SpecialistSideNotification",
            "FirstIslandShipArrivalNotification",
            "VisitorHarborMissingNotification",
            "SignificantVisitorIncreaseNotification",
            "SignificantVisitorDecreaseNotification",
            "MinVisitorAmountForHighestVisitorIslandArticle",
            "VisitorHarbor",
            "VisitorHarborUpgrade",
            "VisitorUpgrade",
            "VisitorHarborOverrideSpecialistPoolKey",
            "AttractivityThresholdForVisitorHarbor",
            "TourismAdCampaign",
            "TourismConfig",
            "TourismBuildings",
            "TourismPierBuildings",
            "TourismBusData",
            "TourismBusFeatureBuildingTargets",
            "TourismFeedbackClass",
            "TourismPalaceFactor",
            "TouristSpawnClass",
            "VisitorSpawnClass",
            "VisitorUnitClass",
            "VisitorPerBuilding",
            "SpawnTouristsResidenceRatio",
            "SpawnClassesTourism",
            "IslandTourismPopulationCountConsideredFull",
            "ConsiderIslandVisitorFactor",
            "MinVisitorsCultural",
            "MaxVisitorsCultural",
            "MinVisitorsEventPreparation",
            "MaxVisitorsEventPreparation",
            "MinVisitorsEventRunning",
            "MaxVisitorsEventRunning",
            "VisitorsNoEvent",
            "VisitorsAndCulture",
            "VisitorsSurgeIn",
            "VisitorsDeclineIn",
            "FirstVisitor",
            "SpecialVisitor",
            "OwnsBestVisitorIsland",
            "VisitorArrivalSwitchGroup",
            "CultureSpawnGroup",
            "ProductionBuffScope",
        ),
        kinds=(
            "feature-economy",
            "building-harbor",
            "building-service",
            "building-residence",
            "buff-harbor-office",
            "buff-festival",
            "item-townhall",
            "item-harbor-office",
            "unit-trade-ship",
            "ui-object-menu",
        ),
        facts=(
            "Visitors arrive by ship to the visitor pier (VisitorPier and its colony form: 3 assets, one per area by"
            " BuildingUnique): three ship tiers carry 650, 3,000 and 20,000 visitors (VisitorTiers), the amount follows the"
            " attractiveness (VisitorBalanceFactor 0.06, VisitorDecreaseRate 0.2, at most 2 per second), a ship unloads for"
            " at least two minutes and at most 250 tourists wait at the harbor; an interval of 30 minutes paces the check.",
            "A city size is named by how many of one population level the island houses: TourismFeature gives Village 100,"
            " Port town 150, City 500, Capital 500, Metropolis 1,750, Colony town 200 and Colony 600 (a PopulationLevel"
            " asset each), and 22 rows of city status names over the attractiveness threshold and the size.",
            "Visitors bring specialists: the chance rises with the visitor amount (15 percent at 100 up to 27 at 1,500 and"
            " beyond), the pool depends on the region and the attractiveness level (Fair to the highest), pools unlock"
            " through the sockets of items and through set buffs (a total likeliness of 35); three notifications tell"
            " the player.",
            "Buffs change the harbor: VisitorUpgrade (125 harbor office and festival buffs) and VisitorHarborUpgrade (446"
            " town hall items, harbor office items and buffs, festival buffs); an item key can override the specialist pool.",
            "On the island the tourists are units: the regions' feedback description has a tourism configuration (spawn"
            " classes, the ratio to the residents, the visitor numbers while a monument event prepares, runs and ends,"
            " without an event, and for the culture), and buses link them to the culture buildings.",
            "Restaurants (21), tower restaurants (6, one unique TourismMonument per area, attractiveness 250), department"
            " stores (18) and the hotel (a Residence7 with 500 residents of one population level) are DLC buildings: the"
            " first three are blank recipe buildings with a radius buff factory, industrialized and electrified; the"
            " ambient mood switches by attractiveness and the tourist murmurs name each.",
        ),
    ),
)
