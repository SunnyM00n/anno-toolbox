"""The disaster kinds of 2070's asset sheet: the disasters, their components and the weather.

A disaster is an asset that names its components; the storm, the tornado and the tsunami are objects of the weather
(docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "disasters"

KINDS = (
    kind("disaster-disaster", AREA, "a disaster: the rules of when it strikes and what it does", "Disaster"),
    kind("disaster-component", AREA, "a part of a disaster: an effect, a spawn, a damage", "DisasterComponent"),
    kind(
        "disaster-weather",
        AREA,
        "a weather object: a storm, a tornado, a tsunami, an EMP",
        "Storm",
        "Tornado",
        "Tsunami",
        "Weather",
        "EMP",
    ),
)
