"""An RDA archive's parsed index kept between starts, in the build cache (on; ``ANNO_OPEN_RDA_INDEX=0`` turns it off).

The island editor opens about twenty of the game's archives at each open and parsed every index again (the JSON kept
by ``CRdaArchive(cache_dir=...)`` loads no faster than the parse). Here the index is a ``marshal`` of plain tuples:
``load(path)`` and ``save(path, rows, deleted)``, entered from ``rda.CRdaArchive.entries``. The key is the archive's size
and time, a hash of its first and last 64 KiB and the format numbers, so a game update makes a new entry.
"""

from __future__ import annotations

import marshal
import os
import sys
from pathlib import Path
from typing import cast

from ..infra import buildcache, piecejson

ENV = "ANNO_OPEN_RDA_INDEX"
NAMESPACE = "rda-index"
VERSION = 1  # bump when ``rda.SRdaEntry``'s fields or the parse change (with ``rda.INDEX_CACHE_VERSION``)
HASHED_BYTES = 64 * 1024


def is_on() -> bool:
    """Whether the index is kept: unless the switch is ``0``."""
    return os.environ.get(ENV, "") != "0"


def is_verifying() -> bool:
    """Whether ``ANNO_OPEN_VERIFY`` asks the kept index to be compared with a fresh parse."""
    return os.environ.get("ANNO_OPEN_VERIFY", "") == "1"


def key_of(path: Path, index_version: int) -> str | None:
    """The key of the archive at ``path`` (None when it cannot be read: nothing is kept for it)."""
    try:
        stat = path.stat()
        with path.open("rb") as file:
            head = file.read(HASHED_BYTES)
            file.seek(max(0, stat.st_size - HASHED_BYTES))
            tail = file.read(HASHED_BYTES)
    except OSError:
        return None
    version = f"{sys.version_info.major}.{sys.version_info.minor}"  # marshal's format follows the interpreter
    return buildcache.digest(VERSION, index_version, version, path.name, stat.st_size, stat.st_mtime_ns, head, tail)


def load(path: Path, index_version: int) -> tuple[list[tuple], list[str]] | None:
    """(the entries' rows, the deleted paths) kept for the archive, or None: not kept, or the entry is damaged."""
    key = key_of(path, index_version)
    try:
        blob = None if key is None else buildcache.get(NAMESPACE, key)
    except RuntimeError:  # no home folder to keep a cache in (pathlib): the index is parsed
        return None
    if blob is None:
        return None
    try:
        rows, deleted = marshal.loads(blob)
    except (ValueError, EOFError, TypeError):  # a damaged entry is a miss
        return None
    if not isinstance(rows, list) or not isinstance(deleted, list):
        return None
    return rows, deleted


def save(path: Path, index_version: int, rows: list[tuple], deleted: list[str]) -> None:
    """Keep the archive's index (nothing for an archive that cannot be read)."""
    key = key_of(path, index_version)
    if key is not None:
        try:
            buildcache.put(NAMESPACE, key, marshal.dumps((rows, deleted)))
        except RuntimeError:  # no home folder to keep a cache in: nothing is kept
            pass


def read(path: Path, index_version: int, make, is_file: bool, parse):
    """(entries, deleted) kept for an archive file, rebuilt with ``make`` (the entry class), or None. With the verify
    switch the kept index is compared with ``parse()``'s and a difference raises ``ValueError``."""
    if not is_file or not is_on():
        return None
    kept = load(path, index_version)
    if kept is None:
        return None
    try:
        made = {row[0]: make(*row) for row in kept[0]}, frozenset(kept[1])
    except (TypeError, IndexError):  # rows of another shape: parsed again
        return None
    if is_verifying() and parse() != made:
        raise ValueError(f"{path}: the kept index differs from the parsed one")
    return made


def write(path: Path, index_version: int, entries: dict, deleted, is_file: bool) -> None:
    """Keep the index of an archive file (the entries' fields in their slot order) when the switch is on."""
    if is_file and is_on():
        rows = [tuple(getattr(entry, name) for name in type(entry).__slots__) for entry in entries.values()]
        save(path, index_version, rows, sorted(deleted))


def _stamp(path: Path, index_version: int) -> dict:
    stat = path.stat()
    return {"version": index_version, "size": stat.st_size, "mtime_ns": stat.st_mtime_ns}


def read_json(path: Path, cache_dir: Path | None, index_version: int, make):
    """The index kept as JSON beside the other kept files of ``cache_dir`` (``CRdaArchive(cache_dir=...)``) rebuilt
    with ``make``, or None: no folder, no file, another archive state or a file that is not an index."""
    index_path = None if cache_dir is None else cache_dir / f"{path.name}.index.json"
    if index_path is None or not index_path.is_file():
        return None
    try:
        doc = cast(
            "dict", piecejson.loads(index_path.read_text(encoding="utf-8"))
        )  # often read off the window's thread
        if doc.get("stamp") != _stamp(path, index_version):
            return None
        return {row["path"]: make(**row) for row in doc["entries"]}, frozenset(doc["deleted"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):  # unreadable or foreign: parse again
        return None


def write_json(path: Path, cache_dir: Path | None, index_version: int, entries: dict, deleted) -> None:
    """Keep the index as JSON in ``cache_dir`` (nothing without one); a folder that cannot be written is no failure."""
    if cache_dir is None:
        return
    names = type(next(iter(entries.values()))).__slots__ if entries else ()  # read directly: ``asdict`` is slower
    rows = [{name: getattr(entry, name) for name in names} for entry in entries.values()]
    doc = {"stamp": _stamp(path, index_version), "entries": rows, "deleted": sorted(deleted)}
    try:
        (cache_dir / f"{path.name}.index.json").parent.mkdir(parents=True, exist_ok=True)
        buildcache.write_atomic(
            cache_dir / f"{path.name}.index.json", piecejson.dumps(doc).encode("utf-8"), is_synchronous=False
        )
    except OSError:
        pass  # the cache only saves time
