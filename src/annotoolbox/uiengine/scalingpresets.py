"""The interface size presets of Anno 117, read from the game's asset ``UIConfigScaling``, without Qt.

The option picks one of six presets, each a factor; the asset names them (``Scalings``, one item per preset, a ``Value``).
``read`` takes the presets and their order from the asset as the game's files hold it, so nothing is typed in here.
``with_mods`` runs the ModOps of mods over that asset (the mod loader's rules, ``modloader.engine``) and marks the presets
a mod changes. The number of presets is fixed by the game and cannot grow by data (``CAN_ADD``); the choice of the menu
is the index of the preset, five entries of the six [I]. docs/ui/interface-scaling.md, "The interface size presets".
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path

from ..modloader import mods as modlist
from ..modloader.engine import CSession, SEvent
from ..modloader.patchdoc import CPatchDoc

ASSET = 50286  # the only ``UIConfigScaling`` asset of the game
CAN_ADD = False  # six presets, fixed by the game: data cannot add one
TARGET = "assets.xml"  # the ModOps file name that patches the asset list


@dataclass(frozen=True)
class SPreset:
    """One preset: its ``name`` as the asset holds it, its ``index`` (the order of the asset), the ``factor`` now, and
    the ``base`` the game's own file gives; ``mods`` names the mods that changed it."""

    name: str
    index: int
    factor: float
    base: float
    mods: tuple[str, ...] = ()

    @property
    def is_changed(self) -> bool:
        return self.factor != self.base


def _scalings(asset: ET.Element) -> ET.Element | None:
    found = asset.find("Values/UIConfigScaling/Scalings")
    return found if found is not None else asset.find(".//Scalings")


def read(asset: ET.Element | None) -> list[SPreset]:
    """The presets of the asset ``UIConfigScaling`` in its order; none for a missing asset or one without ``Scalings``."""
    scalings = _scalings(asset) if asset is not None else None
    if scalings is None:
        return []
    found = []
    for index, item in enumerate(scalings):
        try:
            value = float(item.findtext("Value", ""))
        except ValueError:
            continue
        found.append(SPreset(item.tag, index, value, value))
    return found


def with_mods(asset: ET.Element, folders: Iterable[Path]) -> tuple[list[SPreset], list[SEvent]]:
    """The presets after the ModOps of the mods in ``folders`` (in order) ran over ``asset``, and what the loader would
    drop or log on the way. A folder that holds no mod is skipped; a mod that does not touch the asset changes nothing."""
    base = read(asset)
    data = b"<AssetList><Groups><Group><Assets>" + ET.tostring(asset) + b"</Assets></Group></Groups></AssetList>"
    document = CPatchDoc.load(data)
    docs: dict[str, CPatchDoc] = {}
    session = CSession(lambda _path: None, m_docs=docs)
    changed_by: dict[str, list[str]] = {}
    for folder in folders:
        mod, _why = modlist.read_mod(Path(folder))
        if mod is None:
            continue
        for rel, _path in mod.patch_files():
            target = modlist.patch_target(rel)
            if target is not None and target.endswith(TARGET):
                docs[target] = document
        before = _factors(document)
        session.apply_mod(mod, modlist.CVariables([mod]))
        for name, value in _factors(document).items():
            if before.get(name) != value:
                changed_by.setdefault(name, []).append(mod.m_mod_id)
    now = _factors(document)
    return [
        replace(each, factor=now.get(each.name, each.factor), mods=tuple(changed_by.get(each.name, ())))
        for each in base
    ], session.m_events


def _factors(document: CPatchDoc) -> dict[str, float]:
    found = document.assets(str(ASSET))
    return {each.name: each.factor for each in read(found[0])} if found else {}
