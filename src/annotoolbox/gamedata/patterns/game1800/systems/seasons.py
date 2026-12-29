"""The seasons and weather system the games share: the seasons and their pools, the wind, the day and night and
the fog and ice (docs/system-patterns-1800.md, "The shared systems"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "seasons-and-weather",
        "seasons",
        "Seasons and weather: the seasons, the pools they are drawn from, the wind, the day and the night",
        features=(
            SSelector("Season"),
            SSelector("SeasonPool"),
            SSelector("SeasonFeature"),
            SSelector("WeatherFeature"),
            SSelector("RealWindFeature"),
            SSelector("DayNightFeature"),
            SSelector("FogBank"),
            SSelector("IceFloe"),
        ),
        tags=(
            "SeasonEffects",
            "SeasonDuration",
            "SeasonToCheck",
            "SeasonToOverwriteWith",
            "WindMinSlowdownFactor",
            "WindMaxSpeedupFactor",
            "DayNightReaction",
            "AmbientMoodProvider",
        ),
        kinds=("world-season", "world-effect"),
        facts=(
            "A season is an asset (Season, 78) with its effects and duration; a pool (SeasonPool, 7) lists the ones a"
            " region draws from, and a season may check or overwrite another (SeasonToCheck, SeasonToOverwriteWith).",
            "Wind slows or speeds a ship by a factor per ship (WindMinSlowdownFactor, WindMaxSpeedupFactor); things react"
            " to the time of day (DayNightReaction) and buildings carry a mood for the ambient sound (AmbientMoodProvider).",
        ),
    ),
)
