"""A GUID range a mod owns, handed out key by key and kept stable in a file (docs/tool-suite.md, "GUID ranges").

``CRangeAllocator(start, end, registry, mode)``: ``get(key)`` gives a key's GUID (a new key the next free number,
nothing is reused), ``save`` writes the file; runs that overlap on one file are serialised and merged. Modes: ``ASSIGN``
numbers at once, ``RECORD`` numbers in key order on ``save``, ``LOOKUP`` refuses a key the file lacks
(``CMissingKey``). ``SBandTable`` and ``split_bands`` cut a range into named bands, and ``get(key, band=name)``
numbers a new key inside one; the bands are derived by the caller (``mod/guidbands``), never written. Stdlib only.
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from ..suite import carry

LOCK_WAIT = 30.0  # seconds to wait for another run's save before giving up
LOCK_STALE = 120.0  # a lock file older than this belongs to a run that died
ASSIGN, RECORD, LOOKUP = "assign", "record", "lookup"


class SBand(NamedTuple):
    """One named stretch of a GUID range."""

    name: str
    first: int
    last: int

    def __contains__(self, guid: object) -> bool:
        return isinstance(guid, int) and self.first <= guid <= self.last


@dataclass(frozen=True)
class SBandTable:
    """A GUID range ``first``-``last`` and the named bands inside it, which may nest.

    ``is_enforced`` says whether a GUID of the range outside every band is an error of its owner's own mod (a table a
    program registers for its own mod) or only advice (a user's project: ``mod lint``'s G10).
    """

    first: int
    last: int
    bands: tuple[SBand, ...]
    is_enforced: bool = False

    def holds(self, guid: int) -> bool:
        """Whether ``guid`` lies in the table's range at all."""
        return self.first <= guid <= self.last

    def band(self, name: str) -> SBand:
        found = next((band for band in self.bands if band.name == name), None)
        if found is None:
            raise ValueError(f"no band {name!r} in the table (it has {[band.name for band in self.bands]})")
        return found

    def band_of(self, guid: int) -> SBand | None:
        """The first band that holds ``guid`` (None: it lies in none, or outside the range)."""
        return next((band for band in self.bands if guid in band), None)


def split_bands(
    first: int, last: int, names: Sequence[str], slots: int | None = None, rest: str | None = None
) -> tuple[SBand, ...]:
    """``first``-``last`` cut into one band per name, in the order given, each ``size // slots`` GUIDs wide (``slots``
    defaults to the number of names, and the last band then takes the remainder). With ``rest`` the band of that name
    takes everything after the named ones, so a table may grow by appending names while ``slots`` stays: the bands
    already there keep their place. ValueError for no names, a repeated name, more names than slots or a range that
    gives a band under one GUID."""
    every = [*names, *([rest] if rest else [])]
    if not names or len(set(every)) != len(every) or len(names) > (slots or len(names)):
        raise ValueError("a band table needs at least one name, each once, and no more names than slots")
    width = (last - first + 1) // (slots or len(names))
    if width < 1:
        raise ValueError(f"the GUID range {first}-{last} is too small for {slots or len(names)} bands")
    edges = [first + index * width for index in range(len(names))]
    bands = [SBand(name, edge, edge + width - 1) for name, edge in zip(names, edges, strict=True)]
    if rest:
        bands.append(SBand(rest, edges[-1] + width, last))
    elif slots is None:
        bands[-1] = bands[-1]._replace(last=last)
    return tuple(bands)


def span_of(registered: object) -> tuple[int, int]:
    """The ``(first, last)`` of a range registered at ``features.GUID_RANGES``: a pair or a band table."""
    if isinstance(registered, SBandTable):
        return registered.first, registered.last
    first, last = registered  # type: ignore[misc]
    return first, last


