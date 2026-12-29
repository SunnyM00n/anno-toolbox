"""The system level of the reference sheet: one of 117's systems as a whole (docs/reference/asset-patterns.md, "Anno 117").

A system module in ``gamedata/patterns/game117/systems/`` names ``SYSTEMS`` (``SSystem``s): the assets that are the system's own (the
feature, balancing and configuration assets, by template and name), the scenes that show it, the property blocks and
fields of other assets that take part (``tags``), the Lua classes its panels read, and the public docs and facts we
know. ``discover`` finds them, ``collect`` reads 117's assets once for every system, ``build`` makes the file of
``gamedata/data/patterns/117/systems/`` and ``drift`` compares it with a fresh read; ``anno-toolbox patterns 117`` is the command.
The files hold no executable detail: those facts are kept out of public files.
"""

from __future__ import annotations

import importlib
import json
import pkgutil
import re
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

from .. import patterndata
from . import pattern117
from . import systems as patternsystems
from .pattern117 import SRecord
from .patternkind117 import KIND_NAME, SContext, SSelector

SYSTEM_DIR = patterndata.systems_dir("117")
EXAMPLES = 3
MAX_ENUM_VALUES = 24  # a field with more distinct words than this is text, not an enum
TOP_VALUES = 8
TOP_PATHS = 6
TOP_TEMPLATES = 10
LUA_CLASS = re.compile(r"^- `([\w.]+)` — (\d+) fields?, (\d+) methods?", re.M)


@dataclass(frozen=True, slots=True)
class SSystem:
    """One of 117's systems. ``name`` is kebab case and unique, ``area`` the module's owner.

    ``features`` are the system's own assets, ``ui_features`` the scene assets that show it; ``tags`` the property
    blocks and fields of any other asset that belong to it (found at any depth: ``IncidentInfectable``, ``Belief``);
    ``lua`` regular expressions over the names of the Lua classes its panels read (``docs/formats/lua-api.md``);
    ``kinds`` the sheet's asset kinds that belong to it; ``facts`` what is known of the system, in the game's words;
    ``movies`` regular expressions over the words of a movie's screens (2205: the screen classes and the data fields
    they name), which find the movies that show the system."""

    name: str
    area: str
    summary: str
    features: tuple[SSelector, ...] = ()
    ui_features: tuple[SSelector, ...] = ()
    tags: tuple[str, ...] = ()
    lua: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()
    facts: tuple[str, ...] = ()
    movies: tuple[str, ...] = ()


@dataclass(slots=True)
class _SGroup:
    """The assets of one selector, as they are read."""

    records: list[SRecord] = field(default_factory=list)
    enums: dict[str, Counter] = field(default_factory=dict)


@dataclass(slots=True)
class _STag:
    """Where a tag is met: the assets, their templates, the paths it stands at, its leaf values and its links."""

    guids: list[int] = field(default_factory=list)
    templates: Counter = field(default_factory=Counter)
    paths: Counter = field(default_factory=Counter)
    values: Counter = field(default_factory=Counter)
    links: dict[str, Counter] = field(default_factory=dict)


@dataclass(slots=True)
class SSystemData:
    features: dict[tuple[str, str], _SGroup] = field(default_factory=dict)
    ui_features: dict[tuple[str, str], _SGroup] = field(default_factory=dict)
    tags: dict[str, _STag] = field(default_factory=dict)
    movies: list[str] | None = None  # the movies that show the system; None when the movies were not read


@dataclass(frozen=True, slots=True)
class SSystemDrift:
    """What a fresh read says against a stored system file."""

    system: str
    new_features: list[str]
    gone_features: list[str]
    new_tags: list[str]  # a tag no asset carried before, or a template that now carries one
    gone_tags: list[str]
    changed_counts: list[str]
    new_movies: list[str] = field(default_factory=list)
    gone_movies: list[str] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return not (
            self.new_features
            or self.gone_features
            or self.new_tags
            or self.gone_tags
            or self.changed_counts
            or self.new_movies
            or self.gone_movies
        )


def discover(package: ModuleType = patternsystems) -> list[SSystem]:
    """Every system of every module of ``gamedata/patterns/game117/systems/`` (or of ``package``: 1800's sheet has its own), sorted
    by name; a name used twice or not kebab case raises ``CPatternError``."""
    systems: dict[str, SSystem] = {}
    for module_info in pkgutil.iter_modules(package.__path__):
        module = importlib.import_module(f"{package.__name__}.{module_info.name}")
        for system in getattr(module, "SYSTEMS", ()):
            if not KIND_NAME.match(system.name):
                raise patterndata.CPatternError(f"{module_info.name}: system name {system.name!r} is not kebab case")
            if system.name in systems:
                raise patterndata.CPatternError(f"system {system.name!r} is defined twice (second: {module_info.name})")
            systems[system.name] = system
    return [systems[name] for name in sorted(systems)]


