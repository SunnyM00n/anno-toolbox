"""The condition and action templates of 2205's triggers by name, joined into one stored table.

A condition or an action is a template of the schema whose name starts with ``Condition`` or ``Action``, written as a
value in the assets that use it (``quest-logic``). ``read(sheet)`` lists every such template of the schema with how many
assets name it; ``update`` writes ``gamedata/data/patterns/2205/triggers.json`` and ``check`` names the templates that are
new, gone, or have become used or unused (docs/system-patterns-2205.md, "What the system level does not say").
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ....infra import buildcache
from .. import patterndata
from ..game2070.pattern2070 import SSheet

TRIGGER_PATH = patterndata.DATA_DIR / "2205" / "triggers.json"
_NAME = re.compile(r"^(Condition|Action)[A-Z]\w*$")
CONDITION, ACTION = "condition", "action"


def _leaf_values(node) -> set[str]:
    """The text of every leaf of a read asset value tree (a dict of tags, a list of items or a leaf)."""
    if isinstance(node, dict):
        return {text for value in node.values() for text in _leaf_values(value)}
    if isinstance(node, list):
        return {text for value in node for text in _leaf_values(value)}
    return {str(node)}


def read(sheet: SSheet) -> dict[str, dict]:
    """Template name -> ``{"kind": "condition" | "action", "assets": the assets that name it}``, for every template of
    the schema that is a condition or an action."""
    found = {
        name: {"kind": CONDITION if name.startswith(CONDITION.capitalize()) else ACTION, "assets": 0}
        for name in sheet.template_blocks
        if _NAME.match(name)
    }
    for asset in sheet.assets:
        for text in _leaf_values(asset.values) & found.keys():
            found[text]["assets"] += 1
    return dict(sorted(found.items()))


def render(table: dict[str, dict], game_build: str) -> str:
    """The table's text: a head, then one template per line."""
    rows = ",\n".join(f"  {json.dumps(name)}: {json.dumps(row)}" for name, row in table.items())
    return f'{{\n"game_build": {json.dumps(game_build)},\n"triggers": {{\n{rows}\n}}\n}}\n'


def update(table: dict[str, dict], game_build: str, path: Path | None = None) -> list[str]:
    """Write the table; the line says how many conditions and actions it holds."""
    target = path or TRIGGER_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    buildcache.write_atomic(target, render(table, game_build).encode("utf-8"))
    conditions = sum(1 for row in table.values() if row["kind"] == CONDITION)
    used = sum(1 for row in table.values() if row["assets"])
    return [f"triggers: {conditions} conditions, {len(table) - conditions} actions, {used} used"]


def stored(path: Path | None = None) -> dict[str, dict] | None:
    """The stored table, ``None`` when there is none; a file that is not a table raises ``CPatternError``."""
    source = path or TRIGGER_PATH
    if not source.is_file():
        return None
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise patterndata.CPatternError(f"triggers file {source} is not readable: {error}") from error
    rows = data.get("triggers") if isinstance(data, dict) else None
    if not isinstance(rows, dict) or not all(isinstance(row, dict) and "assets" in row for row in rows.values()):
        raise patterndata.CPatternError(f"triggers file {source} is not a table: no templates with counts")
    return rows


def check(table: dict[str, dict], path: Path | None = None) -> list[str]:
    """What a fresh read says against the stored table: a template new or gone, one that is now used or unused; a
    missing table is a line."""
    kept = stored(path)
    if kept is None:
        return ["triggers: no file (run update)"]
    lines = []
    for name in sorted(kept.keys() | table.keys()):
        if name not in table:
            lines.append(f"triggers: gone {kept[name].get('kind', 'template')} {name}")
        elif name not in kept:
            lines.append(f"triggers: new {table[name]['kind']} {name}")
        elif bool(kept[name]["assets"]) != bool(table[name]["assets"]):
            lines.append(f"triggers: {name} is now {'used' if table[name]['assets'] else 'unused'}")
    return lines
