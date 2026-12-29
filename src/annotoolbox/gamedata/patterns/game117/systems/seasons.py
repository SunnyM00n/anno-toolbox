"""The season and weather system of the reference sheet: the seasons of a region, their pool, the wind and the ambient
shape the volcano's phases share (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "seasons",
        "seasons",
        "Seasons and weather: the dry and flood seasons, their pool and the region's season config, the wind, and "
        "the ambient and rain fields a season shares with the volcano's phases",
        features=(
            SSelector("Season"),
            SSelector("SeasonPool"),
            SSelector("SeasonFeature"),
            SSelector("WeatherFeature"),
        ),
        tags=(
            "SeasonConfig",
            "SeasonInfotipGuid",
            "EmbankmentSeasonText",
            "EmbankmentSeasonProductivityText",
            "ActionEnableSeasonCycle",
            "GlobalIncidentType",
            "Ambients",
            "PhaseFadeInAmbient",
            "EnvironmentSettings",
            "RainDensity",
            "WindDirection",
            "SpeedFactorAtFavorableWind_MovingStraight",
            "BuffFavorableWindAngle",
            "BuffReduceNegativeWindImpactUpgrade",
        ),
        lua=(r"Season", r"Weather"),
        facts=(
            "A season is a Season asset (2: DrySeason and FloodSeason) with its duration, its ambients (a list of ambient"
            " assets with a blend duration and a start offset), its effects (a list of effect assets per affected"
            " profile), the river height and how long the river takes to change, and an activation notification.",
            "A region takes part through its SeasonConfig, and the SeasonFeature's SeasonConfig names the default"
            " SeasonPool; the pool lists its seasons in order with a start season, its duration and whether the cycle"
            " loops after the last. A story line can switch the cycle on (ActionEnableSeasonCycle, 4 story lines).",
            "The weather asset is WeatherFeature, which holds only an empty WindFeature block in this build; the wind"
            " is data on the ships (the Wind block of Movement: speed factors at favourable and unfavourable wind, going"
            " straight and in a turn) and on ship buffs (the favourable angle, less impact of bad wind).",
            "The volcano's phases (the incidents system holds them) share the ambient shape of a season: a list of"
            " ambients with a fade, an environment setting and a rain density; a season or a phase is the way data sets"
            " the sky, the rain and the sound of the session.",
            "Seasons have no panel of their own: the governors bar and the area productivity scene name an info tip and"
            " text for them (SeasonInfotipGuid, EmbankmentSeasonText).",
        ),
    ),
)
