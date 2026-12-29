"""The system level of 2205's reference sheet: one of 2205's systems as a whole (docs/reference/asset-patterns.md, "Anno 2205").

117's file format (``gamedata.patterns.game117.patternsystem117``: ``SSystem``, ``build``, ``render``, ``read``, ``drift``) read from 2205's resolved
assets. A module of ``gamedata/patterns/game2205/systems/`` names ``SYSTEMS``; ``discover`` finds them, ``collect`` reads the assets once,
``update`` and ``check`` write and compare ``gamedata/data/patterns/2205/systems/``. 2205 names a product by value (``Type`` is
``Energy`` in a maintenance or factory list), so a tag that starts with ``=`` is a **value tag**: every leaf holding that word.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection
from pathlib import Path

from ....sources.assetdb import SAsset
from .. import patterndata
from ..game117 import patternsystem117
from ..game117.patternsystem117 import SSystem, SSystemData, _SGroup, _STag
from ..game2070 import pattern2070
from ..game2070.pattern2070 import SSheet
from . import patterndatasets2205, patternmovies2205, patterntriggers2205
from . import systems as patternsystems2205

SYSTEM_DIR = patterndata.systems_dir("2205")
VALUE_TAG = "="
EXAMPLES = patternsystem117.EXAMPLES
MAX_ENUM_VALUES = patternsystem117.MAX_ENUM_VALUES
_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")

render = patternsystem117.render
drift = patternsystem117.drift

__all__ = ["SYSTEM_DIR", "SSystem", "build", "check", "collect", "discover", "drift", "read", "render", "update"]


def discover() -> list[SSystem]:
    """Every system of every module of `gamedata/patterns/game2205/systems/`, sorted by name (`patternsystem117.discover`)."""
    return patternsystem117.discover(patternsystems2205)


def _steps(node, path: str):
    """(path, key, value) of every element under ``node``: a list item is ``*``, repeated tags are visited each."""
    if isinstance(node, list):
        for entry in node:
            yield from _steps(entry, path)
    elif isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}/{'*' if key == 'Item' else key}" if path else ("*" if key == "Item" else key)
            yield here, key, value
            yield from _steps(value, here)


def _is_word(text: str) -> bool:
    return bool(text) and not _NUMBER.match(text) and "/" not in text and "\\" not in text and len(text) <= 48


def _leaves(node, path: str):
    """(path, text) of every leaf."""
    if isinstance(node, (list, dict)):
        for here, _key, value in _steps(node, path):
            if not isinstance(value, (list, dict)):
                yield here, str(value)
    else:
        yield path, str(node)


def _enum_paths(asset: SAsset) -> dict[str, str]:
    return {
        path: text for path, text in _leaves(asset.values, "") if _is_word(text) and not path.startswith("Standard/")
    }


def _tag_hits(asset: SAsset, names: frozenset[str], words: frozenset[str]) -> list[tuple[str, str, object]]:
    """(tag, path, node) of every element of the asset that a tag names or a value tag matches."""
    hits = []
    for path, key, value in _steps(asset.values, ""):
        if key in names:
            hits.append((key, path, value))
        if not isinstance(value, (list, dict)) and str(value) in words:
            hits.append((VALUE_TAG + str(value), path, value))
    return hits


def _add_tag(data: _STag, asset: SAsset, path: str, node, sheet: SSheet) -> None:
    data.templates[asset.template] += 1
    data.paths[path] += 1
    if asset.guid is not None and len(data.guids) < EXAMPLES and asset.guid not in data.guids:
        data.guids.append(asset.guid)
    if not isinstance(node, (list, dict)) and _is_word(str(node)):
        data.values[str(node)] += 1
    block = path.partition("/")[0]
    for sub, kind in pattern2070._links(block, path.rsplit("/", 1)[-1], node, path, sheet):
        data.links.setdefault(sub, Counter())[kind] += 1


def collect(sheet: SSheet, systems: list[SSystem]) -> dict[str, SSystemData]:
    """2205's assets of every system, from one pass over the install's assets."""
    plain = frozenset(tag for system in systems for tag in system.tags if not tag.startswith(VALUE_TAG))
    words = frozenset(tag[1:] for system in systems for tag in system.tags if tag.startswith(VALUE_TAG))
    out = {system.name: SSystemData() for system in systems}
    selectors = [
        (system, group, selector)
        for system in systems
        for group, chosen in (("features", system.features), ("ui_features", system.ui_features))
        for selector in chosen
    ]
    if sheet.screens is not None:
        for system in systems:
            if system.movies:
                out[system.name].movies = patternmovies2205.movies_of(system.movies, sheet.screens)
    for asset in sheet.assets:
        record = None
        for system, group, selector in selectors:
            if selector.template == asset.template and (not selector.names or re.search(selector.names, asset.name)):
                record = record or pattern2070.record_of(asset, sheet)
                bucket = getattr(out[system.name], group).setdefault((asset.template, selector.names), _SGroup())
                bucket.records.append(record)
                for path, text in _enum_paths(asset).items():
                    bucket.enums.setdefault(path, Counter())[text] += 1
        if plain or words:
            for tag, path, node in _tag_hits(asset, plain, words):
                for system in systems:
                    if tag in system.tags:
                        _add_tag(out[system.name].tags.setdefault(tag, _STag()), asset, path, node, sheet)
    return out


def read(name: str, system_dir: Path | None = None) -> dict | None:
    """The stored file of ``name`` in 2205's folder, ``None`` when there is none (117's reader, raising on a bad file)."""
    return patternsystem117.read(name, system_dir or SYSTEM_DIR)


def build(system: SSystem, data: SSystemData, game_build: str) -> dict:
    """The system's file (117's format; 2205 has no Lua classes, so ``lua`` is empty)."""
    return patternsystem117.build(system, data, game_build)


def _table_paths(system_dir: Path | None, table_dir: Path | None) -> tuple[Path | None, Path | None]:
    """Where the datasets and the trigger table are kept: in ``table_dir``, else the package's own files when the
    systems go to the package's folder, else nowhere (a test's folder gets no table)."""
    if table_dir is not None:
        return table_dir / "datasets.json", table_dir / "triggers.json"
    if system_dir is None:
        return patterndatasets2205.DATASET_PATH, patterntriggers2205.TRIGGER_PATH
    return None, None


def update(
    sheet: SSheet, systems: list[SSystem], system_dir: Path | None = None, table_dir: Path | None = None
) -> list[str]:
    """Write the file of every system, the datasets (when read) and the trigger table; the lines say what was written."""
    folder = system_dir or SYSTEM_DIR
    folder.mkdir(parents=True, exist_ok=True)
    data = collect(sheet, systems)
    lines = []
    datasets_path, triggers_path = _table_paths(system_dir, table_dir)
    if sheet.datasets is not None and datasets_path is not None:
        lines += patterndatasets2205.update(sheet.datasets, sheet.game_build, datasets_path)
    if triggers_path is not None:
        lines += patterntriggers2205.update(patterntriggers2205.read(sheet), sheet.game_build, triggers_path)
    for system in systems:
        file = build(system, data[system.name], sheet.game_build)
        patternsystem117.system_path(system.name, folder).write_text(render(file), encoding="utf-8", newline="\n")
        found = sum(row["assets"] for row in file["features"] + file["ui_features"])
        shown = f", {len(file['movies'])} movies" if "movies" in file else ""
        lines.append(
            f"system {system.name}: {found} own assets in {len(file['features'])} groups, "
            f"{sum(1 for row in file['participants'] if row['assets'])} of {len(file['participants'])} tags found{shown}"
        )
    return lines


def check(
    sheet: SSheet,
    systems: list[SSystem],
    system_dir: Path | None = None,
    known: Collection[str] | None = None,
    table_dir: Path | None = None,
) -> list[str]:
    """What a fresh read says against the stored files; lines per system that drifted or has no file, a stored file
    no system names, a dataset list or member and a trigger template that is new or gone. ``known`` is the names of
    every system of the package (default: 2205's), so checking one system does not call the other systems' files
    strays; the selected ones count as known too."""
    folder = system_dir or SYSTEM_DIR
    data = collect(sheet, systems)
    lines = []
    datasets_path, triggers_path = _table_paths(system_dir, table_dir)
    if sheet.datasets is not None and datasets_path is not None:
        lines += patterndatasets2205.check(sheet.datasets, datasets_path)
    if triggers_path is not None:
        lines += patterntriggers2205.check(patterntriggers2205.read(sheet), triggers_path)
    for system in systems:
        stored = read(system.name, folder)
        if stored is None:
            lines.append(f"system {system.name}: no file (run update)")
            continue
        found = drift(stored, build(system, data[system.name], sheet.game_build))
        if not found.is_clean:
            lines.append(f"system {system.name}:")
            for label, names in (
                ("new group", found.new_features),
                ("gone group", found.gone_features),
                ("new tag", found.new_tags),
                ("gone tag", found.gone_tags),
                ("count", found.changed_counts),
                ("new movie", found.new_movies),
                ("gone movie", found.gone_movies),
            ):
                lines += [f"  {label}: {name}" for name in names]
    named = {system.name for system in systems} | set(known if known is not None else (s.name for s in discover()))
    lines += [
        f"system file {path.name}: no system names it"
        for path in sorted(folder.glob("*.json"))
        if path.stem not in named
    ]
    return lines
