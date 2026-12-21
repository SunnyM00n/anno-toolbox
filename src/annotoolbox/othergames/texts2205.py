"""Anno 2205's text files read on demand: a language's file is indexed once, then only the wanted entries are read.

``CTextTable2205(ui_files, cache, stamp)``: ``languages()`` lists the install's, ``texts(language, ids)`` returns the
texts of those ids (ids the file lacks are left out), ``named_by`` the entries that insert an id with
``[GUIDNAME <id>]``, ``tags()`` the game's text tags. With a ``cache`` folder the file's copy and its index are kept
there for the build ``stamp``; a damaged or missing file raises ``CTexts2205Error``.
docs/formats/anno2205-ui-format.md, "Texts, text tags and a screen's data".
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

from ..gamedata import texttags
from ..infra import buildcache
from . import ui2205

TEXTS = "data/config/gui/texts_{language}.xml"
DATASETS = "data/config/game/datasets.xml"
LANGUAGES = ("english", "french", "german", "polish", "russian", "spanish")  # the files that are a language
SOURCE = "english"
FORMAT = 1
_ENTRY = re.compile(rb"<Text>\s*<GUID>\s*(-?\d+)\s*</GUID>\s*<Text(?:\s*/>|>(.*?)</Text>)\s*</Text>", re.S)
_INSERTED = re.compile(rb"\[GUIDNAME (\d+)\]")
_ENTITY = re.compile(r"&(#x[0-9a-fA-F]+|#[0-9]+|lt|gt|amp|quot|apos);")
_NAMED = {"lt": "<", "gt": ">", "amp": "&", "quot": '"', "apos": "'"}


class CTexts2205Error(ValueError):
    """A text file of the install is missing or holds no text entries (the reason is the message)."""


@dataclass
class _SLanguage:
    """One language as read: where each entry's text lies in the file, and who inserts whom."""

    spans: dict[str, tuple[int, int]]  # text id -> (offset, length) of its text's bytes
    named: dict[str, tuple[str, ...]]  # text id -> the ids of the entries that insert it
    raw: bytes | None = None  # the file's bytes where no copy is kept
    copy: Path | None = None  # the kept copy the entries are read from


def decode_entry(data: bytes) -> str:
    """An entry's text as shown: its XML escapes resolved and its line ends plain."""

    def one(match: re.Match) -> str:
        name = match.group(1)
        if name in _NAMED:
            return _NAMED[name]
        code = int(name[2:], 16) if name.startswith("#x") else int(name[1:])
        return chr(code) if 0 < code <= 0x10FFFF and not 0xD800 <= code < 0xE000 else match.group()

    return _ENTITY.sub(one, data.decode("utf-8", "replace")).replace("\r\n", "\n")


def index_of(raw: bytes) -> tuple[dict[str, tuple[int, int]], dict[str, tuple[str, ...]]]:
    """Where each entry's text lies in a text file (the first entry of an id counts, as in the game) and, per id,
    the entries that insert it with ``[GUIDNAME <id>]``. ``CTexts2205Error`` for a file without entries."""
    spans: dict[str, tuple[int, int]] = {}
    named: dict[str, list[str]] = {}
    for match in _ENTRY.finditer(raw):
        key = match.group(1).decode("ascii")
        if key in spans:
            continue
        spans[key] = (match.start(2), match.end(2) - match.start(2)) if match.group(2) is not None else (0, 0)
        for inserted in dict.fromkeys(_INSERTED.findall(match.group(2) or b"")):
            named.setdefault(inserted.decode("ascii"), []).append(key)
    if not spans:
        raise CTexts2205Error("the file holds no text entries")
    return spans, {key: tuple(found) for key, found in named.items()}


