"""The asset patterns of Anno 1800: the structure 1800's assets of one kind share, the asset side of its reference sheet.

1800 is the engine generation 117 grew from: its asset list is 117's format, with ``BaseAssetGUID`` inheritance (556 of
its 96,102 assets derive from another) and a property schema that types every field, so its assets are read as 2070's and
2205's are: ``mod.pattern2070``'s records, links and counting, with 1800's files. ``load`` reads the asset list of the
install through the source tree, with inheritance resolved and the template defaults left out,
together with the property schema (the full ``properties-toolone.xml``). ``mod.patternkind1800`` runs the kinds and
``mod.patternsystem1800`` the systems (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from ..sources import toolone
from ..sources.assetdb import CAssetDatabase, SAsset
from . import patterndata
from .pattern2070 import SField, SSheet, scan

__all__ = ["PATTERN_DIR", "install_build", "load", "scan"]

PATTERN_DIR = patterndata.kinds_dir("1800")
EXPORT = "data/config/export/main/asset/"
ASSET_FILE = EXPORT + "assets.xml"  # the game's list: the DLC's assets are in it
TEMPLATE_FILE = EXPORT + "templates.xml"
PROPERTY_FILES = (EXPORT + "properties-toolone.xml", EXPORT + "properties.xml")  # the full schema, then the stripped
CHECKSUM_FILE = ASSET_FILE + ".checksum"
EXE = "Bin/Win64/Anno1800.exe"
FOLDED_TYPES = {"Flags": "Choice", "AutoCreateAsset": "Asset"}  # schema type -> the type 2070's link reader knows


def _parse(tree, rel: str) -> ET.Element:
    try:
        return ET.fromstring(tree.read_text(rel))
    except (ET.ParseError, OSError) as error:
        raise patterndata.CPatternError(f"{rel} is not readable: {error}") from error


def _read_assets(tree) -> list[SAsset]:
    """The game's asset list. The scenario folders (``data/<dlc>/.../scenario/...``) keep lists that only overlay
    assets of this one (``ScenarioBaseAssetGUID``, no GUID of their own), so they are no assets of the sheet."""
    if not tree.exists(ASSET_FILE):
        raise patterndata.CPatternError(f"{ASSET_FILE} not found: not an Anno 1800 install")
    root = _parse(tree, ASSET_FILE)
    assets = list(toolone.iter_assets(root, ASSET_FILE))
    root.clear()  # the element tree of a 290 MB file is the largest thing in memory
    return toolone.last_definitions(assets)


def _read_templates(tree) -> dict[str, list[str]]:
    if not tree.exists(TEMPLATE_FILE):
        return {}
    return {
        template.name: sorted(template.properties)
        for template in toolone.iter_templates(_parse(tree, TEMPLATE_FILE), TEMPLATE_FILE)
    }


def _read_fields(tree) -> dict[tuple[str, str], SField]:
    fields: dict[tuple[str, str], SField] = {}
    for rel in PROPERTY_FILES:
        if not tree.exists(rel):
            continue
        for prop in _parse(tree, rel).iter("Property"):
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


def load(tree, game_build: str = "unknown") -> SSheet:
    """Every asset of the install with its inheritance resolved, its GUID index and the property schema."""
    database = CAssetDatabase(_read_assets(tree))
    problems = toolone.resolve_inheritance(database)
    index = {asset.guid: asset.template for asset in database.m_assets if asset.guid is not None}
    return SSheet(database.m_assets, index, _read_fields(tree), _read_templates(tree), game_build, problems)
