"""Anno 117's regions for the island port: where each keeps its pool islands and what they name most
(island-regions "The regions"; read 2026-11-13). Registered at ``regions`` when the package is imported.
"""

from __future__ import annotations

from ...infra.i18n import N_
from .regions import SRegion, register

_SETS = "data/base/graphics/library/environment/material_sets/"
REGIONS: tuple[SRegion, ...] = (
    SRegion(
        "anno117", "roman", N_("islands.latium"), "Roman", "data/base/provinces/roman/islands/pool",
        _SETS + "roman_materialset_02.xml", "amb_roman_01", "ls_heartlands_01", r"/provinces/roman/",
    ),
    SRegion(
        "anno117", "celtic", N_("islands.albion"), "Celtic", "data/base/provinces/celtic/islands/pool",
        _SETS + "celtic_materialset_02.xml", "amb_celtic_01", "ls_wetlands_01", r"/provinces/celtic/",
    ),
    SRegion(
        "anno117", "egypt", N_("islands.the_nile"), "Roman", "data/dlc03/provinces/egypt/islands/pool",
        "data/dlc03/graphics/library/environment/material_sets/egypt_materialset_01.xml", "amb_egypt_01",
        "ls_egypt_01", r"/provinces/egypt/",
    ),
)  # fmt: skip
# Words a region puts into its assets' names (``regions.plain_name``)
WORDS = ("roman", "celtic", "albion", "latium", "egyptian", "egypt", "ro|", "ce|", "eg|", "lf|")

register("anno117", REGIONS, WORDS)