def _is_enum_value(value: str) -> bool:
    return (
        bool(value) and not value.lstrip("-").isdigit() and "/" not in value and "\\" not in value and len(value) <= 48
    )


def _enum_paths(values: ET.Element) -> dict[str, str]:
    """Leaf path -> value of the textual leaves of an asset (a list item is ``*``; a name or a number is no enum)."""
    return {
        path: text
        for path, text in pattern117.leaves(values)
        if _is_enum_value(text) and not path.startswith("Standard/") and not re.match(r"^-?\d+(\.\d+)?$", text)
    }


def _tag_hits(values: ET.Element, tags: frozenset[str]) -> dict[str, list[str]]:
    """tag -> the paths (under ``Values``, list items ``*``) of the elements that carry it."""
    hits: dict[str, list[str]] = {}

    def walk(node: ET.Element, prefix: str) -> None:
        for child in node:
            step = "*" if child.tag == "Item" else child.tag
            path = f"{prefix}/{step}" if prefix else step
            if child.tag in tags:
                hits.setdefault(child.tag, []).append(path)
            walk(child, path)

    walk(values, "")
    return hits


def _under(values: ET.Element, path: str) -> list[ET.Element]:
    nodes = [values]
    for step in path.split("/"):
        nodes = [
            child
            for node in nodes
            for child in node
            if (child.tag == "Item") == (step == "*") and (step == "*" or child.tag == step)
        ]
    return nodes


def _add_tag(data: _STag, template: str, guid: int, path: str, element: ET.Element, index: dict[int, str]) -> None:
    data.templates[template] += 1
    data.paths[path] += 1
    if len(data.guids) < EXAMPLES and guid not in data.guids:
        data.guids.append(guid)
    if not len(element):
        text = (element.text or "").strip()
        if _is_enum_value(text):
            data.values[text] += 1
    for sub, text in pattern117.leaves(element):
        kind = pattern117.link_kind(text, index, frozenset(), sub.rsplit("/", 1)[-1])
        if kind:
            data.links.setdefault(sub, Counter())[kind] += 1


def collect(context: SContext, systems: list[SSystem]) -> dict[str, SSystemData]:
    """117's assets of every system, from one read of the asset list."""
    tags = frozenset(tag for system in systems for tag in system.tags)
    markers = tuple(f"<{tag}" for tag in sorted(tags))
    out = {system.name: SSystemData() for system in systems}
    selectors = [
        (system, group, selector)
        for system in systems
        for group, chosen in (("features", system.features), ("ui_features", system.ui_features))
        for selector in chosen
    ]
    wanted = {selector.template for _s, _g, selector in selectors}
    for template, block in pattern117.blocks(context.assets.m_text):
        is_feature = template in wanted
        if not is_feature and not any(marker in block for marker in markers):
            continue
        record = pattern117.record_of(template, block, context.index)
        if record is None:
            continue
        values = ET.fromstring(block).find("Values")
        if values is None:
            continue
        if is_feature:
            for system, group, selector in selectors:
                if selector.template == template and (not selector.names or re.search(selector.names, record.name)):
                    bucket = getattr(out[system.name], group).setdefault((template, selector.names), _SGroup())
                    bucket.records.append(record)
                    for path, text in _enum_paths(values).items():
                        bucket.enums.setdefault(path, Counter())[text] += 1
        for tag, paths in _tag_hits(values, tags).items():
            for system in systems:
                if tag in system.tags:
                    for path in paths:
                        element = _under(values, path)
                        if element:
                            _add_tag(
                                out[system.name].tags.setdefault(tag, _STag()),
                                template,
                                record.guid,
                                path,
                                element[0],
                                context.index,
                            )
    return out


def _group_rows(groups: dict[tuple[str, str], _SGroup], game_build: str) -> list[dict]:
    rows = []
    for (template, names), group in sorted(groups.items()):
        pattern = pattern117.build_pattern(
            f"{template}", [{"template": template, "names": names}], group.records, {}, game_build
        )
        enums = {
            path: dict(counter.most_common(TOP_VALUES))
            for path, counter in sorted(group.enums.items())
            if len(counter) <= MAX_ENUM_VALUES
        }
        rows.append(
            {
                "template": template,
                "names": names,
                "assets": pattern["assets"],
                "examples": [{"guid": r.guid, "name": r.name} for r in group.records[:EXAMPLES]],
                "components": pattern["components"],
                "links": pattern["links"],
                "enums": enums,
            }
        )
    return rows


