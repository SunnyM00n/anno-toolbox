"""The system level of 2070's reference sheet: one of 2070's systems as a whole (docs/reference/asset-patterns.md, "Anno 2070").

117's file format and 2205's collector (``gamedata.patterns.game2205.patternsystem2205``); the systems are in ``gamedata/patterns/game2070/systems/``
(``SYSTEMS``), the command is ``anno-toolbox patterns 2070``. 2070's numbers are not all in assets: the balancing sits in the
``DefaultValues`` of the ``properties.xml`` files and the enumerations in ``datasets.xml``. ``with_config`` adds a
``DefaultValues`` asset per section (``game:Balancing/Energy``) and a ``DataSetItem`` per item to the system's sheet.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from ....sources import toolone
from ....sources.assetdb import SAsset
from .. import patterndata
from ..game117 import patternsystem117
from ..game117.patternsystem117 import SSystem
from ..game2205 import patternsystem2205
from . import pattern2070
from . import systems as patternsystems2070
from .pattern2070 import SSheet

SYSTEM_DIR = patterndata.systems_dir("2070")
DEFAULTS_TEMPLATE = "DefaultValues"  # the template of a section of a properties file's default values
DATASET_TEMPLATE = "DataSetItem"  # the template of an item of an enumeration of datasets.xml
DATASET_FILE = "data/config/game/datasets.xml"

drift = patternsystem117.drift
render = patternsystem117.render


def read(name: str, system_dir: Path | None = None) -> dict | None:
    """The stored file of system ``name`` in 2070's folder, ``None`` when there is none."""
    return patternsystem117.read(name, system_dir or SYSTEM_DIR)


def discover() -> list[SSystem]:
    """Every system of every module of ``gamedata/patterns/game2070/systems/``, sorted by name."""
    return patternsystem117.discover(patternsystems2070)


def default_sections(tree, rel: str) -> list[SAsset]:
    """One asset per section of the ``DefaultValues`` of the properties file ``rel``: a block of the defaults
    (``Balancing``) holds sections (``Energy``), each laid out as ``{Block: {Section: data}}`` under the name
    ``<family>:<Block>/<Section>``. The family is the file's folder (``game``, ``ai``, ``features``, ``questconfig``)."""
    family = rel.split("/")[-2]
    out = []
    for container in patterndata.parse_file(tree, rel).iter("DefaultValues"):
        for block in container:
            for section in block:
                values = {block.tag: {section.tag: toolone.element_to_data(section)}}
                out.append(SAsset(None, f"{family}:{block.tag}/{section.tag}", DEFAULTS_TEMPLATE, (), values, rel))
    return out


def datasets(tree) -> list[SAsset]:
    """One asset per item of each enumeration of ``datasets.xml``, named ``<DataSet>/<Item>`` with the block
    ``DataSetItem`` (``DataSet``, ``Name``, ``Description``). An item is an asset, not a list entry of one: the collector
    counts a value once per asset and path, so a list would keep only its last item."""
    if not tree.exists(DATASET_FILE):
        return []
    out = []
    for node in patterndata.parse_file(tree, DATASET_FILE).iter("DataSet"):
        name = node.findtext("Name") or ""
        for item in node.findall("Items/Item"):
            data = toolone.element_to_data(item)
            fields = {"DataSet": name, **(data if isinstance(data, dict) else {})}
            out.append(
                SAsset(
                    None,
                    f"{name}/{item.findtext('Name') or ''}",
                    DATASET_TEMPLATE,
                    (),
                    {"DataSetItem": fields},
                    DATASET_FILE,
                )
            )
    return out


def with_config(sheet: SSheet, tree) -> SSheet:
    """``sheet`` with the property defaults and the datasets as assets, for the system level; the asset level's sheet is
    left as it is (the added assets are in no kind)."""
    extra = datasets(tree)
    for rel in pattern2070.PROPERTY_FILES:
        if tree.exists(rel):
            extra += default_sections(tree, rel)
    return replace(sheet, assets=[*sheet.assets, *extra])


def update(sheet: SSheet, systems: list[SSystem], system_dir: Path | None = None) -> list[str]:
    """Write the file of every system into 2070's folder; the lines say what was written."""
    return patternsystem2205.update(sheet, systems, system_dir or SYSTEM_DIR)


def check(sheet: SSheet, systems: list[SSystem], system_dir: Path | None = None) -> list[str]:
    """What a fresh read says against the stored files; lines per system that drifted or has no file, and a stored file
    no system names (a system left out of ``systems`` by the caller is still named)."""
    return patternsystem2205.check(sheet, systems, system_dir or SYSTEM_DIR, {system.name for system in discover()})
