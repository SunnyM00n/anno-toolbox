"""The bands a project's GUID range is cut into: one per Anno 117 system, from a fixed table (nothing is saved).

``project_bands(first, last)`` gives the ``SBandTable`` of a range; ``band_of_template(template)`` names the band an
asset of that template belongs in, from the systems list (``gamedata/systemlist``). ``CRangeAllocator.get(key,
band=...)`` numbers a new asset in its band, and ``mod lint``'s G10 (``modlintbands``) advises on one that lies in
another. The advice is for every user's mod; a program that owns a mod registers its own table for it at
``features.GUID_RANGES`` (docs/tool-suite.md, "GUID ranges").
"""

from __future__ import annotations

from ..gamedata import systemlist
from .guidrange import SBandTable, split_bands

OTHER = "other"  # the band of an asset whose template no system lists: everything after the systems' bands
BAND_SLOTS = (
    64  # [I] each system's band is a 64th of the range, so the table can grow by 30 systems without moving a band
)
# One band per system of the systems list, in this order, then the islands. The order is part of the bands' derivation:
# append at the end, never insert or reorder (tests/mod/test_guidbands.py pins it); a system the list gains needs a
# name here. [I] equal shares: no 117 value or rule gives the systems different sizes
SYSTEM_BANDS = (
    "aqueducts",
    "city-status",
    "construction-ai",
    "crafting",
    "diplomacy-ai",
    "diplomacy",
    "economy",
    "faith",
    "festivals",
    "incidents",
    "irrigation",
    "item-sockets",
    "items",
    "military-ai",
    "military",
    "notifications",
    "participants",
    "population-needs",
    "production",
    "quest-objectives",
    "quest-sequences",
    "research-and-techs",
    "romanization",
    "seasons",
    "storage-logistics",
    "story-lines",
    "trade-routes",
    "workforce",
    "islands",
    "build-permits",
    "monument-events",
    "monuments",
    "world-and-sessions",
)


def project_bands(first: int, last: int) -> SBandTable:
    """The bands of a project's range: advice only, so the table is not enforced."""
    bands = split_bands(first, last, SYSTEM_BANDS, slots=BAND_SLOTS, rest=OTHER)
    return SBandTable(first, last, bands, is_enforced=False)


def bands_of_template(template: str) -> tuple[str, ...]:
    """The bands an asset of ``template`` belongs in: those of the systems that list it (none: no system lists it)."""
    return tuple(name for name in systemlist.systems_of(template) if name in SYSTEM_BANDS)


def band_for_new(template: str) -> str:
    """The band a new asset of ``template`` is numbered in: its first system's, else ``other``."""
    return next(iter(bands_of_template(template)), OTHER)


def is_in_its_band(table: SBandTable, guid: int, template: str) -> bool:
    """Whether ``guid`` lies in a band of a system that lists ``template``. True for a GUID outside the table's range
    and for a template no system lists: nothing is known about where they belong."""
    wanted = bands_of_template(template)
    if not wanted or not table.holds(guid):
        return True
    band = table.band_of(guid)
    return band is not None and band.name in wanted
