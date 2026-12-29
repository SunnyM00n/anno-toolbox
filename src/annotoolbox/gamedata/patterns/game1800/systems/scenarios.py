"""The scenarios and campaign system of 1800's reference sheet: the scenario list, its triggers, badges and workshop,
and the campaign's chapters and objects (docs/reference/asset-patterns.md, "Anno 1800").

The scenario's eco balance is its own system (``eco.py``).
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "scenarios-and-campaign",
        "scenarios",
        "Scenarios and the campaign: the scenario descriptions and their milestone, badge and victory triggers, the "
        "workshop, the campaign's chapters, objects and unlocks",
        features=(
            SSelector("ScenarioInformation"),
            SSelector("ScenarioBalancing"),
            SSelector("ScenarioSelectionMarker"),
            SSelector("ScenarioCurrencyFixer"),
            SSelector("ScenarioWorkshopPackage"),
            SSelector("ScenarioWorkshopItem"),
            SSelector("TriggerScenarioBadge"),
            SSelector("TriggerScenarioProject"),
            SSelector("TriggerScenarioProjectStartupTrigger"),
            SSelector("TriggerVictoryCondition"),
            SSelector("CampaignSetupUnlocks"),
            SSelector("CampaignFeatureUnlock"),
            SSelector("CampaignUncleMansion"),
            SSelector("CampaignQuestObject"),
            SSelector("TriggerCampaign"),
            SSelector("MainQuest"),
        ),
        ui_features=(
            SSelector("ScenarioLoadingScene"),
            SSelector("ScenarioGameOverScene"),
            SSelector("ScenarioWorkshopScene"),
            SSelector("ProfileSelectionScene"),
        ),
        tags=(
            "ScenarioMetaInfo",
            "ScenarioFolder",
            "ScenarioSession",
            "ScenarioType",
            "DefaultGameSetup",
            "DefaultPlayerProfile",
            "ScenarioTexts",
            "ScenarioSelectionUIData",
            "SavegameUIData",
            "ScenarioTrackerStaticHelpEntry",
            "Scenarios",
            "BuildPermits",
            "CampaignBehaviour",
            "CampaignBehaviourType",
            "CampaignChapter",
            "CampaignProgress",
            "QuestMain",
            "CampaignAutoParticipants",
            "CampaignCondition",
            "CampaignQuestPool",
            "CampaignNotification",
            "CampaignNotificationTitle",
            "CampaignRuinRemoved",
            "CampaignPrologue",
            "CampaignEnd",
            "CampaignDescription",
            "CampaignDisabledText",
            "CampaignEnabledText",
            "LockedAssets",
            "UnlockedAssets",
            "AutoSelfUnlock",
            "ConditionIsCampaign",
            "TriggerSetup",
            "ResetTrigger",
        ),
        kinds=("scenario", "progress-unlock", "quest-quest", "quest-trigger", "game-setup", "ui-scene", "ui-popup"),
        facts=(
            "A scenario is a description asset: ScenarioInformation (4 in the base list: the folder, the asset and template"
            " files of its map, a default game setup and player profile, texts, a session, a type, the savegame and selection"
            " interface data, a tracker help entry, a reset popup type) and a selection marker for each (4); one balancing"
            " asset lists them (ScenarioBalancing).",
            "The scenario's content is a separate list that overlays the main one (a scenario folder under data/); the base"
            " list only holds the description, the milestones, badges and workshop (this is why the sheet does not read"
            " the scenario lists; see its Limits).",
            "Milestones and badges are triggers: TriggerScenarioProject (9) and its startup triggers (8) for the milestones,"
            " TriggerScenarioBadge (12) for the badges, TriggerVictoryCondition (6) for the win; all nine"
            " projects unlock themselves (AutoSelfUnlock, a block of 95 assets in all).",
            "The workshop (ScenarioWorkshopPackage 64, ScenarioWorkshopItem 60, a scene) is the scenario's shop: 53 of its"
            " items list build permits. A currency fixer asset handles the scenario's own currency.",
            "The campaign is the story: 85 MainQuest assets (60 with a CampaignProgress, 63 name a chapter), 95 campaign triggers (TriggerCampaign),"
            " 67 campaign quest objects with a behaviour type and 2 uncle mansions; a campaign setup asset locks and unlocks"
            " assets and a campaign feature unlock records the prologue; the profile selection scene holds the campaign's"
            " description and its enabled and disabled texts.",
            "Screens: a loading scene, a game-over scene, the workshop scene and the profile selection.",
        ),
    ),
)
