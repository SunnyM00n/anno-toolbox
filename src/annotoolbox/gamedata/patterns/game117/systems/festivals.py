"""The festivals system of the reference sheet: the festival, its decisions, the parades and the beliefs' festival lists
(docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "festivals",
        "festivals",
        "Festivals: the festival assets, the decisions taken at one, the parades and the wagons, and the festival lists "
        "of the beliefs",
        features=(
            SSelector("Festival"),
            SSelector("FestivalDecision"),
            SSelector("Parade"),
            SSelector("FestivalFeature"),
        ),
        tags=(
            "Festivals",
            "Festival",
            "DeityFestivals",
            "ReplaceFestivalByCurrentChosenDeityFestival",
            "FestivalDecision",
            "FestivalEffects",
            "Parade",
            "ParadeFeedback",
            "ParadeTrainConfig",
            "AreaFestivalAttributeUpgrade",
            "PreventFestivals",
            "AutoAcceptFestivals",
            "ConditionFestivalActive",
            "ActionStartFestival",
            "MonumentEventStartedFestival",
            "FestivalEffectDurationPercentageUpgrade",
            "BuffFestivalDuration",
        ),
        lua=(r"Festival", r"Parade"),
        kinds=(),
        facts=(
            "One configuration asset (FestivalFeature) lists the festivals: per region and per attribute (Region/<region>/"
            "Attributes/<attribute>/Festivals, a list of Festival links), the festival of each patron (DeityFestivals:"
            " patron and festival, eleven) and the festivals the Colosseum and the Hippodrome start; it also names the"
            " notifications for a festival started, ended and an item won.",
            "A Festival asset (21) holds its duration, the feedback duration after it, the effects it gives (FestivalEffects),"
            " the item reward pool, the decision (FestivalDecision, 20 of 21) and the parade it shows (ParadeFeedback, all)."
            " ReplaceFestivalByCurrentChosenDeityFestival is set on one festival, which stands in for the chosen"
            " patron's.",
            "A FestivalDecision (23) is a Decision asset with options, a decision screen and a governor request: the"
            " player's choice when the festival starts.",
            "A Parade (22) lists its segments (the rider groups, among them one per patron), the buildings it may start from"
            " (PreferredSpawnBuildings: public services, temples, recruitment, aqueduct distributors, villas) and the"
            " decoration it puts on a building (a StandaloneIncidentEffectConfiguration).",
            "Others take part: 271 area buffs carry AreaFestivalAttributeUpgrade, 2 area buffs the festival effect"
            " duration; the volcano's phases carry PreventFestivals (3); a quest sequence starts a festival (ActionStartFestival),"
            " an item boost asks for an active one (ConditionFestivalActive); the account settings can accept festivals"
            " automatically.",
            "The panels read three Lua classes (the area festival manager, the festival banner and a virtual space).",
        ),
    ),
)
