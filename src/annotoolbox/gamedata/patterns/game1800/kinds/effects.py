"""The effect kinds of 1800's asset sheet: the buffs items, titles, festivals and the eco system apply
(docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "effects"

KINDS = (
    kind("buff-guildhouse", AREA, "the effect a guild house item applies", "GuildhouseBuff"),
    kind("buff-townhall", AREA, "the effect a town hall item applies", "TownhallBuff"),
    kind("buff-harbor-office", AREA, "the effect a harbor office item applies", "HarbourOfficeBuff"),
    kind("buff-vehicle", AREA, "the effect a ship item applies", "VehicleBuff"),
    kind("buff-forward", AREA, "an effect that is handed on to another object", "ForwardBuff"),
    kind("buff-festival", AREA, "a festival and the effect it applies", "Festival", "FestivalBuff"),
    kind(
        "buff-other",
        AREA,
        "the effects of a culture building, an influence title and the eco system, and the buff factories",
        "CultureBuff",
        "InfluenceTitleBuff",
        "EcoSystemBuff",
        "BuffFactory",
        "BuffFactoryCulture",
    ),
    kind(
        "effect-container",
        AREA,
        "the container of effects and the tags that exclude each other",
        "EffectContainer",
        "EffectExclusiveTag",
    ),
)
