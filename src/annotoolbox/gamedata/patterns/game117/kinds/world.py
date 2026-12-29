"""The world kinds of the asset reference sheet: the session, the region, the participants, the game setup presets, the
map template and island assets, and the island and map-template files.

The asset kinds select 117's assets by template and name. The file kinds have no assets: ``records`` reads one FileDB
document or text file per record, its sections (the tags down to ``SECTION_DEPTH``, a list entry written ``#``) as
components and the files its text fields name as links (docs/reference/asset-patterns.md "Anno 117"). These kinds count
how many of 117's files carry each section.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from .....formats import a7mread, filedb, framecompare
from .....sources.anno117 import CAnno117Files
from ... import patterndata
from .. import pattern117
from ..pattern117 import SRecord
from ..patternkind117 import SContext, SKind, SSelector

AREA = "world"
SECTION_DEPTH = 3  # tags down to this depth are sections; deeper ones only carry links
TEXT_BYTES = (8, 400)  # an attribute this long may be a file name; others are data
LIST_ENTRY = "#"  # the name a list entry's tag starts with
ISLANDS = "/islands/"  # the folder name of 117's island files


def _text_of(data: bytes) -> str | None:
    """An attribute's text if it holds a short ASCII or UTF-16 string, else ``None``."""
    if not TEXT_BYTES[0] <= len(data) <= TEXT_BYTES[1]:
        return None
    if all(32 <= byte < 127 for byte in data):
        return data.decode("ascii")
    if len(data) % 2 == 0 and not any(data[1::2]) and all(32 <= byte < 127 for byte in data[::2]):
        return data[::2].decode("ascii")
    return None


def _label(name: str) -> str:
    return LIST_ENTRY if name.startswith(LIST_ENTRY) else name


def _walk(tag: filedb.STag, path: str, depth: int, sections: dict, links: set) -> None:
    for child in tag.children:
        here = f"{path}/{_label(child.name)}" if path else _label(child.name)
        if isinstance(child, filedb.STag):
            if depth < SECTION_DEPTH:
                sections[here] = None
            _walk(child, here, depth + 1, sections, links)
            continue
        text = _text_of(child.data)
        kind = pattern117.link_kind(text, {}) if text else None
        if kind and kind.startswith("file:"):
            links.add((here, kind))


def document_record(template: str, number: int, name: str, root: filedb.STag | None) -> SRecord:
    """The record of one FileDB document: its sections and the files its text fields name (a ``None`` document, one that
    could not be read, is a record with nothing)."""
    sections: dict[str, None] = {}
    links: set[tuple[str, str]] = set()
    if root is not None:
        _walk(root, "", 0, sections, links)
    return SRecord(template, number, name, tuple(sections), tuple(sorted(links)))


def text_record(template: str, number: int, name: str, text: str | None) -> SRecord:
    """The record of one editor text file (``.a7te``): the tags down to the second level; no links."""
    sections: dict[str, None] = {}
    try:
        root = ET.fromstring(text) if text is not None else None
    except ET.ParseError:
        root = None
    if root is not None:
        for child in root:
            sections[f"{root.tag}/{child.tag}"] = None
            for grandchild in child:
                sections[f"{root.tag}/{child.tag}/{grandchild.tag}"] = None
    return SRecord(template, number, name, tuple(sections), ())


def island_document(member: str) -> Callable[[bytes], filedb.STag]:
    """The reader of one member's document of an island file."""
    return lambda data: filedb.read(a7mread.members(data, member)[0])


def template_document(data: bytes) -> filedb.STag:
    """A map template's ``gamedata.data`` document."""
    return framecompare.read_document(data, ".a7t")


def plain_document(data: bytes) -> filedb.STag:
    """A file that is one FileDB document as it is."""
    return filedb.read(data)


def text_document(data: bytes) -> str:
    """A file that is text."""
    return data.decode("utf-8", errors="replace")


def build_record(template: str, number: int, name: str, load: Callable[[], object], parse: Callable) -> SRecord | None:
    """One record, or ``None`` for a file that cannot be read."""
    try:
        parsed = parse(load())
    except (ValueError, OSError, KeyError, IndexError):
        return None
    if isinstance(parsed, str):
        return text_record(template, number, name, parsed)
    return document_record(template, number, name, parsed)


@dataclass(frozen=True, slots=True)
class SFileKind:
    """A kind whose records are files: the files of ``suffix`` (under the folder ``only``, when given) read by
    ``parse`` as a ``template``."""

    summary: str
    suffix: str
    template: str
    parse: Callable
    only: str = ""


def read_files(context: SContext, file_kind: SFileKind) -> list[SRecord]:
    """117's files of the kind, one record each; a file that cannot be read raises."""
    files = CAnno117Files(context.assets.maindata.parent)
    out = []
    for path in sorted(p for p in files.iter_paths("data/", file_kind.suffix) if file_kind.only in p):
        record = build_record(
            file_kind.template, len(out) + 1, path, lambda path=path: files.read(path), file_kind.parse
        )
        if record is None:
            raise patterndata.CPatternError(f"117's file {path} cannot be read as a {file_kind.template}")
        out.append(record)
    return out


FILE_KINDS = {
    "world-island-gamedata": SFileKind(
        "an island's game data: the session managers and the objects",
        ".a7m",
        "gamedata",
        island_document("gamedata.data"),
        ISLANDS,
    ),
    "world-island-rd3d": SFileKind(
        "an island's terrain: the height levels, props and ground materials",
        ".a7m",
        "rd3d",
        island_document("rd3d.data"),
        ISLANDS,
    ),
    "world-island-info": SFileKind("an island's .a7minfo", ".a7minfo", "a7minfo", plain_document, ISLANDS),
    "world-template-gamedata": SFileKind("a map template's .a7t", ".a7t", "a7t", template_document),
    "world-template-info": SFileKind(
        "a map template's .a7tinfo: the placed islands", ".a7tinfo", "a7tinfo", plain_document
    ),
    "world-template-editor": SFileKind("a map template's .a7te: the editor's level", ".a7te", "a7te", text_document),
}


KINDS = (
    SKind("world-session", AREA, "a session: a province's session asset", (SSelector("SessionModerate"),)),
    SKind("world-region", AREA, "a region of the world map", (SSelector("Region"),)),
    SKind(
        "world-participant-trader",
        AREA,
        "a third party's trader or character that owns a harbor",
        (SSelector("Participant 3rdParty"),),
    ),
    SKind(
        "world-participant-rival",
        AREA,
        "a rival (second party): one master asset in 117",
        (SSelector("Participant 2ndParty (Rival)"),),
    ),
    SKind(
        "world-participant-pirate",
        AREA,
        "a pirate (third party with a fleet): one master asset in 117",
        (SSelector("Participant 3rdParty Pirate"),),
    ),
    SKind(
        "world-difficulty-preset",
        AREA,
        "a game setup preset: the difficulty and the start choices",
        (SSelector("DifficultySetup"),),
    ),
    SKind("world-map-type", AREA, "a map type of the game setup", (SSelector("MapTemplateType"),)),
    SKind("world-map-template", AREA, "a map template asset", (SSelector("MapTemplate"),)),
    SKind("world-random-island", AREA, "an island of the random map generator", (SSelector("RandomIsland"),)),
    SKind("world-fertility", AREA, "a fertility: which goods an island's soil grows", (SSelector("Fertility"),)),
    SKind("world-fertility-set", AREA, "the fertilities of a region's islands", (SSelector("FertilitySet"),)),
    *(SKind(name, AREA, one.summary, records=partial(read_files, file_kind=one)) for name, one in FILE_KINDS.items()),
)
