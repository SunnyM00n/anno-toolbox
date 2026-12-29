"""The asset patterns of Anno 1800: the structure 1800's assets of one kind share, the asset side of its reference sheet.

1800 is the engine generation 117 grew from: its asset list is 117's format, with ``BaseAssetGUID`` inheritance (556 of
its 96,102 assets derive from another) and a property schema that types every field, so its assets are read as 2070's and
2205's are: ``gamedata.patterns.game2070.pattern2070``'s records, links and counting, with 1800's files. ``load`` reads the asset list of the
install through the source tree, with inheritance resolved and the template defaults left out,
together with the property schema (the full ``properties-toolone.xml``). ``gamedata.patterns.game1800.patternkind1800`` runs the kinds and
``gamedata.patterns.game1800.patternsystem1800`` the systems (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from ....sources import toolone
from ....sources.assetdb import SAsset, deep_merge
from .. import patterndata
from ..game2070 import pattern2070
from ..game2070.pattern2070 import SField, SSheet, scan

__all__ = [
    "PATTERN_DIR",
    "SOverlay",
    "install_build",
    "lay_over",
    "load",
    "read_scenario",
    "read_scenarios",
    "scan",
    "scenario_lists",
]

PATTERN_DIR = patterndata.kinds_dir("1800")
EXPORT = "data/config/export/main/asset/"
ASSET_FILE = EXPORT + "assets.xml"  # the game's list: the DLC's assets are in it
TEMPLATE_FILE = EXPORT + "templates.xml"
PROPERTY_FILES = (EXPORT + "properties-toolone.xml", EXPORT + "properties.xml")  # the full schema, then the stripped
CHECKSUM_FILE = ASSET_FILE + ".checksum"
SCENARIO_LIST = "/scenario/config/export/main/asset/assets.xml"  # a scenario's list, under its own folder of data/
EXE = "Bin/Win64/Anno1800.exe"
FOLDED_TYPES = {"Flags": "Choice", "AutoCreateAsset": "Asset"}  # schema type -> the type 2070's link reader knows


def _read_assets(tree) -> list[SAsset]:
    """The game's asset list. The scenario folders (``data/<dlc>/.../scenario/...``) keep lists that only overlay
    assets of this one (``ScenarioBaseAssetGUID``, no GUID of their own), so they are no assets of the sheet."""
    if not tree.exists(ASSET_FILE):
        raise patterndata.CPatternError(f"{ASSET_FILE} not found: not an Anno 1800 install")
    root = patterndata.parse_file(tree, ASSET_FILE)
    assets = list(toolone.iter_assets(root, ASSET_FILE))
    root.clear()  # the element tree of a 290 MB file is the largest thing in memory
    return toolone.last_definitions(assets)


def _read_templates(tree) -> dict[str, list[str]]:
    return patterndata.read_templates(tree, (TEMPLATE_FILE,))


def _read_fields(tree) -> dict[tuple[str, str], SField]:
    fields: dict[tuple[str, str], SField] = {}
    for rel in PROPERTY_FILES:
        if not tree.exists(rel):
            continue
        for prop in patterndata.parse_file(tree, rel).iter("Property"):
            block = (prop.findtext("Name") or "").strip()
            for definition in prop.iter("ValueDefinition"):
                name = (definition.findtext("Name") or "").strip()
                kind = (definition.findtext("DataType") or "").strip()
                one = SField(FOLDED_TYPES.get(kind, kind), (definition.findtext("DataSet") or "").strip())
                if name and one.strength >= fields.get((block, name), SField("")).strength:
                    fields[(block, name)] = one
    return fields


def _exe_date(exe: Path) -> str:
    """The date the executable was linked (the PE header's time stamp), ``""`` when the file is none."""
    import datetime
    import struct

    try:
        with exe.open("rb") as file:
            head = file.read(1024)
        stamp = struct.unpack_from("<I", head, struct.unpack_from("<I", head, 0x3C)[0] + 8)[0]
    except (OSError, struct.error):
        return ""
    return datetime.datetime.fromtimestamp(stamp, datetime.UTC).strftime("%Y-%m-%d")


def install_build(folder: Path, tree) -> str:
    """What the install's files stand for, for the stored files: the executable's link date and the start of the
    asset list's checksum file (``build 2024-11-11 assets 4be99e011301``); ``unknown`` when there is neither."""
    parts = []
    if date := _exe_date(Path(folder) / EXE):
        parts.append(f"build {date}")
    if tree.exists(CHECKSUM_FILE):
        parts.append(f"assets {tree.read_text(CHECKSUM_FILE).strip()[:12]}")
    return " ".join(parts) or "unknown"


@dataclass(frozen=True, slots=True)
class SOverlay:
    """What a scenario's asset list says of one asset of the main list: the blocks it lays over it."""

    scenario: str  # the scenario's folder, ``dlc10/scenario02``
    base_guid: int
    values: dict


def scenario_lists(tree) -> list[str]:
    """The scenarios' asset lists of the install, by path."""
    return sorted(path for path in tree.iter_paths("data/") if path.lower().endswith(SCENARIO_LIST))


def scenario_name(rel: str) -> str:
    """The folder of a scenario's list: ``data/dlc10/scenario02/config/game/assets/scenario/...`` is ``dlc10/scenario02``."""
    return rel.removeprefix("data/").split("/config/game/assets/scenario/", 1)[0]


def read_scenario(tree, rel: str) -> list[SOverlay]:
    """The overlays of one scenario's list in file order; a list that does not read raises ``CPatternError``, an asset
    with no ``ScenarioBaseAssetGUID`` is not an overlay and is left out."""
    root = patterndata.parse_file(tree, rel)
    found = []
    for element in root.iter("Asset"):
        base = (element.findtext("ScenarioBaseAssetGUID") or "").strip()
        values = element.find("Values")
        if base.isdigit() and values is not None:
            data = toolone.element_to_data(values)
            found.append(SOverlay(scenario_name(rel), int(base), data if isinstance(data, dict) else {}))
    return found


def read_scenarios(tree) -> dict[str, list[SOverlay]]:
    """The overlays of every scenario, by scenario folder."""
    return {scenario_name(rel): read_scenario(tree, rel) for rel in scenario_lists(tree)}


def lay_over(sheet: SSheet, overlays: list[SOverlay]) -> SSheet:
    """The sheet with the overlays laid over the assets they name, the way an asset takes its base's blocks
    (``assetdb.deep_merge``: the overlay wins); the sheet's own assets are not changed. An overlay of an asset the list
    lacks is a problem of the result."""
    by_guid = {asset.guid: asset for asset in sheet.assets if asset.guid is not None}
    laid: dict[int, SAsset] = {}
    problems = list(sheet.problems)
    for overlay in overlays:
        current = laid.get(overlay.base_guid) or by_guid.get(overlay.base_guid)
        if current is None:
            problems.append(f"{overlay.scenario}: base {overlay.base_guid} not found")
            continue
        laid[overlay.base_guid] = replace(current, values=deep_merge(current.values, overlay.values))
    assets = [laid.get(asset.guid, asset) if asset.guid is not None else asset for asset in sheet.assets]
    return replace(sheet, assets=assets, problems=problems)


def load(tree, game_build: str = "unknown") -> SSheet:
    """Every asset of the install with its inheritance resolved, its GUID index and the property schema."""
    return pattern2070.build_sheet(_read_assets(tree), _read_fields(tree), _read_templates(tree), game_build)
