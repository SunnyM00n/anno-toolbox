"""The catalogue of what apps offer each other through the core: contracts, not code (design: the bus, no bus yet).

A contract names a service (a request answered by one app) or an event topic, with a version and the request and
response fields, as ``name@major.minor``. Only a catalogued contract can be provided or used. ``CATALOGUE`` is the list
(``lookup``, ``is_known``, ``parse_ref``); the value types ``SDocRef``, ``SGameFile`` and ``SImage`` are the only
objects that cross, besides plain JSON values. A schema is ``None`` while the contract's fields are not written down.
Design: ``docs/toolbox-separation-design.md`` section 4.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CALL = "call"  # asynchronous: answered on the window's thread
QUERY = "query"  # synchronous: a quick lookup that fails at once when the provider is busy or missing
EVENT = "event"  # published to every subscriber
KINDS = (CALL, QUERY, EVENT)
REF_PATTERN = re.compile(r"(?P<name>[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+)(?:@(?P<major>\d+)(?:\.(?P<minor>\d+))?)?")
Schema = dict[str, str]  # field name -> the field's type as written in the design ("str", "int", "SGameFile[]")


@dataclass(frozen=True)
class SDocRef:
    """A document one app hands to another: the game, its kind, a path or a GUID, and the project it belongs to."""

    game: str
    kind: str
    path: str = ""
    guid: int = 0
    project: str = ""


@dataclass(frozen=True)
class SGameFile:
    """A file of a game by its path inside the game's archives or folders."""

    game: str
    path: str


@dataclass(frozen=True)
class SImage:
    """A finished picture: its size, the pixel format's name and the bytes."""

    width: int
    height: int
    pixel_format: str
    data: bytes


@dataclass(frozen=True)
class SContract:
    """One catalogued contract: ``name@major.minor``, its kind, request and response schemas and a line of doc."""

    name: str
    major: int
    minor: int
    kind: str
    doc: str
    request: Schema | None = None
    response: Schema | None = None

    @property
    def ref(self) -> str:
        return f"{self.name}@{self.major}.{self.minor}"


def _call(name: str, doc: str, request: Schema | None = None, response: Schema | None = None) -> SContract:
    return SContract(name, 1, 0, CALL, doc, request, response)


def _query(name: str, doc: str, request: Schema | None = None, response: Schema | None = None) -> SContract:
    return SContract(name, 1, 0, QUERY, doc, request, response)


def _event(name: str, doc: str, payload: Schema | None = None) -> SContract:
    return SContract(name, 1, 0, EVENT, doc, payload)


_DOC_REF: Schema = {"ref": "SDocRef"}
CONTRACTS = (
    # the hand-overs of a document (design 4.1 item 3) and what today's named links do
    _call("file.view", "Show a game file in the viewer.", _DOC_REF),
    _call("object.edit", "Open a model config in the object builder.", _DOC_REF),
    _call("effect.edit", "Open an effect file in the particle editor.", _DOC_REF),
    _call("asset.show", "Show an asset in the asset editor.", _DOC_REF),
    _call("island.open", "Open an island in the island editor.", _DOC_REF),
    _call("island.place_model", "Select a model config for placing on the open island.", {"game": "str", "cfg": "str"}),
    _call("island.place_asset", "Select an asset for placing on the open island.", {"game": "str", "guid": "int"}),
    _call("file.export", "Export game files from the viewer.", {"game": "str", "paths": "str[]"}),
    _query(
        "asset.files", "The asset files' name patterns of a game, in load order.", {"game": "str"}, {"files": "str[]"}
    ),
    _call(
        "mods.diff",
        "Ask the mod diff a question about mods.",
        {"mode": "str", "game": "str", "left": "str", "right": "str", "profile": "str"},
    ),
    _call("mods.show", "Show a game's installed mods, the first one selected.", {"game": "str", "mod_ids": "str[]"}),
    # the two links that carry a project's own text lines (not named in design 4.4)
    _query("text.lines", "The project's own text lines of a game.", {"game": "str", "project": "str"}),
    _call(
        "text.write_line",
        "Write one text line into the project.",
        {"game": "str", "project": "str", "language": "str", "key": "str", "text": "str|null"},
    ),
    # the services that replace imports between apps (design 4.4)
    _call(
        "object.save_config",
        "Write a model config into the object builder's project folder.",
        {"game": "str", "path": "str", "cfg_text": "str", "project": "str"},
    ),
    _query("island.files", "The island files of a game.", {"game": "str"}, {"files": "SGameFile[]"}),
    _query(
        "island.check_files",
        "Open some of a game's islands and look up every model file they place: the configs and the report lines.",
        {"game": "str", "folder": "str", "count": "int"},
        {"configs": "str[]", "lines": "str[]"},
    ),
    _query(
        "island.render_view",
        "An island drawn from a camera, for another app's preview.",
        {"game": "str", "island": "str", "camera": "object", "size": "int[2]"},
        {"image": "SImage"},
    ),
    _query("conversion.list", "The conversions an app lists for the Converter app to run."),
    _call("conversion.run", "Run one conversion an app offers."),
    _query(
        "project.deliveries",
        "What the games that load archives hold of a project's deliveries: per game whether one is installed and which"
        " files, or the restore of a game's own files. ``action`` is ``rows`` or ``restore``.",
        {"action": "str", "games": "str[]", "settings": "object"},
        {"rows": "object[]", "restored": "bool"},
    ),
    _query("project.parts", "Each app's share of a project's mod, from the apps' manifests."),
    _query("project.folder_of", "The folder an app keeps in the open project.", {"app": "str"}, {"folder": "str"}),
    _query("selection.current", "What is selected now, per app."),
    # the topics (design 4.1 item 2 and 4)
    _event("game.selected", "The Toolbox's game selection changed."),
    _event("settings.changed", "A setting changed."),
    _event("project.changed", "The open project changed."),
    _event("live.selection", "The objects selected in the running game changed."),
    _event("file.written", "A file of a game or project was written."),
    _event("mods.changed", "The installed mods changed."),
    _event("selection.changed", "An app's selection changed.", {"app": "str", "refs": "SDocRef[]"}),
)
CATALOGUE = {contract.name: contract for contract in CONTRACTS}


