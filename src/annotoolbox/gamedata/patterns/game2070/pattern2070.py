"""The asset patterns of Anno 2070: the structure 2070's assets of one kind share, the asset side of its reference sheet.

``load`` reads every ToolOne asset file of the install (the game's, the DLC's and the add-on's: ``ASSET_FILES``) through the
source tree, with ``BaseAssetGUID`` inheritance resolved and the template defaults left out, together with the property
schema. ``scan`` turns each asset into the ``SRecord`` of ``gamedata.patterns.game117.pattern117`` (its property
blocks and links), so the counting, the stored files and the drift are 117's (``gamedata.patterns.game2070.patternkind2070``
runs the kinds, docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from ....sources import toolone
from ....sources.assetdb import CAssetDatabase, SAsset
from .. import patterndata
from ..game117.pattern117 import SRecord

PATTERN_DIR = patterndata.kinds_dir("2070")
ASSET_FILES = (  # the add-on's and the DLC's files come after the game's, as the overlay orders them
    "data/config/game/assets.xml",
    "data/config/game/conquestchapter.xml",
    "data/config/ai/*.xml",
    "data/config/features/items.xml",
    "data/config/features/features.xml",
    "data/config/features/diplomacyactions.xml",
    "data/config/questconfig/*.xml",
    "data/config/dlc_*/*.xml",
    "addondata/config/balancing/*.xml",
    "addondata/config/features/items.xml",
)
NOT_ASSET_FILES = ("templates.xml", "properties.xml", "test.xml")  # the schema files of the folders, and test data
TEMPLATE_FILES = (
    "data/config/game/templates.xml",
    "data/config/features/templates.xml",
    "data/config/questconfig/templates.xml",
    "data/config/ai/templates.xml",
)
PROPERTY_FILES = (
    "data/config/game/properties.xml",
    "data/config/features/properties.xml",
    "data/config/questconfig/properties.xml",
    "data/config/ai/properties.xml",
    "data/config/gui/properties.xml",
)
REFERENCE_TYPES = frozenset({"Asset", "AIProfile", "Feature", "Quest"})  # schema types whose value is a GUID
_NUMBER = re.compile(r"^-?\d+$")
_EXTENSION = re.compile(r"\.([A-Za-z0-9]{2,5})$")
_AUDIO_FIELD = re.compile(r"(Sound|Audio)")


@dataclass(frozen=True, slots=True)
class SField:
    """What the property schema says of one field: its ``DataType`` and the ``DataSet`` an array or choice draws from."""

    data_type: str
    dataset: str = ""

    @property
    def strength(self) -> int:
        """How much the field says about a link; one name can be declared twice, the stronger wins."""
        if self.data_type in REFERENCE_TYPES:
            return 3
        return 2 if self.data_type in ("Text", "FileName") else int(bool(self.dataset))


@dataclass(slots=True)
class SSheet:
    """The install as the sheet reads it: the assets (inheritance resolved), the GUID index, the property schema as
    ``(block, field) -> SField``, the blocks each template gives its assets and the problems of the inheritance.
    ``screens`` is the words of each movie's screens and ``datasets`` the members of each enum list, where the game has
    them (``None`` when not read)."""

    assets: list[SAsset]
    index: dict[int, str]
    fields: dict[tuple[str, str], SField]
    template_blocks: dict[str, list[str]]
    game_build: str = "unknown"
    problems: list[str] = field(default_factory=list)
    screens: dict[str, frozenset[str]] | None = None
    datasets: dict[str, tuple[str, ...]] | None = None


def _read_assets(tree) -> list[SAsset]:
    seen: set[str] = set()
    assets: list[SAsset] = []
    for pattern in ASSET_FILES:
        for rel in tree.glob(pattern):
            if rel in seen or rel.endswith(NOT_ASSET_FILES):
                continue
            seen.add(rel)
            assets.extend(toolone.iter_assets(patterndata.parse_file(tree, rel), rel))
    return toolone.last_definitions(assets)


def _read_templates(tree) -> dict[str, list[str]]:
    return patterndata.read_templates(tree, TEMPLATE_FILES)


def _read_fields(tree) -> dict[tuple[str, str], SField]:
    fields: dict[tuple[str, str], SField] = {}
    for rel in PROPERTY_FILES:
        if not tree.exists(rel):
            continue
        for prop in patterndata.parse_file(tree, rel).iter("Property"):
            block = (prop.findtext("Name") or "").strip()
            for definition in prop.iter("ValueDefinition"):
                name = (definition.findtext("Name") or "").strip()
                one = SField(
                    (definition.findtext("DataType") or "").strip(), (definition.findtext("DataSet") or "").strip()
                )
                if name and one.strength >= fields.get((block, name), SField("")).strength:
                    fields[(block, name)] = one
    return fields


def build_sheet(
    assets: list[SAsset], fields: dict[tuple[str, str], SField], templates: dict[str, list[str]], game_build: str
) -> SSheet:
    """The sheet of an install's ``assets`` with their inheritance resolved and their GUID index; every game's ``load``
    reads its own files and ends here."""
    database = CAssetDatabase(assets)
    problems = toolone.resolve_inheritance(database)
    index = {asset.guid: asset.template for asset in database.m_assets if asset.guid is not None}
    return SSheet(database.m_assets, index, fields, templates, game_build, problems)


def load(tree, game_build: str = "unknown") -> SSheet:
    """Every asset of the install with its inheritance resolved, its GUID index and the property schema."""
    return build_sheet(_read_assets(tree), _read_fields(tree), _read_templates(tree), game_build)


def _leaf_kind(value: str, definition: SField | None, index: dict[int, str]) -> str | None:
    if not value or definition is None:
        return None
    kind = definition.data_type
    if kind == "FileName":
        found = _EXTENSION.search(value)
        return f"file:.{found.group(1).lower()}" if found else None
    if kind == "Choice":
        return f"key:{definition.dataset}" if definition.dataset else None
    if not _NUMBER.match(value) or int(value) == 0:
        return None
    if kind == "QuestGroup":
        return "key:QuestGroup"  # a hash of the group's name, not a GUID
    number = int(value)
    if kind in REFERENCE_TYPES:
        return f"asset:{index[number]}" if number in index else "asset:?"
    if kind == "Text":
        return f"asset:{index[number]}" if number in index else "text"
    return None


def _field_kind(value: str, tag: str, definition: SField | None, index: dict[int, str]) -> str | None:
    """``_leaf_kind``, but a ``Text`` field named for sound or audio holds an audio id of the sound tables."""
    kind = _leaf_kind(value, definition, index)
    return "audio" if kind == "text" and _AUDIO_FIELD.search(tag) else kind


def _links(block: str, tag: str, node, path: str, sheet: SSheet) -> Iterator[tuple[str, str]]:
    """(path, kind) of every link under ``node``, the value of ``tag`` at ``path``; a list entry is ``*``, and the
    members of an array over a dataset (a product, a resource) are ``*`` as a ``key:<DataSet>`` link."""
    if isinstance(node, list):
        for entry in node:
            yield from _links(block, tag, entry, path, sheet)
    elif isinstance(node, dict):
        definition = sheet.fields.get((block, tag))
        keyed = definition.dataset if definition is not None and definition.data_type == "Array" else ""
        for child_tag, child in node.items():
            step = "*" if keyed or child_tag == "Item" else child_tag
            if keyed:
                yield f"{path}/{step}", f"key:{keyed}"
            yield from _links(block, child_tag, child, f"{path}/{step}", sheet)
    else:
        kind = _field_kind(str(node), tag, sheet.fields.get((block, tag)), sheet.index)
        if kind and path != "Standard/GUID":
            yield path, kind


def record_of(asset: SAsset, sheet: SSheet) -> SRecord:
    """The record of one asset: its template, GUID and name, its property blocks and its links."""
    links = {link for block, node in asset.values.items() for link in _links(block, block, node, block, sheet)}
    return SRecord(asset.template, asset.guid or 0, asset.name, tuple(asset.values), tuple(sorted(links)))


def scan(sheet: SSheet, templates: set[str]) -> dict[str, list[SRecord]]:
    """The records of the assets of ``templates``, by template."""
    out: dict[str, list[SRecord]] = {template: [] for template in templates}
    for asset in sheet.assets:
        if asset.template in templates:
            out[asset.template].append(record_of(asset, sheet))
    return out
