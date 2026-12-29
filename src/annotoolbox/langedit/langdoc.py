"""The open set of language files: every string id with its text in each language, the edits, the filters, and the save.

``LangDoc.open(...)`` reads the files; ``set_text`` edits; ``ids(...)`` filters; ``save`` writes (a checkout: back into
``infra/lang`` through ``i18n.dump_file``; an installed program: the changed entries into the override folder);
``export_json`` is what can be sent in; ``add_language`` begins a language. No Qt.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..infra import buildcache, i18n, langrenames
from ..infra.i18n import Entry, tr, trn
from . import langcheck

CHECKOUT, INSTALLED = "checkout", "installed"
ALL, MISSING, UNUSED, CHANGED, PROBLEMS = "", "missing", "unused", "changed", "problems"
SAME, TOO_LONG = "same", "long"  # a cell equal to its source; a cell much longer than its source
FILTERS = (ALL, MISSING, SAME, TOO_LONG, CHANGED, PROBLEMS, UNUSED)
CELL_STATES = ("problem", "missing", "same", "long", "changed")  # a cell's states, the most important first
NEWLINE = " ↵ "  # a text's line break in one table line
REPO_KINDS = {"place", "format", "shape"}  # what check_i18n fails on
CODE = re.compile(r"[a-z]{2,3}(-[a-z0-9]{2,8})?")  # what ``i18n.use`` takes: lower case


def mode_of(lang_dir: Path = i18n.LANG_DIR) -> str:
    """``CHECKOUT`` when the shipped files are a source checkout's (a project file two folders above the package, and
    writable), else ``INSTALLED``: the shipped files stay as they are and the changes go to the override folder."""
    root = lang_dir.parents[3] if len(lang_dir.parents) > 3 else lang_dir
    return CHECKOUT if (root / "pyproject.toml").is_file() and os.access(lang_dir, os.W_OK) else INSTALLED


@dataclass
class Applied:
    applied: int = 0
    unchanged: int = 0
    unknown: int = 0
    empty: int = 0


@dataclass(frozen=True)
class SSaved:
    """What a save did: whether it did, the line to show, and the files written."""

    is_saved: bool
    message: str
    written: list[Path]


def undo_label(can: bool, what: str, plain_key: str, named_key: str) -> str:
    """The text of Undo or Redo: it says what it undoes when there is something (``named_key`` takes ``what``),
    else the plain word."""
    return tr(named_key, what=what) if can and what else tr(plain_key)


class LangDoc:
    def __init__(
        self,
        lang_dir: Path,
        override: Path | None,
        mode: str,
        sites: Mapping[str, list[str]] | None = None,
    ) -> None:
        self.lang_dir, self.override_dir, self.mode = lang_dir, override, mode
        self.sites = sites  # id -> places of use ('module:line'); None where the sources are not there
        self.sections: dict[str, dict[str, dict]] = {}  # the shipped files' sections (the layout to write back)
        self.names: dict[str, str] = {}
        self.shipped: dict[str, dict[str, Entry]] = {}
        self.saved: dict[str, dict[str, Entry]] = {}  # what is on disk (shipped, an override on top when installed)
        self.work: dict[str, dict[str, Entry]] = {}  # what the window holds
        self.new_languages: set[str] = set()
        self._load()

    @classmethod
    def open(cls, sites: Mapping[str, list[str]] | None = None) -> LangDoc:
        return cls(i18n.LANG_DIR, i18n.override_dir(), mode_of(), sites)

    # reading
    def _read(self, folder: Path | None, code: str) -> dict[str, dict]:
        try:
            sections = i18n.read_path(folder / f"{code}.json") if folder is not None else {}
        except (ValueError, OSError):
            return {}
        return (
            {name: section for name, section in sections.items() if isinstance(section, dict)}
            if isinstance(sections, dict)
            else {}
        )

    def _load(self) -> None:
        codes = {path.stem for path in self.lang_dir.glob("*.json")}
        if self.mode == INSTALLED and self.override_dir is not None and self.override_dir.is_dir():
            codes |= {path.stem for path in self.override_dir.glob("*.json")}
        codes |= {i18n.DEFAULT}
        for code in codes:
            shipped = self._read(self.lang_dir, code)
            over = langrenames.carried(self._read(self.override_dir, code)) if self.mode == INSTALLED else {}
            self.sections[code] = shipped
            self.names[code] = over.get(i18n.META, {}).get("name") or shipped.get(i18n.META, {}).get("name") or code
            self.shipped[code] = i18n.flatten(shipped)
            self.saved[code] = {**self.shipped[code], **i18n.flatten(over)}
            self.work[code] = dict(self.saved[code])

    def codes(self) -> list[str]:
        """The languages: English first, the rest by code."""
        return [i18n.DEFAULT, *sorted(code for code in self.work if code != i18n.DEFAULT)]

    def title(self, code: str) -> str:
        return f"{self.names.get(code, code)} ({code})"

    # the strings
    def all_ids(self) -> list[str]:
        """Every id of English and of any language, sorted."""
        found: set[str] = set()
        for entries in self.work.values():
            found |= set(entries)
        return sorted(found)

    def english_ids(self) -> list[str]:
        return sorted(self.work[i18n.DEFAULT])

    def english(self, ident: str) -> Entry | None:
        return self.work[i18n.DEFAULT].get(ident)

    def text(self, code: str, ident: str) -> Entry | None:
        return self.work.get(code, {}).get(ident)

    def text_line(self, code: str, ident: str) -> str:
        """An entry as one line for a table cell (a count's forms joined by `` | ``)."""
        entry = self.text(code, ident)
        return "" if entry is None else " | ".join(langcheck.forms_of(entry)).replace("\n", NEWLINE)

    def entry_of_line(self, ident: str, line: str) -> i18n.Entry:
        """The entry a table line means (``text_line`` backwards): a count's two forms are split at `` | ``."""
        text = line.replace(NEWLINE, "\n")
        if isinstance(self.english(ident), list):
            first, _, second = text.partition(" | ")
            return [first, second]
        return text

    @staticmethod
    def section(ident: str) -> str:
        return i18n.section_of(ident)

    def sections_used(self) -> list[str]:
        return sorted({self.section(ident) for ident in self.all_ids()})

    # state of an id
    def is_missing(self, code: str, ident: str) -> bool:
        return ident in self.work[i18n.DEFAULT] and self.work[code].get(ident) is None

    def is_unused(self, ident: str) -> bool:
        """No ``tr`` / ``trn`` / ``N_`` names it (the scan's answer; False where there is no scan)."""
        return self.sites is not None and ident not in self.sites

    def is_changed(self, code: str, ident: str) -> bool:
        return self.work[code].get(ident) != self.saved[code].get(ident)

    def problems(self, code: str, ident: str) -> list[langcheck.SProblem]:
        english = self.english(ident)
        if code == i18n.DEFAULT or english is None:
            return []
        return langcheck.check(english, self.text(code, ident))

    def has_errors(self, code: str, ident: str) -> bool:
        return any(problem.severity == langcheck.ERROR for problem in self.problems(code, ident))

    def save_problems(self) -> list[tuple[str, str]]:
        """The (language, id) of every changed text whose places or shape differ from English's: what a save should not
        write without asking (the program shows English for such a text)."""
        return [
            (code, ident)
            for code in self.dirty()
            for ident in sorted(self.work[code])
            if self.is_changed(code, ident)
            and any(
                problem.kind in REPO_KINDS and problem.severity == langcheck.ERROR
                for problem in self.problems(code, ident)
            )
        ]

    def used_at(self, ident: str) -> list[str]:
        return list(self.sites.get(ident, ())) if self.sites is not None else []

    def counts_line(self, code: str, shown: int) -> str:
        """The status line of the table: the rows shown, and the missing, unused, changed and wrong ones of ``code``."""
        counts = self.counts(code)
        return tr(
            "translate.counts", shown=shown, missing=counts[MISSING], unused=counts[UNUSED],
            changed=counts[CHANGED], problems=counts[PROBLEMS],
        )  # fmt: skip

    def id_labels(self, source: str, ids: list[str]) -> list[tuple[str, str]]:
        """``(label, id)`` per id: the id and the start of its text in ``source``, what a Go to list searches."""
        return [(f"{ident}  {self.text_line(source, ident)[:80]}", ident) for ident in ids]

    def places_prompt(self, wrong: list[tuple[str, str]]) -> str:
        """The question before a save that would write texts whose places or shape differ from English's."""
        return trn("translate.save_bad_places", len(wrong), ids=", ".join(ident for _c, ident in wrong[:6]))

    def save_all(self) -> SSaved:
        """Write every language with edits and reload the program's own texts; an ``OSError`` is the message of a
        save that did not happen (the edits stay)."""
        try:
            written = self.save()
        except OSError as error:
            return SSaved(False, tr("translate.save_failed", error=error), [])
        i18n.reload()
        return SSaved(True, tr("translate.saved", files=", ".join(path.name for path in written) or "-"), written)

    def counts(self, code: str) -> dict[str, int]:
        ids = self.all_ids()
        return {
            MISSING: sum(self.is_missing(code, ident) for ident in ids),
            UNUSED: sum(self.is_unused(ident) for ident in ids),
            CHANGED: sum(self.is_changed(code, ident) for ident in ids),
            PROBLEMS: sum(self.has_errors(code, ident) for ident in ids),
        }

    def is_same(self, code: str, ident: str, source: str = i18n.DEFAULT) -> bool:
        """The text equals the source's (an untranslated copy, or a word that is the same in both)."""
        mine = self.work[code].get(ident)
        return code != source and mine is not None and mine == self.work.get(source, {}).get(ident)

    def is_long(self, code: str, ident: str, source: str = i18n.DEFAULT) -> bool:
        """The text is much longer than the source's (it may not fit)."""
        original = self.work.get(source, {}).get(ident)
        return code != source and original is not None and langcheck.is_too_long(original, self.work[code].get(ident))

    def cell_states(self, code: str, ident: str, source: str = i18n.DEFAULT) -> list[str]:
        """The states of one cell (``CELL_STATES``, the most important first); none for the source language."""
        if code == source:
            return []
        tests = (
            ("problem", self.has_errors),
            ("missing", self.is_missing),
            ("same", lambda c, i: self.is_same(c, i, source)),
            ("long", lambda c, i: self.is_long(c, i, source)),
            ("changed", self.is_changed),
        )
        return [state for state, test in tests if test(code, ident)]

    def _hit(self, flag: str, code: str, ident: str, source: str) -> bool:
        if flag == MISSING:
            return self.is_missing(code, ident)
        if flag == SAME:
            return self.is_same(code, ident, source)
        if flag == TOO_LONG:
            return self.is_long(code, ident, source)
        if flag == CHANGED:
            return self.is_changed(code, ident)
        return self.has_errors(code, ident)  # PROBLEMS

    def rows(
        self, codes: list[str], source: str = i18n.DEFAULT, query: str = "", flag: str = ALL, section: str = ""
    ) -> list[str]:
        """The ids to show for the shown languages ``codes``: in ``section``, with ``flag`` true in a language other
        than ``source`` (UNUSED: of no language), whose id or shown text holds ``query``."""
        needle = query.strip().lower()
        targets = [code for code in codes if code != source] or list(codes)
        out = []
        for ident in self.all_ids():
            if section and self.section(ident) != section:
                continue
            if flag == UNUSED:
                if not self.is_unused(ident):
                    continue
            elif flag and not any(self._hit(flag, code, ident, source) for code in targets):
                continue
            if needle and needle not in ident and not any(needle in self.text_line(c, ident).lower() for c in codes):
                continue
            out.append(ident)
        return out

    def next_cell(self, ids: list[str], codes: list[str], source: str, state: str, start: tuple[int, int]):
        """The next cell (row, column) after ``start`` in reading order whose language is not ``source`` and that
        has ``state``, wrapping round once; None when there is none. Columns count ``codes``."""
        cells = [(row, col) for row in range(len(ids)) for col in range(len(codes)) if codes[col] != source]
        after = [cell for cell in cells if cell > start] + [cell for cell in cells if cell <= start]
        return next((cell for cell in after if state in self.cell_states(codes[cell[1]], ids[cell[0]], source)), None)

    # editing
    def set_text(self, code: str, ident: str, entry: Entry | None) -> None:
        """Set an id's entry in a language; an empty text (or an empty pair) takes it back out (it is missing)."""
        forms = langcheck.forms_of(entry) if entry is not None else []
        if not any(form.strip() for form in forms):
            self.work[code].pop(ident, None)
        else:
            self.work[code][ident] = entry

    def revert(self, code: str, ident: str) -> None:
        if (old := self.saved[code].get(ident)) is None:
            self.work[code].pop(ident, None)
        else:
            self.work[code][ident] = old

    def dirty(self) -> list[str]:
        """The languages with an edit not saved yet (a new language counts)."""
        return [code for code in self.codes() if code in self.new_languages or self.work[code] != self.saved[code]]

    def add_language(self, code: str, name: str) -> str:
        """Begin a language, with no entries (so every id shows as missing); returns "" or why not."""
        code = code.strip().lower()
        if not CODE.fullmatch(code):
            return "code"
        if code in self.work:
            return "exists"
        if not name.strip():
            return "name"
        self.names[code], self.work[code], self.saved[code] = name.strip(), {}, {}
        self.shipped[code], self.sections[code] = {}, {}
        self.new_languages.add(code)
        return ""

    def apply_rows(self, code: str, rows: list[tuple[str, str]]) -> Applied:
        """Rows of (id, text) from an import as edits: an unknown id or an empty text is skipped; a count's two forms
        arrive as one text joined by `` | ``."""
        result = Applied()
        for ident, text in rows:
            english = self.english(ident)
            if english is None:
                result.unknown += 1
            elif not text.strip():
                result.empty += 1
            else:
                entry: Entry = [form.strip() for form in text.split(" | ", 1)] if isinstance(english, list) else text
                if entry == self.text(code, ident):
                    result.unchanged += 1
                else:
                    self.set_text(code, ident, entry)
                    result.applied += 1
        return result

    # writing
    def _sections_of(self, code: str, entries: dict[str, Entry]) -> dict[str, dict]:
        meta = {"name": self.names.get(code, code)}
        out: dict[str, dict] = {i18n.META: meta}
        for ident, entry in entries.items():
            out.setdefault(self.section(ident), {})[ident] = entry
        return out

    def delta(self, code: str) -> dict[str, Entry]:
        """The entries that differ from the shipped file's."""
        return {ident: entry for ident, entry in self.work[code].items() if self.shipped[code].get(ident) != entry}

    def file_text(self, code: str) -> str:
        """What the language's file holds after a save: a checkout's whole file, an installed program's changes."""
        entries = self.work[code] if self.mode == CHECKOUT else self.delta(code)
        return i18n.dump_file(self._sections_of(code, entries))

    def export_json(self, code: str) -> str:
        """The file to send in: the changed entries (a checkout, whose files are the project's: the whole file)."""
        return self.file_text(code)

    def repo_file(self, code: str) -> tuple[str, list[str], list[str]]:
        """The whole language file for the repository's ``infra/lang/<code>.json``: the shipped entries merged with the
        edited and override ones, English's ids only, in the layout ``scripts/check_i18n.py`` wants (``i18n.dump_file``).
        Returns the file's text, the ids whose ``{places}`` or shape differ from English's, and the ids still missing."""
        english = self.work[i18n.DEFAULT]
        entries = {ident: entry for ident, entry in self.work[code].items() if ident in english}
        wrong = [
            ident
            for ident in entries
            if any(
                problem.kind in REPO_KINDS and problem.severity == langcheck.ERROR
                for problem in self.problems(code, ident)
            )
        ]
        missing = sorted(set(english) - set(entries))
        return i18n.dump_file(self._sections_of(code, entries)), sorted(wrong), missing

    def target_path(self, code: str) -> Path:
        folder = self.lang_dir if self.mode == CHECKOUT else self.override_dir
        if folder is None:
            raise OSError("no folder to save into")
        return folder / f"{code}.json"

    def save(self) -> list[Path]:
        """Write every language with edits; an installed program's file with nothing changed is removed. Returns the
        files written."""
        written = []
        for code in self.dirty():
            path = self.target_path(code)
            if self.mode == INSTALLED and not self.delta(code) and code not in self.new_languages:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                buildcache.write_atomic(path, self.file_text(code).encode("utf-8"))
                written.append(path)
            self.saved[code] = dict(self.work[code])
            if self.mode == CHECKOUT:
                self.shipped[code] = dict(self.work[code])
            self.new_languages.discard(code)
        return written
