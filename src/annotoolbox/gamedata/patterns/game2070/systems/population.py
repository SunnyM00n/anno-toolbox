"""The population and needs system of 2070's reference sheet: the homes and their tiers, the need categories, the morale caps and the taxes.

2070 calls what players call happiness "morale": no asset holds a happiness number. A home (``ResidenceBuilding``) has a resident
count range and a downgrade, the base game's balancing (the ``DefaultValues`` of ``properties.xml`` and the add-on's
``Balancing`` asset, which adds the Techs' third tier) holds the demand per ware and level, the need categories with their
quotas, the city sizes, the caps a missing need or a disaster puts on the morale, and the taxes. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "population-needs",
        "population",
        "Population and needs: the homes and their resident counts, the demand per ware and need category, the city sizes and"
        " quotas, the morale caps, the taxes and the channels, public buildings and items that change them",
        features=(
            SSelector("ResidenceBuilding"),
            SSelector("Resident"),
            SSelector("TalkingResident"),
            SSelector("MoraleChannel"),
            SSelector("ResourceChannel"),
            SSelector("IslandResidentBuildingsUpgradeItem"),
            SSelector("Balancing"),
            SSelector(
                "DefaultValues",
                "^game:(Balancing/(Demand|Categor|Citysize|Tax|BaseIncome|MaxIncome|MaxMorale|MinMorale|ProductCategory|Residence|"
                "Upgradesystem)|ResidenceBuilding/|PublicBuilding/|Building/BuildingLevel|Upgradable/|"
                "GUIBalancing/(ResidentName|ResidentLevelReachedMessage)|FeedbackBalancing/FeedbackResidentLevelSettings)",
            ),
            SSelector(
                "DefaultValues",
                "^(features:(ResidentBuildingUpgrade/|GlobalUpgrade/(DemandAmount|TaxUpgradePercent|ResidenceUpgradeAmountMaxPercent))|"
                "questconfig:(GetResidentLevel/|Preconditions/ResidentsNeeded|EconomyPreconditions/TaxScrewPerLevel))",
            ),
            SSelector(
                "DataSetItem",
                "^(NeedKind|ResidentSatisfaction|MoraleBlocker|Category|CitySize|ResidentActivity|HouseLevelGUID)/|"
                "^PlayerCounter/(Residents|Unhappy|Eco.*Residents|Tycoon.*Residents|Tech.*Residents)",
            ),
        ),
        tags=(
            "ResidenceBuilding",
            "MinResidentCount",
            "MaxResidentCount",
            "DowngradeGUID",
            "BuildingDemandCategories",
            "BuildingDemandMoralCap",
            "HasInfluenceOn",
            "Demands",
            "DemandAmount",
            "DemandEfficiency",
            "DemandTiming",
            "DemandAmountCategoryFactor",
            "DemandAmountCategoryFactor2",
            "DemandQuoteFactor",
            "DemandQuoteEcoFactor",
            "CategoryQuotes",
            "Citysize",
            "ProductCategory",
            "MaxMorale",
            "MinMorale",
            "MoraleBlocker",
            "TaxData",
            "TaxPerMinuteAnd100Residents",
            "TaxUpgradePercent",
            "ResidenceUpgradeAmountMaxPercent",
            "ResidenceSystemStraightCount",
            "Upgradesystem",
            "PopulateRepeater",
            "AffectedResidentsCountFactor",
            "ResidentBuildingUpgrade",
            "ResidentsPerLevel",
        ),
        kinds=(
            "building-residence",
            "building-public",
            "building-monument",
            "building-propaganda",
            "unit-resident",
            "item-channel",
            "item-island-upgrade",
            "upgrade-global",
            "item-senate",
        ),
        facts=(
            "No asset holds a happiness value (no key says happiness; the dataset ResidentSatisfaction has six words, very_unhappy"
            " to very_happy, and MoraleBlocker, MaxMorale and MinMorale carry the idea): the data holds the demand, the quotas and"
            " the caps, not the number a home shows.",
            "A home is a ResidenceBuilding: 15 records make 14 homes (techs_scientist_residence is stored twice): Ecos"
            " pioneer, villager, builder, creator; Tycoons worker, citizen, executive, leader; Techs laborant, scientist and the"
            " add-on's genius 40000006; three ruins. Resident counts are MinResidentCount and MaxResidentCount (Ecos and"
            " Tycoons 1-8, 9-15, 16-25, 26-40; Techs 1-5, 6-30, 31-50) on 12 records, none on a ruin; DowngradeGUID names the tier"
            " below (a tier-1 home downgrades to its ruin) and Upgradable/UpgradeGUID the tier above.",
            "The need categories are the Category dataset (Food, Drink, Lifestyle, Company, Activity, Information, Participation,"
            " NoCategory); the section Categories lists their members: wares for the first three (Food 6, Drink 5, Lifestyle 6)"
            " and public buildings for the rest (Company 14, Activity 5, Information 5, Participation 4); ProductCategory"
            " gives the category of each ware.",
            "Demand per level and ware is DemandAmount (Ecos 1: Fish 800, Tea 400; Ecos 4: Fish 250, ComfortFood 110, HealthFood"
            " 300, Tea 200, HealthDrink 110, Communicator 160, Holographer 200, HomeRobot 150) weighted by DemandEfficiency, scaled"
            " by DemandAmountCategoryFactor (Food, Drink and Lifestyle 100) and timed by DemandTiming (DemandTime 4000 ms,"
            " ResidentTime 4000 ms, PopulateRepeater 7, DemandHistorySize 40, ProductionFirstWarning 360000 ms); the Techs' third"
            " tier is only in the add-on's Balancing asset (Fish 125, FunctionalFood 80, EnergyDrink 80, CoralExtract 150,"
            " LaboratoryInstruments 300, NeuroImplants 100, BioSuites 45).",
            "CategoryQuotes holds per level and category Needed (a NeedKind: NotNeeded, LevelMaintaining or UpgradeRelevant),"
            " an Efficiency and, per city size (CitySize: Small, ExtraLarge), DowngradeQuote, MinQuote and UpgradeQuote (not every"
            " category names all three); Citysize gives the two resident counts"
            " per level (Ecos and Tycoons 1: 300 and 1000, 2: 600 and 2000, 3: 1500 and 4000, 4: 1000 and 4000; Techs 1: 200 and"
            " 650, 2: 1100 and 2400, and 3: 2500 and 5000 in the add-on); ruins have no row.",
            "Morale is capped by MaxMorale per level through the eight MoraleBlocker words (CriticalMissing, Burning, Infected,"
            " Crime, CrimeVisited, Sandstorm, EnemyMilitary, MoraleDemandMissing): the Ecos 1 caps are CriticalMissing 1,"
            " Burning 1, Infected 2, Crime 2, CrimeVisited 3, Sandstorm 2, EnemyMilitary 2 and MoraleDemandMissing 4; the section"
            " MinMorale holds no row.",
            "Taxes are TaxData per level: TaxPerMinuteAnd100Residents (Credits income for Small and ExtraLarge cities, stored times"
            " 4096: Ecos 1 307200 and 184320), TaxFactor0 and TaxFactor100 (60 and 220), DemandQuoteFactor0, 25, 50, 75 and 100"
            " (30, 60, 100, 160, 250) and DemandQuoteEcoFactor per environmental state; Balancing/DemandQuoteFactor is 100;"
            " BaseIncome and MaxIncome are empty sections.",
            "Growth rules are in small sections: ResidenceUpgradeAmountMaxPercent (Ecos and Tycoons 1: 80, 2: 60, 3: 40; Techs 1: 60),"
            " ResidenceSystemStraightCount (3 for Ecos and Tycoons 3 and 4) and Upgradesystem (MinUpgradeLevel names the public"
            " building a level needs: IntermediateConcertHall, IntermediateCasino and so on; the pauses between upgrades and"
            " downgrades in ms).",
            "Public buildings serve needs through PublicBuilding/BuildingDemandCategories on 26 assets (12 monuments, 9 public"
            " buildings, 3 propaganda buildings, 2 academies) and HasInfluenceOn (the homes they reach); one asset, the broadcasting"
            " station, names BuildingDemandMoralCap neutral, and the properties default is none.",
            "Items and channels change the account: 11 MoraleChannel assets (move-in, demand amount, illness, crime and fire"
            " reduction, max residents, the Techs' influence on the laboratory and academy) and four ResourceChannel assets (three"
            " propaganda, the Tycoons' residence upgrade cost) use ResidentBuildingUpgrade, which is also set on 238 global upgrades,"
            " nine world patron actions and the smog effect item; GlobalUpgrade has DemandAmount, TaxUpgradePercent and"
            " ResidenceUpgradeAmountMaxPercent.",
            "Residents seen on a street are 25 Resident unit assets (male, female and child per tier; the diseased resident) and"
            " ten TalkingResident assets; the quests ask for residents per level (ResidentsPerLevel in nine quests).",
        ),
    ),
)
