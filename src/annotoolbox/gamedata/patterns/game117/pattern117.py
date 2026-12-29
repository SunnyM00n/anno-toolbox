"""The asset patterns: the structure 117's assets of one kind share, the asset side of the reference sheet.

``scan`` reads the assets of a list into ``SRecord``s (the property blocks an asset carries, the assets and files its
fields link to), ``build_pattern`` counts them for one kind (component shares and link paths with example GUIDs),
``render_pattern`` writes the file of ``gamedata/data/patterns/117/kinds/``. ``gamedata.patterns.game117.patternkind117`` finds the kinds and
runs them, ``gamedata.patterns.game117.patternreport117`` holds a converted mod against them (docs/reference/asset-patterns.md, "Anno 117").
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from ....mod import asset117
from .. import patterndata

PATTERN_DIR = patterndata.kinds_dir("117")
EXAMPLES = 3  # example GUIDs per component and per link
TARGETS = 6  # link targets kept per path
_TAG = re.compile(r"<(/?)Asset>")
_TEMPLATE = re.compile(r"<Asset>\s*<Template>([^<]+)</Template>")
_STANDARD_GUID = re.compile(r"<Standard>\s*<GUID>(\d+)</GUID>")
_FILE = re.compile(r"^[\w .\-]+(?:[/\\][\w .\-]+)+\.([A-Za-z0-9]{2,5})$")
_NUMBER = re.compile(r"^-?\d+$")
TEXT_DIGITS = 12  # 117's own text ids are this long; no GUID of either game is (``link_kind``)
TEXT_FIELD = re.compile(r"(Text|Name|Description|Headline|Title|Caption|Label|Hint|Body|Message|OasisId)$")
REFERENCED_BY = {
    "asset": "guid",
    "file": "path",
    "text": "text line",
    "key": "dataset member",
    "audio": "audio id",
}  # how a link names its target


@dataclass(frozen=True, slots=True)
class SRecord:
    """One asset (or one file of a file kind): its template, GUID and name, the property blocks (sections) it carries
    and its links as (path, kind): ``asset:<Template>``, ``asset:?`` (a GUID not in the index), ``file:.cfg``, ``text``."""

    template: str
    guid: int
    name: str
    components: tuple[str, ...]
    links: tuple[tuple[str, str], ...]


def blocks(text: str) -> Iterator[tuple[str, str]]:
    """(template, text) of each top-level ``<Asset>`` of ``text``; an asset nested in another is part of it."""
    depth, start = 0, 0
    for tag in _TAG.finditer(text):
        if tag.group(1):
            depth -= 1
            if depth == 0:
                block = text[start : tag.end()]
                found = _TEMPLATE.match(block)
                if found:
                    yield found.group(1), block
        else:
            if depth == 0:
                start = tag.start()
            depth += 1


def build_index(text: str) -> dict[int, str]:
    """GUID -> template of every top-level asset with a ``Standard`` GUID."""
    index: dict[int, str] = {}
    for template, block in blocks(text):
        found = _STANDARD_GUID.search(block)
        if found:
            index[int(found.group(1))] = template
    return index


def leaves(node: ET.Element, prefix: str = "") -> Iterator[tuple[str, str]]:
    for child in node:
        path = f"{prefix}/{'*' if child.tag == 'Item' else child.tag}" if prefix else child.tag
        if len(child):
            yield from leaves(child, path)
        elif child.text and child.text.strip():
            yield path, child.text.strip()


def link_kind(value: str, index: dict[int, str], text_ids: frozenset[int] = frozenset(), field: str = "") -> str | None:
    """What a field's text links to: an asset (by GUID), a file (by its extension), a text line, or nothing.

    A number is told apart by what it names and by the field's name, not by its length (our text ids and our GUIDs both
    have nine digits, and 1,700 of our text lines are keyed by a GUID): in a field whose name says text
    (``TEXT_FIELD``) a number that is one of the mod's text lines (``text_ids``) is a text line; else a number in
    ``index`` is an asset; else one that is only a text line's id is a GUID of an asset the scan does not hold
    (``asset:?``); else it is a text line when it has ``TEXT_DIGITS`` digits (117's own ids), and no link when not."""
    found = _FILE.match(value)
    if found:
        return f"file:.{found.group(1).lower()}"
    if not _NUMBER.match(value):
        return None
    number = int(value)
    if number in text_ids and TEXT_FIELD.search(field):
        return "text"
    if number in index:
        return f"asset:{index[number]}"
    if number in text_ids:
        return "asset:?"
    return "text" if len(value.lstrip("-")) >= TEXT_DIGITS else None


def record_of(
    template: str, block: str, index: dict[int, str], text_ids: frozenset[int] = frozenset()
) -> SRecord | None:
    """The record of one asset block; ``None`` for a block that is not well formed or has no ``Values``."""
    try:
        values = ET.fromstring(block).find("Values")
    except ET.ParseError:
        return None
    if values is None:
        return None
    guid = values.findtext("Standard/GUID") or "0"
    links = set()
    for path, value in leaves(values):
        field = path.rsplit("/", 1)[-1]
        # a text field that holds the asset's own GUID is a text line keyed by it (our name or description)
        kind = "text" if value == guid and TEXT_FIELD.search(field) else link_kind(value, index, text_ids, field)
        if kind and not path.startswith("Standard/GUID"):
            links.add((path, kind))
    return SRecord(
        template,
        int(guid) if guid.isdigit() else 0,
        values.findtext("Standard/Name") or "",
        tuple(dict.fromkeys(child.tag for child in values)),
        tuple(sorted(links)),
    )


def scan(
    text: str, templates: Iterable[str], index: dict[int, str], text_ids: frozenset[int] = frozenset()
) -> dict[str, list[SRecord]]:
    """The records of the assets of ``templates`` in ``text``, by template (``text_ids``: the text lines of the mod)."""
    wanted = set(templates)
    out: dict[str, list[SRecord]] = {template: [] for template in wanted}
    for template, block in blocks(text):
        if template in wanted:
            record = record_of(template, block, index, text_ids)
            if record is not None:
                out[template].append(record)
    return out


def templates_of(text: str) -> Counter:
    """How many top-level assets of ``text`` use each template."""
    return Counter(template for template, _ in blocks(text))


def template_components(templates_xml: str, template: str) -> list[str]:
    """The property blocks ``template``'s defaults in ``templates.xml`` give every asset of it."""
    return sorted({path.split("/")[0] for path in asset117.template_paths(templates_xml, template)})


def build_pattern(
    kind: str, selectors: list[dict], records: list[SRecord], defaults: dict[str, list[str]], game_build: str
) -> dict:
    """The pattern of one kind: its property blocks and links with counts and example GUIDs."""
    components: dict[str, list[int]] = {}
    links: dict[str, dict[str, list[int]]] = {}
    for record in records:
        for name in record.components:
            components.setdefault(name, []).append(record.guid)
        for path, link in record.links:
            links.setdefault(path, {}).setdefault(link, []).append(record.guid)
    return {
        "kind": kind,
        "game_build": game_build,
        "assets": len(records),
        "selectors": selectors,
        "templates": dict(sorted(Counter(record.template for record in records).items())),
        "template_defaults": {name: defaults[name] for name in sorted(defaults)},
        "components": [
            {"name": name, "count": len(guids), "examples": guids[:EXAMPLES]}
            for name, guids in sorted(components.items(), key=lambda item: (-len(item[1]), item[0]))
        ],
        "links": [
            _link_row(path, kinds)
            for path, kinds in sorted(links.items(), key=lambda item: (-sum(len(g) for g in item[1].values()), item[0]))
        ],
    }


def _link_row(path: str, kinds: dict[str, list[int]]) -> dict:
    count = len({guid for guids in kinds.values() for guid in guids})
    top = sorted(kinds.items(), key=lambda item: (-len(item[1]), item[0]))
    return {
        "path": path,
        "ref": REFERENCED_BY[top[0][0].split(":")[0]],
        "count": count,
        "targets": {link: len(guids) for link, guids in top[:TARGETS]},
        "examples": top[0][1][:EXAMPLES],
    }


def render_pattern(pattern: dict) -> str:
    """The pattern file's text: the head, then one component and one link per line."""
    head = {
        key: pattern[key] for key in ("kind", "game_build", "assets", "selectors", "templates", "template_defaults")
    }
    rows = lambda key: ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in pattern[key])  # noqa: E731
    return (
        json.dumps(head, ensure_ascii=False)[:-1]
        + f',\n "components": [\n{rows("components")}\n ],\n "links": [\n{rows("links")}\n ]\n}}\n'
    )


def pattern_path(kind: str, pattern_dir: Path | None = None) -> Path:
    return (pattern_dir or PATTERN_DIR) / f"{kind}.json"


def read_pattern(kind: str, pattern_dir: Path | None = None) -> dict | None:
    """The pattern file of ``kind``, ``None`` when there is none; a file that is not a pattern raises
    ``CPatternError``."""
    path = pattern_path(kind, pattern_dir)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise patterndata.CPatternError(f"pattern file {path} is not readable: {error}") from error
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("components"), list)
        or not isinstance(data.get("links"), list)
    ):
        raise patterndata.CPatternError(f"pattern file {path} is not a pattern: no components and links")
    return data
