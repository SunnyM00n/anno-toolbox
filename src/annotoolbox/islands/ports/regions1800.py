"""Anno 1800's regions for the island port: where each keeps its pool islands and what they name most
(island-regions "The regions"; read 2026-11-13). Registered at ``regions`` when the package is imported.
"""

from __future__ import annotations

from ...infra.i18n import N_
from .regions import SRegion, register

REGIONS: tuple[SRegion, ...] = (
    SRegion(
        "anno1800", "cape", N_("islands.cape_trelawney"), "Moderate", "data/dlc01/sessions/islands/pool", "", "Moderate_01",
        "Moderate", r"/moderate_dst_", "SecondaryRegion", "moderate_",
    ),
    SRegion(
        "anno1800", "moderate", N_("islands.old_world"), "Moderate", "data/sessions/islands/pool/moderate", "", "Moderate_01",
        "Moderate", r"/moderate", "PrimaryRegion", "moderate_",
    ),
    SRegion(
        "anno1800", "colony01", N_("islands.new_world"), "Colony01", "data/sessions/islands/pool/colony01",
        "data/config/engine/material_sets/south_america_01.xml", "south_america_caribic_01", "Colony", r"/colony01",
        prefix="colony01_",
    ),
    SRegion(
        "anno1800", "colony02", N_("islands.enbesa"), "Africa", "data/dlc06/sessions/islands/pool",
        "data/config/engine/material_sets/colony02_01.xml", "Colony_02", "Colony02", r"/colony02", prefix="colony02_",
    ),
    SRegion(
        "anno1800", "colony03", N_("islands.the_arctic"), "Arctic", "data/dlc03/sessions/islands/pool",
        "data/dlc03/config/engine/material_sets/arctic_01.xml", "DLC03_01", "Arctic", r"/colony03", prefix="colony03_",
    ),
)  # fmt: skip
# Words a region puts into its assets' names (``regions.plain_name``)
WORDS = ("moderate", "colony01", "colony02", "colony03", "colony", "arctic", "africa", "south_america")

register("anno1800", REGIONS, WORDS)
