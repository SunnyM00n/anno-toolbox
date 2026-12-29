"""The council system of 2070's reference sheet: the Senate's votes, the propaganda channels and the World Council's actions.

A ``Voting`` asset asks a question and offers three ``SenateEffect`` assets (one per faction), each naming the global
upgrades it switches on; a ``PropagandaBuilding`` offers channels (``MoraleChannel``, ``ResourceChannel``) that change
what its residents do; the three ``FactionGuru`` assets list the four patron actions of the World Council. The base game's
balancing holds the vote multipliers and the morale blockers. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

PATRON_NAMES = r"^(Eco|Tycoon|Tech)PatronAction\d"

SYSTEMS = (
    SSystem(
        "council",
        "council",
        "Council: the Senate's votes and effects, the propaganda buildings and their channels, the World Council's patron"
        " actions and the balancing of the vote multipliers and the morale blockers",
        features=(
            SSelector("Voting"),
            SSelector("SenateEffect"),
            SSelector("PropagandaBuilding"),
            SSelector("MobilePropagandaBuilding"),
            SSelector("MoraleChannel"),
            SSelector("ResourceChannel"),
            SSelector("BuildingUpgradeGlobal", "^GenerateShield$"),
            SSelector("BuildingUpgradeWorldPatron", PATRON_NAMES),
            SSelector("UnitUpgradeWorldPatron", PATRON_NAMES),
            SSelector("WorldPatronDiplomacyPreconditions"),
            SSelector("WorldPatronMarketPower"),
            SSelector("CreateLicenseItem", PATRON_NAMES),
            SSelector(
                "DefaultValues",
                "^(game:(Propaganda/|Balancing/(VoteMultiplier|MaxMorale|MinMorale|WorldPatron))"
                "|features:(Voting|SenateEffect|Channel)/|ai:WorldPatron/|features:MaintenanceCostUpgrade/ChannelEnergyCostUpgrade$)",
            ),
            SSelector("DataSetItem", "^MoraleBlocker/"),
        ),
        tags=(
            "VotingQuestion",
            "VotingChoices",
            "ItemEffects",
            "EffectDescription",
            "VoteMultiplier",
            "Propaganda",
            "Channels",
            "ChannelDescription",
            "ChannelTooltip",
            "ShowEffectBuff",
            "ChannelEnergyCostUpgrade",
            "MoraleBlocker",
            "MaxMorale",
            "MinMorale",
            "PopulateRepeater",
            "WorldPatron",
            "PatronActions",
        ),
        kinds=(
            "item-senate",
            "item-channel",
            "building-propaganda",
            "upgrade-world-patron",
            "upgrade-global",
            "ai-faction",
            "diplomacy-world-patron",
        ),
        facts=(
            "19 Voting assets each hold a question text and exactly three choices; every choice names a"
            " SenateEffect, 57 in all, three per vote in the faction order Eco, Tycoon, Tech; 10 of the 19 votes set"
            " Enabled to 0, the property default of Enabled is 1.",
            "A SenateEffect holds no numbers: ItemEffects lists one item (25 effects) or two (32 effects) and an"
            " EffectDescription text; the items are global upgrades and the upgrade items of the islands and vehicles"
            " (production, building, global, vehicle, military, unit-limit and build-cost items).",
            "15 channels: 11 MoraleChannel and 4 ResourceChannel assets, 5 per faction, each with a Channel block (video,"
            " description text, preview picture) and, from the second channel on, an IntermediateLevelNeeded, a"
            " MaintenanceCost (30, 45 or 95) and an EnergyCost of 8; the first channel of a faction (Propaganda: 9002,"
            " 9003, 9004) carries none of these and sets ShowEffectBuff to 0 on three assets.",
            "What a channel does sits in the upgrade blocks it carries: ResidentBuildingUpgrade (PopulateRepeater -50"
            " percent, DemandAmountCategoryFactor2 -15 percent, MinResidentCount and MaxResidentCount +12 percent,"
            " AffectedResidentsCountFactor 25 percent), DisasterDecreaseProbability 100 for Disease, Crime or Fire and"
            " ResourceUpgrade (a 5 percent credit income, UpgradeCostFactor -50 percent); its Upgrade block lists the"
            " target residence assets of one faction.",
            "Three PropagandaBuilding assets (ministry_of_truth for the Tycoons, education_network for the Ecos,"
            " broadcasting_station for the Techs) each list 5 channels in Propaganda/Channels; the mobile shield generator"
            " (MobilePropagandaBuilding) lists one, GenerateShield, a BuildingUpgradeGlobal with a shield energy and"
            " regeneration.",
            "The three FactionGuru assets list four patron actions each in WorldPatron/PatronActions: 12 actions, built on"
            " five templates (BuildingUpgradeWorldPatron 7, UnitUpgradeWorldPatron 2, WorldPatronDiplomacyPreconditions 1,"
            " WorldPatronMarketPower 1, CreateLicenseItem 1) and each with an ActivationCost of 50 to 400 Licences.",
            "A patron action holds an Item block with EffectDuration and Cooldown in ms: EcoPatronAction01 runs 2700000 and"
            " cools down 5400000; the two B companions (named in the AdditionalItemEffects of TechPatronAction04 and 03) hold no"
            " duration, cooldown or cost, and the test action (TestWorldPatronAction, in no list) only a duration of 60000.",
            "The balancing holds VoteMultiplier (Eco, Tycoon, Tech, each with an ActivationGuid and a Multiplier of 10),"
            " WorldPatron (the profile of each faction's patron), MaxMorale (the MoraleBlocker values per residence level,"
            " MoraleDemandMissing 4 or 3) and an empty MinMorale; MoraleBlocker is also a dataset of 8 items (CriticalMissing,"
            " Burning, Infected, Crime, CrimeVisited, Sandstorm, EnemyMilitary, MoraleDemandMissing).",
            "No asset holds the week's bill, the voting result or the president's term: the data has the votes and their"
            " effects, not which vote runs when or who won.",
        ),
    ),
)