@dataclass
class CTextTable2205:
    """The texts of an install by language and id, read lazily (``m_file_reads`` and ``m_entries_read`` count what
    was read: whole files from the install, and single entries)."""

    m_ui: ui2205.CUiFiles
    m_cache: Path | None = None
    m_stamp: str = ""
    m_file_reads: int = 0
    m_entries_read: int = 0
    _m_languages: dict[str, _SLanguage] = field(default_factory=dict)
    _m_tags: texttags.STextTags | None = None
    _m_lock: threading.RLock = field(default_factory=threading.RLock)

    def languages(self) -> list[str]:
        """The languages the install has a text file for, English first."""
        return [name for name in LANGUAGES if self.m_ui.m_files.exists(TEXTS.format(language=name))]

    def _kept(self, language: str) -> _SLanguage | None:
        if self.m_cache is None:
            return None
        copy = self.m_cache / f"texts_{language}.xml"
        match = {"format": FORMAT, "stamp": self.m_stamp}
        data = buildcache.read_kept(self.m_cache / f"texts_{language}.index.json", match)
        if data is None or not copy.is_file():
            return None
        spans, named = data.get("spans"), data.get("named")
        if not isinstance(spans, dict) or not isinstance(named, dict):
            return None
        if copy.stat().st_size != data.get("size_bytes"):
            return None  # a copy cut short: read the game's file again
        try:
            return _SLanguage(
                {key: (int(span[0]), int(span[1])) for key, span in spans.items()},
                {key: tuple(str(one) for one in found) for key, found in named.items()},
                copy=copy,
            )
        except (TypeError, ValueError, IndexError):
            return None

    def _read(self, language: str) -> _SLanguage:
        path = TEXTS.format(language=language)
        raw = self.m_ui.read(path)
        if raw is None:
            raise CTexts2205Error(f"the install has no text file for {language} ({path})")
        self.m_file_reads += 1
        try:
            spans, named = index_of(raw)
        except CTexts2205Error as error:
            raise CTexts2205Error(f"{path}: {error}") from error
        if self.m_cache is None:
            return _SLanguage(spans, named, raw=raw)
        copy = self.m_cache / f"texts_{language}.xml"
        buildcache.write_atomic(copy, raw, is_synchronous=False)
        buildcache.write_kept(
            self.m_cache / f"texts_{language}.index.json",
            {"format": FORMAT, "stamp": self.m_stamp, "size_bytes": len(raw), "spans": spans, "named": named},
        )
        return _SLanguage(spans, named, copy=copy)

    def _language(self, language: str) -> _SLanguage:
        with self._m_lock:
            if language not in self._m_languages:
                self._m_languages[language] = self._kept(language) or self._read(language)
            return self._m_languages[language]

    def texts(self, language: str, ids) -> dict[str, str]:
        """The texts of ``ids`` in ``language``; an id the file has no entry for is left out. Only those entries are
        read. ``CTexts2205Error`` where the language's file is missing, holds no entries or cannot be read."""
        try:
            loaded = self._language(language)
            wanted = [key for key in dict.fromkeys(str(one) for one in ids) if key in loaded.spans]
            pieces: dict[str, bytes] = {}
            if loaded.raw is not None:
                pieces = {key: loaded.raw[slice(loaded.spans[key][0], sum(loaded.spans[key]))] for key in wanted}
            elif loaded.copy is not None:
                with loaded.copy.open("rb") as file:
                    for key in wanted:
                        offset, length = loaded.spans[key]
                        file.seek(offset)
                        pieces[key] = file.read(length)
        except OSError as error:
            raise CTexts2205Error(f"the texts of {language} cannot be read: {error}") from error
        self.m_entries_read += len(pieces)
        return {key: decode_entry(data) for key, data in pieces.items()}

    def named_by(self, language: str, key: str) -> tuple[str, ...]:
        """The ids of the entries of ``language`` that insert the text ``key`` with ``[GUIDNAME <key>]``."""
        return self._language(language).named.get(str(key), ())

    def tags(self) -> texttags.STextTags:
        """The game's text tags and colour names (``gamedata.texttags``); empty where the install lacks the file."""
        with self._m_lock:
            if self._m_tags is None:
                try:
                    self._m_tags = texttags.read(self.m_ui.read(DATASETS) or b"")
                except OSError:
                    self._m_tags = texttags.STextTags()
            return self._m_tags
