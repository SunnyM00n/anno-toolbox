"""The kinds around the game: the participants, the Ubisoft account's rewards, the achievements, the cosmetics, the
scenarios and the multiplayer set-up (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "meta"

KINDS = (
    kind(
        "participant-profile",
        AREA,
        "a participant (the player, a trader, a pirate, a queen) and the messages it sends",
        "Profile_1stParty Human",
        "Profile_1stParty_Scenario_Narrator",
        "Profile_2ndParty",
        "Profile_3rdParty",
        "Profile_3rdParty-PlayerCounter",
        "Profile_3rdParty-PlayerCounterPirate",
        "Profile_3rdParty_ItemCrafter",
        "Profile_3rdParty_ItemCrafter-NoTrader",
        "Profile_3rdParty_NoDiplomacy_NoTrader",
        "Profile_3rdParty_NoTrader_NoInteraction",
        "Profile_3rdParty_NoTrader_NoProperty3rdParty",
        "Profile_3rdParty_Pirate",
        "Profile_3rdParty_Queen",
        "Profile_Virtual_NeverOwnsObjects",
        "PaMSy_Base",
    ),
    kind(
        "account-reward",
        AREA,
        "a product, an action and a reward of the Ubisoft account",
        "UplayAction",
        "UplayProduct",
        "UplayProductPromotion",
        "UplayReward",
    ),
    kind(
        "achievement",
        AREA,
        "an achievement, its balancing and a challenge",
        "Achievement",
        "AchievementBalancing",
        "Challenge",
    ),
    kind("cosmetic", AREA, "a skin, a portrait and a logo of a player", "Skin", "Portrait", "PlayerLogo"),
    kind(
        "scenario",
        AREA,
        "a scenario: its information, ruins, triggers, victory conditions and workshop packages",
        "ScenarioInformation",
        "ScenarioSelectionMarker",
        "ScenarioRuinEco",
        "ScenarioCurrencyFixer",
        "ScenarioWorkshopItem",
        "ScenarioWorkshopPackage",
        "TriggerScenarioBadge",
        "TriggerScenarioProject",
        "TriggerScenarioProjectStartupTrigger",
        "TriggerVictoryCondition",
        "ScenarioBalancing",
        "CampaignUncleMansion",
    ),
    kind(
        "game-setup",
        AREA,
        "the difficulty, the single and multiplayer game and the lobby",
        "DifficultyBalancing",
        "DifficultySetup",
        "SinglePlayerGame",
        "MultiPlayerGame",
        "MultiplayerConfig",
        "Quickmatch",
    ),
)
