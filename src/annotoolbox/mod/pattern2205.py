"""The asset patterns of Anno 2205: the structure 2205's assets of one kind share, the asset side of its reference sheet.

2205 is the new engine generation (RDA V2.2, ToolOne files, the family 117 grew from), so its assets are read as 2070's
are: ``mod.pattern2070``'s records, links and counting, with 2205's files and its schema's own data types folded onto
the ones those functions know (a flag set over a dataset reads as a choice, an asset created in place as an asset).
``load`` reads every asset file of the install (the game's and the DLC folders') through the source tree, with
``BaseAssetGUID`` inheritance resolved and the template defaults left out, together with the property schema.
``mod.patternkind2205`` runs the kinds (docs/reference/asset-patterns.md, "Anno 2205").
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from ..sources import toolone
from ..sources.assetdb import CAssetDatabase, SAsset
from . import patterndata
from .pattern2070 import SField, SSheet, scan

__all__ = ["PATTERN_DIR", "install_build", "load", "scan"]

PATTERN_DIR = patterndata.kinds_dir("2205")
# the game's asset files and each content pack's (data/dlc01, data/fcp02b ...): both keep ToolOne files under config/game
ASSET_FOLDER = re.compile(r"^data/(?:(?:dlc|fcp)\w+/)?config/game/(?:asset|texts)/.+\.xml$")
NOT_ASSET_FILES = ("/templates.xml", "/properties.xml")  # the schema files of the folder
TEMPLATE_FILE = "data/config/game/asset/templates.xml"
PROPERTY_FILE = "data/config/game/asset/properties.xml"
FOLDED_TYPES = {"Flags": "Choice", "AutoCreateAsset": "Asset"}  # schema type -> the type 2070's link reader knows
PACK_FOLDERS = ("dlc", "fcp")  # the content packs' folders come after the game's, as the game reads them


def _parse(tree, rel: str) -> ET.Element:
    try:
        return ET.fromstring(tree.read_text(rel))
    except (ET.ParseError, OSError) as error:
        raise patterndata.CPatternError(f"{rel} is not readable: {error}") from error


def asset_files(tree) -> list[str]:
    """The asset files of the install: the game's, then the content packs' in name order (a later definition of a GUID wins)."""
    found = {rel for rel in tree.iter_paths("data/", suffix=".xml") if ASSET_FOLDER.match(rel)}
    found = {rel for rel in found if not rel.endswith(NOT_ASSET_FILES)}
    return sorted(found, key=lambda rel: (rel.split("/", 2)[1].startswith(PACK_FOLDERS), rel))


def _read_assets(tree) -> list[SAsset]:
    assets: list[SAsset] = []
    for rel in asset_files(tree):
        assets.extend(toolone.iter_assets(_parse(tree, rel), rel))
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
    if not tree.exists(PROPERTY_FILE):
        return fields
    for prop in _parse(tree, PROPERTY_FILE).iter("Property"):
        block = (prop.findtext("Name") or "").strip()
        for definition in prop.iter("ValueDefinition"):
            name = (definition.findtext("Name") or "").strip()
            kind = (definition.findtext("DataType") or "").strip()
            one = SField(FOLDED_TYPES.get(kind, kind), (definition.findtext("DataSet") or "").strip())
            if name and one.strength >= fields.get((block, name), SField("")).strength:
                fields[(block, name)] = one
    return fields


def install_build(folder: Path, tree) -> str:
    """The install's version for the stored files: the executable's file version and the newest archive of the override
    order (``1.8.3741.13270 data18``); the archive alone where the executable has no version resource (not Windows)."""
    archives = getattr(tree, "m_archives", None)
    newest = archives[-1].name if archives else "unknown"
    exe = Path(folder) / "Bin" / "Win64" / "Anno2205.exe"
    try:
        from ..infra import com

        version = com.file_version(exe) if exe.is_file() else ""
    except (AttributeError, OSError):
        version = ""
    return f"{version} {newest}".strip()


def load(tree, game_build: str = "unknown") -> SSheet:
    """Every asset of the install with its inheritance resolved, its GUID index and the property schema."""
    database = CAssetDatabase(_read_assets(tree))
    problems = toolone.resolve_inheritance(database)
    index = {asset.guid: asset.template for asset in database.m_assets if asset.guid is not None}
    return SSheet(database.m_assets, index, _read_fields(tree), _read_templates(tree), game_build, problems)
