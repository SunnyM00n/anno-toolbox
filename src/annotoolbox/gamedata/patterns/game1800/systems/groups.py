"""The systems of 1800's reference sheet for the asset groups no mechanism owns: construction, ambient life, traffic
feedback, account and setup, help and tips, interface assets, texts and audio
(docs/system-patterns-1800.md, "What no system covers yet"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "construction",
        "construction",
        "Construction: what the build menu lists besides the production buildings, the ornaments, streets, bridges and"
        " work areas",
        features=(
            SSelector("OrnamentalBuilding"),
            SSelector("OrnamentalBuildingRuin"),
            SSelector("HarborOrnament"),
            SSelector("OrnamentalNotes"),
            SSelector("Street"),
            SSelector("StreetBuilding"),
            SSelector("BridgeBuilding"),
            SSelector("WorkArea"),
            SSelector("WorkAreaSlot"),
            SSelector("WorkAreaRiverBuilding"),
            SSelector("WorkAreaRiverSlot"),
        ),
        kinds=("building-ornament", "building-street", "building-work-area"),
        facts=(
            "An ornament (OrnamentalBuilding, 926; HarborOrnament, 84) is a building with a cost and a mesh and no production;"
            " a ruin (OrnamentalBuildingRuin) stands for one that fell.",
            "Streets and bridges are assets of their own (Street, StreetBuilding, BridgeBuilding); the work areas are the"
            " spaces a building claims on the ground or on a river (WorkArea, WorkAreaRiverBuilding).",
        ),
    ),
    SSystem(
        "ambient-life",
        "units",
        "Ambient life: the residents who walk the streets and the animals, birds and fish that an island shows",
        features=(
            SSelector("Inhabitant"),
            SSelector("Bird"),
            SSelector("Fish"),
            SSelector("FishShoal"),
            SSelector("Flock"),
            SSelector("Herd"),
            SSelector("LandAnimal"),
            SSelector("ThreeHeadedAnimal"),
            SSelector("AnimalGlobalDesc"),
            SSelector("AnimalSessionDesc"),
        ),
        kinds=("unit-resident", "unit-animal"),
        facts=(
            "An Inhabitant (372) is a person who walks the island; the animals are single (LandAnimal, Bird, Fish) or in a"
            " group (Herd, Flock, FishShoal) and a description per session says where they live (AnimalSessionDesc).",
        ),
    ),
    SSystem(
        "feedback-traffic",
        "units",
        "Traffic feedback: the people and the carts on the streets and the objects that show a building at work",
        features=(
            SSelector("FeedbackUnitClass"),
            SSelector("TrafficFeedbackUnit"),
            SSelector("ThirdpartyFeedback"),
            SSelector("FeedbackVehicle"),
            SSelector("FeedbackVehiclePatrol"),
            SSelector("FeedbackVehicleWithTrailer"),
            SSelector("FeedbackObject"),
            SSelector("FeedbackBuildingGroup"),
            SSelector("FeedbackDescription"),
            SSelector("FeedbackParametersGlobal"),
            SSelector("FeedbackSessionDescriptionOverwritable"),
            SSelector("InteractionFeedback"),
            SSelector("CollectableFeedback"),
            SSelector("CollectableFeedbackWithPropRemoval"),
            SSelector("IncidentResolverFeedbackObject"),
            SSelector("QuestObjectFeedback"),
        ),
        kinds=("unit-feedback", "feedback-object"),
        facts=(
            "The units on the streets (TrafficFeedbackUnit, 603; FeedbackUnitClass, 200) are what shows that a building works;"
            " a building names the groups (FeedbackBuildingGroup) it feeds, and the third parties have their own"
            " (ThirdpartyFeedback).",
        ),
    ),
    SSystem(
        "account-and-setup",
        "meta",
        "Account and setup: the store's products and rewards, the achievements, the cosmetics",
        features=(
            SSelector("UplayAction"),
            SSelector("UplayProduct"),
            SSelector("UplayProductPromotion"),
            SSelector("UplayReward"),
            SSelector("Achievement"),
            SSelector("AchievementBalancing"),
            SSelector("Challenge"),
            SSelector("Skin"),
            SSelector("Portrait"),
            SSelector("PlayerLogo"),
        ),
        kinds=("account-reward", "achievement", "cosmetic"),
        facts=(
            "The store and the account service name their products and rewards as assets (UplayProduct, 86; UplayReward, 34;"
            " UplayAction, 110); skins (131) and player logos (73) are cosmetics, and achievements and challenges are assets"
            " with a text and a picture.",
        ),
    ),
    SSystem(
        "help-and-tips",
        "texts",
        "Help and tips: the info tips, the static help topics and the marks of the tutorial",
        features=(
            SSelector("InfoTip"),
            SSelector("InfoTipBalancing"),
            SSelector("StaticHelpTopic"),
            SSelector("StaticHelpConfig"),
            SSelector("TutorialUiElement"),
        ),
        kinds=("help-topic",),
        facts=(
            "An info tip (InfoTip, 995) is a text with a picture that a scene shows; a static help topic (33) is a page of"
            " the help, and a tutorial mark (TutorialUiElement, 22) points at an element of the interface.",
        ),
    ),
    SSystem(
        "interface-assets",
        "ui",
        "Interface assets: the icons, the info layer icons and the mouse and gamepad cursors",
        features=(
            SSelector("Icon"),
            SSelector("InfoLayerIcon"),
            SSelector("MouseCursor"),
            SSelector("GamepadCursor"),
            SSelector("GamepadVibrationEffect"),
        ),
        kinds=("ui-icon", "ui-cursor"),
        facts=(
            "An icon (Icon, 722) names a picture file with its size; the widget files and the other assets refer to it by"
            " GUID. The cursors (MouseCursor, 72; GamepadCursor, 15) are assets of the same kind.",
        ),
    ),
    SSystem(
        "texts",
        "texts",
        "Texts: the text lines, the pools a speaker picks from and the texts that are not localised",
        features=(SSelector("Text"), SSelector("TextPool"), SSelector("NoLocaText"), SSelector("TextSourceFormatting")),
        kinds=("text-line",),
        facts=(
            "A text (Text, 26,843) holds the words per language; every other system names its texts by GUID, so the count"
            " says how much the game says, not how a system uses it.",
        ),
    ),
    SSystem(
        "audio",
        "texts",
        "Audio: the sounds, the spoken texts, the sound banks and the sound settings",
        features=(
            SSelector("Audio"),
            SSelector("AudioText"),
            SSelector("AudioSpots"),
            SSelector("SoundBank"),
            SSelector("WwiseTrigger"),
            SSelector("SessionSoundConfig"),
            SSelector("GlobalSoundBankConfiguration"),
            SSelector("GlobalSoundEventConfig"),
            SSelector("MetaSoundConfig"),
            SSelector("MusicSoundConfig"),
            SSelector("UISoundConfig"),
            SSelector("VisualSoundEmitter"),
            SSelector("Video"),
        ),
        kinds=("audio-line", "sound-config"),
        facts=(
            "A sound (Audio, 22,600) and a spoken text (AudioText, 15,464) are assets that point at the sound files; the"
            " banks, the triggers and the per-session and music settings (SoundBank, WwiseTrigger, MusicSoundConfig) say"
            " which sounds are loaded and played.",
        ),
    ),
)
