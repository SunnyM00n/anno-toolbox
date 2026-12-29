"""A game's texts of one language as a table of entries: which languages a game has, which files hold one, and the
rules by which a key that occurs twice is read (docs/apps/text-editor.md, "What each game's text files are").

``languages(files, layout)`` lists them, ``read_language`` reads one into a ``SLoaded`` (the table and the files it came
from, which a rewrite needs), ``read_names`` reads 117's editor names, groups and variations. ``files`` is a
``gamedata/assets.gamefiles.CGameFiles``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ...sources import loca2070
from ..assets.gamefiles import CGameFiles, SLayout, line_files
from . import textfiles

# Every language file Anno 117 ships in data/base/config/gui/ (docs/engine-texts.md), English first.
TEXT_LANGUAGES = (
    "english",
    "german",
    "french",
    "italian",
    "spanish",
    "polish",
    "russian",
    "brazilian",
    "japanese",
    "korean",
    "simplified_chinese",
    "traditional_chinese",
)
NOT_LANGUAGES = {"metadata"}  # files of the same name pattern that hold no texts of a language
_ENTRY = re.compile(r"<Text>(.*?)</Text>", re.S)
_FIELD = re.compile(r"<(LineId|Name|FolderId|MasterId|VariationId)>(.*?)</\1>", re.S)


@dataclass(frozen=True)
class SEntry:
    id: str
    text: str
    file: str  # the path in the game it is read from
    name: str = ""  # 117: the editor's name of the line
    group: str = ""  # the first word of the name; the file's name for the games with several files
    folder: str = ""  # 117: the line's text group (``FolderId``), an id the game's data gives no name
    master: str = ""  # 117: the line this one is a variation of (the other portrait's or the gamepad's twin)
    kind: str = ""  # 117: what the variation is for (``VariationId``)


@dataclass(frozen=True)
class SMeta:
    """What 117's ``texts_metadata.xml`` says of a line."""

    name: str = ""
    folder: str = ""
    master: str = ""
    kind: str = ""

    @property
    def group(self) -> str:
        return self.name.split(" ", 1)[0] if self.name else ""


@dataclass
class STable:
    """The entries of one language in file order, by id (``get``); ``twins``: a line's variations by the line's id."""

    entries: list[SEntry] = field(default_factory=list)
    by_id: dict[str, SEntry] = field(default_factory=dict)
    twins: dict[str, list[str]] = field(default_factory=dict)

    def get(self, key: str) -> SEntry | None:
        return self.by_id.get(key)

    def __len__(self) -> int:
        return len(self.entries)

    def __contains__(self, key: str) -> bool:
        return key in self.by_id


@dataclass
class SLoaded:
    """One language read: the table and the parsed files (path -> ``STextFile``, in the order the game reads them)."""

    language: str
    table: STable
    files: dict[str, textfiles.STextFile]


def language_title(name: str) -> str:
    """A language's folder name as a title: `german_formal` is "German Formal"."""
    return " ".join(part.capitalize() for part in name.split("_"))


def style_of(layout: SLayout) -> str:
    return textfiles.LINES if layout.text_format == "lines" else textfiles.XML


def languages(files: CGameFiles, layout: SLayout) -> dict[str, str]:
    """Language -> its name in the game's paths, for those the install holds (the layout's own list where it has one:
    2205 has two files that are no language)."""
    found: dict[str, str] = {}
    if not layout.texts:
        return found
    if style_of(layout) == textfiles.LINES:
        for name, code in layout.languages:
            if line_files(files, layout, name):
                found[name] = code
        return found
    allowed = {language_name for language_name, _ in layout.languages}
    for path in files.glob(layout.texts.format(language="*")):
        token = path.rsplit("/", 1)[-1].removeprefix("texts_").removesuffix(".xml")
        if token not in NOT_LANGUAGES and (not allowed or token in allowed):
            found[token] = token
    return dict(sorted(found.items()))


def paths_of(files: CGameFiles, layout: SLayout, language: str) -> list[str]:
    """The files of a language in the order the game reads them (the developer files of 2070 first: they only fill gaps)."""
    if style_of(layout) == textfiles.LINES:
        found = line_files(files, layout, language)
        return sorted(found, key=lambda p: p.rsplit("/", 1)[-1] not in loca2070.DEVELOPER_TEXT_FILES)
    path = layout.texts.format(language=layout.language_code(language))
    return [path] if files.exists(path) else []


def read_language(files: CGameFiles, layout: SLayout, language: str, names: dict[str, SMeta] | None = None) -> SLoaded:
    """A language's table. A key twice: the first entry wins in the XML files (the game's table keeps the first), the
    last in the line files (a later file overrides). ``names``: ``read_names``' answer, for the editor names and the
    variations."""
    style, loaded = style_of(layout), {}
    for path in paths_of(files, layout, language):
        loaded[path] = textfiles.parse(path, files.read(path), style)
    table = STable()
    for path, parsed in loaded.items():
        stem = path.rsplit("/", 1)[-1].removesuffix(".txt")
        for slot in parsed.slots:
            meta = (names or {}).get(slot.key, SMeta())
            group = meta.group or (stem if style == textfiles.LINES else "")
            entry = SEntry(slot.key, slot.value, path, meta.name, group, meta.folder, meta.master, meta.kind)
            table.entries.append(entry)
            if style == textfiles.LINES or slot.key not in table.by_id:
                table.by_id[slot.key] = entry
                if meta.master:
                    table.twins.setdefault(meta.master, []).append(slot.key)
    return SLoaded(language, table, loaded)


def read_names(files: CGameFiles, layout: SLayout) -> dict[str, SMeta]:
    """117's ``texts_metadata.xml`` by line id; empty for the games without one."""
    path = layout.texts.format(language="metadata") if layout.texts else ""
    if not path or style_of(layout) != textfiles.XML or not files.exists(path):
        return {}
    out: dict[str, SMeta] = {}
    for block in _ENTRY.finditer(files.read(path).decode("utf-8", "replace")):
        fields = {k: value.strip() for k, value in _FIELD.findall(block.group(1))}
        if "LineId" in fields:
            out[fields["LineId"]] = SMeta(
                fields.get("Name", ""),
                fields.get("FolderId", ""),
                fields.get("MasterId", ""),
                fields.get("VariationId", ""),
            )
    return out
