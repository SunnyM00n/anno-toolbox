"""The military kinds of 2205's asset sheet (the Orbit and military DLC's balancing)."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "military"

KINDS = (
    kind("military-group", AREA, "a group of military units", "MilitaryGroup"),
    kind("military-difficulty", AREA, "a military difficulty", "MilitaryDifficulty"),
    kind(
        "military-rules",
        AREA,
        "the goods theft of an attack and the military in the sessions",
        "MilitaryGoodsTheft",
        "MilitaryInSessions",
    ),
)
