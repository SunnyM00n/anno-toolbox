"""2205's datasets (the enums' members) as a stored table, so ``check`` sees a list that gained or lost a member.

``read(tree)`` takes ``data/config/game/datasets.xml`` (195 lists, each a ``Name`` and its ``Items``); ``update`` writes
``gamedata/data/patterns/2205/datasets.json`` and ``check`` names the lists and members that differ from a fresh read. The
properties' fields name their list in the schema (``gamedata.patterns.game2205.pattern2205``); an enum field of a system file holds members of it
(docs/asset-patterns-2205.md, "What is read").
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from ....infra import buildcache
from .. import patterndata

DATASET_FILE = "data/config/game/datasets.xml"
DATASET_PATH = patterndata.datasets_path("2205")


def read(tree) -> dict[str, tuple[str, ...]]:
    """List name -> its members in the file's order. A file that is missing or not XML raises ``CPatternError``; a list
    named twice keeps the members of the last."""
    try:
        root = ET.fromstring(tree.read_text(DATASET_FILE))
    except (ET.ParseError, OSError, KeyError) as error:
        raise patterndata.CPatternError(f"{DATASET_FILE} is not readable: {error}") from error
    found: dict[str, tuple[str, ...]] = {}
    for one in root.iter("DataSet"):
        name = (one.findtext("Name") or "").strip()
        if name:
            found[name] = tuple(
                member.strip() for item in one.iterfind("Items/Item") if (member := item.findtext("Name") or "").strip()
            )
    return found


def render(datasets: dict[str, tuple[str, ...]], game_build: str) -> str:
    """The table's text: a head, then one list per line so a diff reads list by list."""
    rows = ",\n".join(
        f"  {json.dumps(name)}: {json.dumps(list(members))}" for name, members in sorted(datasets.items())
    )
    return f'{{\n"game_build": {json.dumps(game_build)},\n"datasets": {{\n{rows}\n}}\n}}\n'


def update(datasets: dict[str, tuple[str, ...]], game_build: str, path: Path | None = None) -> list[str]:
    """Write the table; the line says how many lists and members it holds."""
    target = path or DATASET_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    buildcache.write_atomic(target, render(datasets, game_build).encode("utf-8"))
    return [f"datasets: {len(datasets)} lists, {sum(len(members) for members in datasets.values())} members"]


def stored(path: Path | None = None) -> dict[str, tuple[str, ...]] | None:
    """The stored table, ``None`` when there is none; a file that is not a table raises ``CPatternError``."""
    source = path or DATASET_PATH
    if not source.is_file():
        return None
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise patterndata.CPatternError(f"datasets file {source} is not readable: {error}") from error
    lists = data.get("datasets") if isinstance(data, dict) else None
    if not isinstance(lists, dict) or not all(isinstance(members, list) for members in lists.values()):
        raise patterndata.CPatternError(f"datasets file {source} is not a table: no lists of members")
    return {name: tuple(members) for name, members in lists.items()}


def check(datasets: dict[str, tuple[str, ...]], path: Path | None = None) -> list[str]:
    """What a fresh read says against the stored table: a list new or gone, a member new or gone; a missing table is a line."""
    kept = stored(path)
    if kept is None:
        return ["datasets: no file (run update)"]
    lines = []
    for name in sorted(kept.keys() | datasets.keys()):
        if name not in datasets:
            lines.append(f"datasets: gone list {name}")
        elif name not in kept:
            lines.append(f"datasets: new list {name}")
        else:
            lines += [f"datasets: new member {name}.{member}" for member in datasets[name] if member not in kept[name]]
            lines += [f"datasets: gone member {name}.{member}" for member in kept[name] if member not in datasets[name]]
    return lines