def build(system: SSystem, data: SSystemData, game_build: str, lua_text: str = "") -> dict:
    """The system's file: its assets with their blocks, links and enum fields, the tags that take part, the Lua classes."""
    participants = []
    for tag in system.tags:
        found = data.tags.get(tag)
        if found is None:
            participants.append(
                {"tag": tag, "assets": 0, "templates": {}, "paths": {}, "examples": [], "values": {}, "links": {}}
            )
            continue
        participants.append(
            {
                "tag": tag,
                "assets": sum(found.templates.values()),
                "templates": dict(found.templates.most_common(TOP_TEMPLATES)),
                "paths": dict(found.paths.most_common(TOP_PATHS)),
                "examples": found.guids,
                "values": dict(found.values.most_common(TOP_VALUES)) if len(found.values) <= MAX_ENUM_VALUES else {},
                "links": {sub: dict(kinds.most_common(TOP_TEMPLATES)) for sub, kinds in sorted(found.links.items())},
            }
        )
    classes = [
        {"class": name, "fields": int(fields), "methods": int(methods)}
        for name, fields, methods in LUA_CLASS.findall(lua_text)
        if any(re.search(pattern, name) for pattern in system.lua)
    ]
    built = {
        "system": system.name,
        "area": system.area,
        "summary": system.summary,
        "game_build": game_build,
        "features": _group_rows(data.features, game_build),
        "ui_features": _group_rows(data.ui_features, game_build),
        "participants": participants,
        "lua": classes,
        "kinds": list(system.kinds),
        "facts": list(system.facts),
    }
    if data.movies is not None:
        built["movies"] = sorted(data.movies)
    return built


def render(file: dict) -> str:
    """The file's text: a head, then one feature group, participant and class per line, so a diff reads row by row."""
    head = {key: file[key] for key in ("system", "area", "summary", "game_build", "kinds", "facts")}
    if "movies" in file:
        head["movies"] = file["movies"]
    lines = [json.dumps(head, ensure_ascii=False)[:-1]]
    for key in ("features", "ui_features", "participants", "lua"):
        rows = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in file[key])
        lines.append(f', "{key}": [\n{rows}\n ]' if rows else f', "{key}": []')
    return "\n".join(lines) + "\n}\n"


def system_path(name: str, system_dir: Path | None = None) -> Path:
    return (system_dir or SYSTEM_DIR) / f"{name}.json"


def read(name: str, system_dir: Path | None = None) -> dict | None:
    """The stored file of ``name``, ``None`` when there is none; a file that is not a system file raises
    ``CPatternError``."""
    path = system_path(name, system_dir)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise patterndata.CPatternError(f"system file {path} is not readable: {error}") from error
    if not isinstance(data, dict) or not all(isinstance(data.get(key), list) for key in ("features", "participants")):
        raise patterndata.CPatternError(f"system file {path} is not a system: no features and participants")
    return data


def drift(stored: dict, fresh: dict) -> SSystemDrift:
    """What changed between a stored file and a fresh one: the groups, the tags and the templates that carry them,
    the asset counts."""

    def feature_ids(file: dict) -> dict[str, dict]:
        return {
            f"{row['template']} {row['names']}".strip(): row for key in ("features", "ui_features") for row in file[key]
        }

    old, new = feature_ids(stored), feature_ids(fresh)
    changed = [
        f"{name}: {old[name]['assets']} -> {new[name]['assets']}"
        for name in old.keys() & new.keys()
        if old[name]["assets"] != new[name]["assets"]
    ]
    old_tags = {row["tag"]: row for row in stored["participants"]}
    new_tags = {row["tag"]: row for row in fresh["participants"]}
    added, removed = [], []
    for tag in sorted(old_tags.keys() | new_tags.keys()):
        before, after = set(old_tags.get(tag, {}).get("templates", {})), set(new_tags.get(tag, {}).get("templates", {}))
        added += [f"{tag} on {template}" for template in sorted(after - before)]
        removed += [f"{tag} on {template}" for template in sorted(before - after)]
        if tag in old_tags and tag in new_tags and old_tags[tag]["assets"] != new_tags[tag]["assets"]:
            changed.append(f"{tag}: {old_tags[tag]['assets']} -> {new_tags[tag]['assets']}")
    old_lua, new_lua = {row["class"] for row in stored.get("lua", [])}, {row["class"] for row in fresh.get("lua", [])}
    old_movies, new_movies = set(stored.get("movies", [])), set(fresh.get("movies", []))
    has_movies = "movies" in fresh  # a fresh file without the key did not read the movies: nothing to compare
    return SSystemDrift(
        fresh["system"],
        sorted(new.keys() - old.keys()) + [f"lua {name}" for name in sorted(new_lua - old_lua)],
        sorted(old.keys() - new.keys()) + [f"lua {name}" for name in sorted(old_lua - new_lua)],
        added,
        removed,
        changed,
        sorted(new_movies - old_movies) if has_movies else [],
        sorted(old_movies - new_movies) if has_movies else [],
    )
