"""What installed mods do to each other (docs/tool-suite.md, "Conflicts across mods").

``find_conflicts(mods, vanilla)`` takes the enabled mods in load order and returns rows: C01 two mods add one GUID, C02 a
mod adds a GUID the game's files hold (``vanilla``: GUID -> template; none given, none checked), C03 a mod lists another
enabled one as incompatible. ``silent_drops`` runs the mod lint per mod: what the loader skips without a word.
``assets_of`` lists the assets a mod's operations add. Stdlib and the mod lint; no Qt.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..mod import modlint, modlintscope
from .mods import CMod

SHOWN = 3  # the GUIDs a row names


@dataclass(frozen=True)
class SConflict:
    code: str
    mods: tuple[str, ...]  # mod ids, in load order
    message: str
    level: str = "warning"

    def line(self) -> str:
        return f"{self.code} {', '.join(self.mods)}: {self.message}"


def assets_of(folder: Path) -> dict[int, tuple[str, str]]:
    """GUID -> (template, name) of every asset the adding parts of the mod's XML files bring (the first one wins)."""
    found: dict[int, tuple[str, str]] = {}
    for path in sorted(folder.rglob("*.xml")):
        try:
            data = path.read_bytes()
        except OSError:
            continue
        for part in modlintscope.added(data):
            for asset in ET.fromstring(part).iter("Asset"):
                text = (asset.findtext("Values/Standard/GUID") or "").strip()
                if text.isdigit():
                    name = (asset.findtext("Values/Standard/Name") or "").strip()
                    found.setdefault(int(text), ((asset.findtext("Template") or "").strip(), name))
    return found


def _shown(guids: Sequence[int]) -> str:
    text = ", ".join(str(guid) for guid in guids[:SHOWN])
    return f"{text} and {len(guids) - SHOWN} more" if len(guids) > SHOWN else text


def _same_guid(added: list[tuple[str, dict[int, tuple[str, str]]]]) -> list[SConflict]:
    owners: dict[int, list[str]] = {}
    for mod_id, assets in added:
        for guid in assets:
            owners.setdefault(guid, []).append(mod_id)
    pairs: dict[tuple[str, ...], list[int]] = {}
    for guid, ids in sorted(owners.items()):
        if len(ids) > 1:
            pairs.setdefault(tuple(ids), []).append(guid)
    return [
        SConflict("C01", ids, f"add the same {len(guids)} GUID(s): {_shown(guids)}; the later mod's asset collides")
        for ids, guids in pairs.items()
    ]


def _against_game(added: list[tuple[str, dict[int, tuple[str, str]]]], vanilla: Mapping[int, str]) -> list[SConflict]:
    out = []
    for mod_id, assets in added:
        clash = [guid for guid in sorted(assets) if guid in vanilla]
        if clash:
            out.append(SConflict("C02", (mod_id,), f"adds {len(clash)} GUID(s) the game already has: {_shown(clash)}"))
    return out


def _incompatible(mods: Sequence[CMod]) -> list[SConflict]:
    ids = {mod.m_mod_id.lower(): mod.m_mod_id for mod in mods}
    out = []
    for mod in mods:
        for other in mod.m_incompatible:
            if other.lower() in ids and ids[other.lower()] != mod.m_mod_id:
                out.append(
                    SConflict("C03", (mod.m_mod_id, ids[other.lower()]), "the first lists the second as incompatible")
                )
    return out


def find_conflicts(mods: Sequence[CMod], vanilla: Mapping[int, str] | None = None) -> list[SConflict]:
    """C01 to C03 over the enabled ``mods`` in load order; ``vanilla`` (GUID -> template) switches C02 on."""
    added = [(mod.m_mod_id, assets_of(mod.m_folder)) for mod in mods]
    out = _same_guid(added)
    if vanilla:
        out += _against_game(added, vanilla)
    return out + _incompatible(mods)


def silent_drops(mods: Sequence[CMod], folders: list[Path] | None = None) -> list[tuple[str, modlint.SFinding]]:
    """(mod id, finding) of the mod lint over each mod: what the loader would skip or misread without a message."""
    out = []
    for mod in mods:
        for finding in modlint.lint_mod(mod.m_folder, folders=folders).findings:
            out.append((mod.m_mod_id, finding))
    return out