def parse_ref(ref: str) -> tuple[str, int, int]:
    """(name, major, minor) of ``name``, ``name@1`` or ``name@1.2``; a missing version is 1.0. ValueError when ``ref``
    is none of those."""
    match = REF_PATTERN.fullmatch(ref)
    if match is None:
        raise ValueError(f"not a service name: {ref!r}")
    return match["name"], int(match["major"] or 1), int(match["minor"] or 0)


def lookup(ref: str) -> SContract | None:
    """The contract ``ref`` names; None when it is not catalogued or its major version is another."""
    try:
        name, major, _minor = parse_ref(ref)
    except ValueError:
        return None
    contract = CATALOGUE.get(name)
    return contract if contract is not None and contract.major == major else None


def is_known(ref: str) -> bool:
    """Whether ``ref`` names a catalogued contract."""
    return lookup(ref) is not None


def names(kind: str = "") -> list[str]:
    """The catalogued names, sorted; only ``kind`` ("call", "query" or "event") when given."""
    return sorted(name for name, contract in CATALOGUE.items() if not kind or contract.kind == kind)


_VALUE_TYPES = {"SDocRef": SDocRef, "SGameFile": SGameFile, "SImage": SImage}
_PLAIN_TYPES = {"str": str, "bool": bool, "bytes": bytes, "object": dict}


def matches(value: object, type_name: str) -> bool:
    """Whether ``value`` is of the schema type ``type_name``: a plain type, a value type, ``T[]`` (a list), ``T[n]``
    (a list of n) or ``T|null``."""
    if type_name.endswith("|null"):
        return value is None or matches(value, type_name[: -len("|null")])
    listed = re.fullmatch(r"(?P<item>[\w|]+)\[(?P<size>\d*)\]", type_name)
    if listed is not None:
        size = listed["size"]
        if not isinstance(value, list | tuple) or (size and len(value) != int(size)):
            return False
        return all(matches(item, listed["item"]) for item in value)
    if type_name == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    expected = _PLAIN_TYPES.get(type_name) or _VALUE_TYPES.get(type_name)
    return expected is not None and isinstance(value, expected)


def validate(payload: object, schema: Schema | None) -> list[str]:
    """What is wrong with ``payload`` against ``schema``, one line each naming the field; none when it fits. A
    ``None`` schema (fields not written down yet) takes any object; a field not in the schema is an error."""
    if not isinstance(payload, dict):
        return [f"the payload is {type(payload).__name__}, not an object"]
    if schema is None:
        return []
    problems = [f"field {field!r} is missing" for field in schema if field not in payload]
    problems += [f"field {field!r} is not in the contract" for field in payload if field not in schema]
    problems += [
        f"field {field!r} is not {schema[field]}"
        for field in schema
        if field in payload and not matches(payload[field], schema[field])
    ]
    return problems