class CMissingKey(KeyError):
    """A lookup-only allocator was asked for a key its file does not hold."""

    def __init__(self, key, registry: Path | None):
        super().__init__(key)
        self.key, self.registry = key, registry

    def __reduce__(self):
        return type(self), (self.key, self.registry)

    def __str__(self) -> str:
        return f"key {self.key} has no GUID in {self.registry or 'the allocator'}"


class CRangeAllocator:
    """Key -> GUID inside ``start``-``end``, kept stable by an optional registry file.

    Keys the file knows keep their GUID, new keys get the next number above everything ever handed out. ``mapping``
    holds the keys asked for in this run, ``names`` an optional text per key that the file carries for its readers.
    A subclass changes the key type (``key_of``: how a key reads back from the file) and adds to what is noted
    (``noted``) and saved (``saved_names``, ``extra``).
    """

    key_of = staticmethod(str)

    def __init__(
        self,
        start: int,
        end: int,
        existing: dict | None = None,
        registry: Path | None = None,
        mode: str = ASSIGN,
        bands: SBandTable | None = None,
    ):
        if mode not in (ASSIGN, RECORD, LOOKUP):
            raise ValueError(f"unknown allocator mode {mode!r}")
        if start > end:
            raise ValueError(f"the GUID range {start}-{end} is empty")
        if bands is not None and not (start <= bands.first and bands.last <= end):
            raise ValueError(f"the bands {bands.first}-{bands.last} lie outside the GUID range {start}-{end}")
        self.m_bands = bands
        self._m_band_next: dict[str, int] = {}  # band name -> where its search for a free number goes on
        self._m_band_of: dict = {}  # RECORD: new key -> the band it asked for
        self._m_taken: set[int] = set()  # the numbers of ``known``, rebuilt when ``known`` has grown
        self.start, self.end = start, end
        self.registry = registry
        self.mode = mode
        self.recorded: dict = {}  # RECORD: new key -> its provisional GUID, replaced by ``save``
        self.planned: dict = {}  # the keys ``commit_plan`` numbered: key -> GUID
        self.known: dict = dict(existing or {})
        self.names: dict = {}
        self._stamp: tuple[int, int] | None = None  # (mtime_ns, size) of the registry file as last read or written
        if registry is not None and registry.is_file():
            self._load(registry)
        self.mapping: dict = {}
        self._next = max(self.known.values(), default=start - 1) + 1

    # what a subclass adds
    def noted(self, guid: int, key, source=None) -> None:
        """Called for every key the allocator learns or hands out (``source``: what the caller said it stands for)."""

    def read_extra(self, data: dict) -> None:
        """The subclass's own keys of a registry file just read."""

    def saved_names(self) -> dict:
        return dict(self.names)

    def extra(self) -> dict:
        """The subclass's own keys of the registry file."""
        return {}

    def about(self) -> str:
        """The file's ``about`` line, which says who writes it and that nobody edits a number ("" leaves it out)."""
        return ""

    def missing(self, key) -> KeyError:
        return CMissingKey(key, self.registry)

    # the file
    def _read(self, path: Path) -> tuple[dict, dict]:
        try:
            stat_result = path.stat()
            doc = carry.open("converterguids", path)
            if doc.state in (carry.DAMAGED, carry.NEWER):  # never read as empty, never replaced
                raise ValueError(doc.reason)
            data = doc.data
            known = {self.key_of(k): int(guid) for k, guid in data["guids"].items()}
            names = {self.key_of(k): str(guid) for k, guid in data.get("names", {}).items()}
        except (OSError, ValueError, KeyError, AttributeError) as exc:
            raise ValueError(f"GUID registry {path} is unreadable: {exc}") from exc
        if len(set(known.values())) != len(known):
            raise ValueError(f"GUID registry {path} gives one GUID to two keys")
        stray = [guid for guid in known.values() if not self.start <= guid <= self.end]
        if stray:
            raise ValueError(f"GUID registry {path} holds GUIDs outside {self.start}-{self.end}, e.g. {stray[0]}")
        self._stamp = (stat_result.st_mtime_ns, stat_result.st_size)
        self.read_extra(data)
        return known, names

    def _load(self, path: Path) -> None:
        known, self.names = self._read(path)
        self.known.update(known)
        for key, guid in known.items():
            self.noted(guid, key)

    def _merge_disk(self) -> None:
        """Take over what another run wrote to the registry since we read it; a clash is an error, never a guess."""
        if self.registry is None or not self.registry.is_file():
            return
        known, names = self._read(self.registry)
        taken = {value: k for k, value in self.known.items()}
        for key, guid in known.items():
            if key in self.known:
                if self.known[key] != guid:
                    raise ValueError(
                        f"GUID registry {self.registry}: key {key} is {guid} on disk but {self.known[key]} here"
                    )
            elif guid in taken:
                raise ValueError(
                    f"GUID registry {self.registry}: another run gave {guid} to key {key}, this run gave it to {taken[guid]}"
                )
            else:
                self.known[key] = guid
                taken[guid] = key
                self.noted(guid, key)
        for key, text in names.items():
            self.names.setdefault(key, text)
        self._next = max(self._next, max(self.known.values(), default=self.start - 1) + 1)

    def _registry_changed(self) -> bool:
        if self.registry is None or self._stamp is None:
            return False
        try:
            stat_result = self.registry.stat()
        except OSError:
            return False
        return (stat_result.st_mtime_ns, stat_result.st_size) != self._stamp

    # handing out
    def get(self, key, is_listed: bool = True, source=None, band: str | None = None) -> int:
        """The GUID of a key. ``is_listed`` False keeps it out of ``mapping`` but in the registry; ``source`` is passed
        to ``noted``. ``band``: the band of the allocator's table a new key is numbered in (a known key keeps its
        number wherever it lies)."""
        if band is not None:
            if self.m_bands is None:
                raise ValueError(f"band {band!r} asked of an allocator without bands")
            self.m_bands.band(band)  # an unknown name fails here, before anything is numbered
        if key not in self.known:
            if self._registry_changed():
                self._merge_disk()  # another run may have taken the next number
            if key not in self.known:
                provisional = self._unknown(key, is_listed, band)
                if provisional is not None:  # a recording pass: the number only keeps it going
                    return provisional
        self.noted(self.known[key], key, source)
        if is_listed:
            self.mapping[key] = self.known[key]
        return self.known[key]

    def _unknown(self, key, is_listed: bool, band: str | None = None) -> int | None:
        """What a key the registry lacks gets: the next number, which it now knows (``ASSIGN``; returns None), a
        provisional one (``RECORD``), or an error (``LOOKUP``)."""
        if self.mode == LOOKUP:
            raise self.missing(key)
        if self._next > self.end and (band is None or self.mode == RECORD):
            raise RuntimeError(f"GUID range {self.start}-{self.end} exhausted")
        if self.mode == RECORD:
            if key not in self.recorded:  # numbered after the known ones, only to keep the pass going
                self.recorded[key] = self._next + len(self.recorded)
                self._m_band_of[key] = band
            if is_listed:
                self.mapping[key] = self.recorded[key]
            return self.recorded[key]
        self.known[key] = self._take(band)
        return None

    def _take(self, band: str | None) -> int:
        """The next free number of ``band`` (the range's next one for no band, or when the band is full)."""
        if band is not None and self.m_bands is not None:
            found = self.m_bands.band(band)
            if len(self._m_taken) != len(self.known):
                self._m_taken = set(self.known.values())
            cursor = self._m_band_next.get(band, found.first)
            while cursor <= found.last and cursor in self._m_taken:
                cursor += 1
            if cursor <= found.last:
                self._m_band_next[band] = cursor + 1
                self._m_taken.add(cursor)
                self._next = max(self._next, cursor + 1)
                return cursor
            self._m_band_next[band] = cursor  # full: the key goes above everything handed out, outside its band
        if self._next > self.end:
            raise RuntimeError(f"GUID range {self.start}-{self.end} exhausted")
        guid = self._next
        self._next += 1
        self._m_taken.add(guid)
        return guid

    def commit_plan(self) -> dict:
        """Number the recorded keys in ascending key order after every GUID the registry knows (nothing known moves)
        and return them. Another run's numbers are merged in first, so a key it numbered meanwhile keeps its GUID."""
        if self.registry is not None and self.registry.is_file():
            self._merge_disk()
        fresh = sorted(k for k in self.recorded if k not in self.known)
        asked, self._m_band_of = self._m_band_of, {}
        self.recorded.clear()
        if self._next + len(fresh) - 1 > self.end:
            raise RuntimeError(f"GUID range {self.start}-{self.end} exhausted")
        for key in fresh:
            self.known[key] = self._take(asked.get(key))
        self.planned = {k: self.known[k] for k in fresh}
        return self.planned

    def plan(self, keys) -> dict:
        """Number the ``keys`` the registry lacks now, in ascending order (a caller that knows its keys beforehand,
        instead of the recording pass); returns the new ones. Known keys keep their GUID."""
        self.recorded.update({k: 0 for k in keys if k not in self.known})
        return self.commit_plan()

    def save(self) -> None:
        """Write the registry (all keys ever known, ordered by GUID); a file that would not change is left alone."""
        if self.registry is None:
            return
        self.registry.parent.mkdir(parents=True, exist_ok=True)
        with registry_lock(self.registry):
            self._merge_disk()
            if self.mode == RECORD:
                self.commit_plan()
            names = self.saved_names()
            sorted_known = sorted(self.known.items(), key=lambda kv: kv[1])
            doc = {
                "format": 1,
                **({"about": about} if (about := self.about()) else {}),
                "range": [self.start, self.end],
                "guids": {str(k): guid for k, guid in sorted_known},
                "names": {str(k): names[k] for k, _ in sorted_known if k in names},
                **self.extra(),
            }
            text = json.dumps(doc, indent=1) + "\n"
            if self.registry.is_file() and self.registry.read_text(encoding="utf-8") == text:
                return
            over = carry.open("converterguids", self.registry)  # just merged under the lock: the file as it is now
            if over.state in (carry.DAMAGED, carry.NEWER):
                raise ValueError(f"GUID registry {self.registry} is unreadable: {over.reason}")
            carry.save(self.registry, doc, over=over)
            stat_result = self.registry.stat()
            self._stamp = (stat_result.st_mtime_ns, stat_result.st_size)


