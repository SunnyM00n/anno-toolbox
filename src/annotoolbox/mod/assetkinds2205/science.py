"""The science kinds of 2205's asset sheet: the research, its effects and the sector effects that work the same way.

An effect is a bundle of upgrade blocks (``FactoryUpgrade``, ``PopulationUpgrade``, ``ModuleLimitUpgrade`` ...) that the
corporation, a building or a sector receives (docs/reference/asset-patterns.md, "Anno 2205").
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "science"

KINDS = (
    kind("science-research", AREA, "a research of the science tree", "ScienceResearch"),
    kind("science-effect", AREA, "the corporation-wide effect of a research", "ScienceEffect", "ScienceVehicleEffect"),
    kind("science-building-effect", AREA, "the effect of a research on a building", "ScienceBuildingEffect"),
    kind("science-dominance-effect", AREA, "an effect of the dominance of a corporation", "DominanceEffect"),
    kind(
        "science-sector-effect",
        AREA,
        "an effect on a sector: permanent, temporary or military",
        "PermanentSectorEffect",
        "TemporarySectorEffect",
        "MilitarySectorEffect",
    ),
    kind("science-upgrade-pool", AREA, "a pool of upgrades", "UpgradePool"),
)
