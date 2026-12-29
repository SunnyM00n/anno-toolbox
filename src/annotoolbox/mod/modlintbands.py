"""``mod lint`` rule G10: an asset a mod adds lies outside the GUID band of its system.

A project's range is cut into one band per 117 system (``guidbands``); G10 names the assets whose GUID lies in the band
of another system. That is advice for a user's mod. A table registered by a program for a mod it owns
(``SBandTable.is_enforced``) is held tighter: an asset in its range but in none of its bands is named, as the layout
of that mod is fixed. Both are findings of level warning; ``mod build --strict-lint`` fails on them for the mod that
asks for it. ``lint_bands`` runs from ``lint_mod``.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path

from . import guidbands, modlintscope
from .guidrange import SBandTable
from .modlintfinding import SFinding

SHOWN = 3  # the assets a file's finding names


def _assets(data: bytes) -> list[tuple[int, str]]:
    """(GUID, template) of every asset the adding parts of a ModOps file bring; one entry per GUID."""
    found: dict[int, str] = {}
    for part in modlintscope.added(data):
        try:
            root = ET.fromstring(part)
        except ET.ParseError:
            continue
        for asset in root.iter("Asset"):
            text = (asset.findtext("Values/Standard/GUID") or "").strip()
            if text.isdigit():
                found.setdefault(int(text), (asset.findtext("Template") or "").strip())
    return sorted(found.items())


def _misplaced(table: SBandTable, assets: list[tuple[int, str]]) -> list[str]:
    """The assets the table does not accept, each as ``GUID (Template)`` with where it lies and where it belongs."""
    out = []
    for guid, template in assets:
        if table.is_enforced:
            if table.holds(guid) and table.band_of(guid) is None:
                out.append(f"{guid} ({template}) lies in none of the mod's bands")
        elif not guidbands.is_in_its_band(table, guid, template):
            band = table.band_of(guid)
            wanted = " or ".join(guidbands.bands_of_template(template))
            out.append(f"{guid} ({template}) lies in the band {band.name if band else 'of no system'}, not {wanted}")
    return out


def lint_bands(mod: Path, tables: Sequence[SBandTable]) -> list[SFinding]:
    """G10 per file of ``mod`` (nested mods included) that adds an asset outside the band its table gives it."""
    out: list[SFinding] = []
    if not tables:
        return out
    for path in sorted(mod.rglob("*.xml")):
        try:
            assets = _assets(path.read_bytes())
        except OSError:
            continue
        for table in tables:
            found = _misplaced(table, assets)
            if found:
                more = f" and {len(found) - SHOWN} more" if len(found) > SHOWN else ""
                message = f"{len(found)} asset(s) outside their GUID band: {'; '.join(found[:SHOWN])}{more}"
                if table.is_enforced:
                    message += " (the layout of this mod is fixed)"
                out.append(SFinding("G10", path.relative_to(mod).as_posix(), message))
    return out