@contextmanager
def registry_lock(registry: Path):
    """An exclusive lock file next to the registry (``O_EXCL`` works the same on every OS and filesystem we use)."""
    lock = registry.with_name(registry.name + ".lock")
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            lock_descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > LOCK_STALE:
                    lock.unlink(missing_ok=True)
                    continue
            except OSError:
                pass  # it went away between the two calls, or (Windows) a process holds it: the deadline decides
            if time.monotonic() > deadline:
                raise TimeoutError(f"GUID registry {registry} is locked by another run ({lock} exists)") from None
            time.sleep(0.05)
    os.close(lock_descriptor)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def open_for_rewrite(path: Path) -> carry.SDoc:
    """The registry at `path` through the migration flow, to rewrite it (`save_rewritten`): a newer or damaged
    file raises `ValueError` and is never replaced, an older one is carried over and backed up by the save. The caller
    holds the registry's lock."""
    over = carry.open("converterguids", path)
    if over.state in (carry.DAMAGED, carry.NEWER):
        raise ValueError(f"GUID registry {path} cannot be rewritten: {over.reason}")
    return over


def save_rewritten(path: Path, doc: dict, over: carry.SDoc) -> None:
    """`doc` as the registry at `path`, whole or not at all, through `carry.save` like the allocator's own write."""
    carry.save(path, doc, over=over)
