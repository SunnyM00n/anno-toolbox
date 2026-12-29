"""One variant per thing (docs/build-cache.md): a write that names its identity replaces the older entries of it, and
the end of a run removes the blobs no entry names any more.

``buildcache.put`` calls ``retire_others``; ``finish_run`` runs once at the end of a build (the command line calls it);
``rebuild_index`` is the repair for a cache filled before the blob index.
"""

from __future__ import annotations

import os
import threading
import time
from collections import Counter
from pathlib import Path

from . import buildcache
from .buildcache import (
    _SHA,
    IDENTITY_DIR,
    IDENTITY_STATS,
    _blob,
    _entry,
    _index,
    _manifest_shas,
    add_pending,
    cache_base,
    claim,
    count,
    enabled,
    keeps_old,
    release,
    root,
    write_atomic,
)

ENTRY_GRACE_S = (
    600.0  # [I] a variant written this recently may be in a parallel build's hands: removed by a later write
)
BLOB_GRACE_S = 6 * 3600.0  # [I] a blob stays this long after its entry went (files are moved into a mod meanwhile)
UNNAMED_CLAIM = "unnamed-blobs"  # the claim of the one process that removes them
UNNAMED_STALE_S = 900.0  # a removal of unnamed blobs older than this belonged to a process that died
_lock = threading.Lock()  # appends to the candidate file of this process


_lock = threading.Lock()  # appends to this process's candidate file


def _add_stat(what: str, amount: int) -> None:
    count(IDENTITY_STATS, what, amount)


def _variants_of(namespace: str, identity: str) -> Path:
    name = buildcache.digest(namespace, identity)
    return cache_base() / IDENTITY_DIR / namespace / name[:2] / name


def _marks(folder: Path) -> list[tuple[float, str]]:
    """(time, key) of the variants a thing has, newest first."""
    try:
        names = list(folder.iterdir())
    except OSError:
        return []
    found = []
    for path in names:
        try:
            found.append((path.stat().st_mtime, path.name))
        except OSError:  # removed while we looked
            continue
    return sorted(found, reverse=True)


def retire_others(namespace: str, key: str, identity: str | None, keep: int = 1) -> None:
    """Record that ``key`` is a variant of ``identity`` (the newest), and remove the variants beyond the newest
    ``keep`` that are older than ``ENTRY_GRACE_S``. Nothing for no identity, or with ``ENV_KEEP_OLD``."""
    if identity is None or keeps_old() or keep < 1:
        return
    folder = _variants_of(namespace, identity)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / key).touch()
    except OSError:
        return
    now = time.time()
    others = [(written, name) for written, name in _marks(folder) if name != key]
    for written, name in others[keep - 1 :]:
        if now - written >= ENTRY_GRACE_S:
            _remove_variant(namespace, name, folder)


def _drop_mark(mark: Path) -> None:
    """Remove a variant's marker. Windows denies that while another worker has it open or is deleting it; the marker
    then stays, and the next retire finds its entry gone and removes it (``_remove_variant``): no build fails for it."""
    try:
        mark.unlink(missing_ok=True)
    except OSError:
        pass


def _remove_variant(namespace: str, key: str, folder: Path) -> None:
    """Delete one older entry and its marker, noting its blobs; a file in use goes to the pending list."""
    path, mark = _entry(namespace, key), folder / key
    try:
        size = path.stat().st_size
        shas = _manifest_shas(path) or []
        path.unlink()
    except FileNotFoundError:  # cleared, or another process removed it and counted it
        _drop_mark(mark)
        return
    except OSError:  # open in another process (Windows): later, by the next write of the thing or the next start
        add_pending([str(path)])
        return
    _drop_mark(mark)
    _index().change([], shas)
    _add_stat("entries", 1)
    _add_stat("bytes", size)
    _note_candidates(shas)


def _candidates_folder() -> Path:
    return cache_base() / IDENTITY_DIR / "_blobs"


def _note_candidates(shas: list[str]) -> None:
    if not shas:
        return
    text = "".join(f"{sha} {int(time.time())}\n" for sha in shas)
    try:
        _candidates_folder().mkdir(parents=True, exist_ok=True)
        with (
            _lock,
            open(_candidates_folder() / f"{os.getpid()}.txt", "a", encoding="utf-8", newline="\n") as file,
        ):
            file.write(text)
    except OSError:  # an orphan blob stays until the next full cleanup
        pass


def _blob_counts() -> tuple[Counter[str], int]:
    """How many tree entries of any step name each blob, and how many tree entries there are: reads every entry."""
    counts: Counter[str] = Counter()
    entries = 0
    for path in root().rglob("*"):
        if path.is_file() and path.suffix not in (".claim", ".part") and (shas := _manifest_shas(path)):
            counts.update(set(shas))
            entries += 1
    return counts, entries


def rebuild_index() -> int:
    """Read every entry of the cache once and make the blob index complete (the repair for a cache that was filled
    before the index, or an index that was lost); returns the number of tree entries read. Only this reads them all."""
    index = _index()
    if not index.exists():
        index.create(is_complete=False)
    before = index.snapshot()
    counts, entries = _blob_counts()
    index.rebuild(counts, before)
    return entries


def _read_candidates(files: list[Path]) -> tuple[dict[str, float], dict[Path, int]]:
    """sha -> time its entry went (the newest), and the size of each file when it was read."""
    removed: dict[str, float] = {}
    sizes: dict[Path, int] = {}
    for path in files:
        try:
            raw = path.read_text(encoding="utf-8")
            sizes[path] = path.stat().st_size
        except OSError:
            continue
        for line in raw.splitlines():
            sha, _, when = line.partition(" ")
            if _SHA.fullmatch(sha) and when.isdigit():
                removed[sha] = max(removed.get(sha, 0.0), float(when))
    return removed, sizes


def _remove_unnamed(files: list[Path]) -> None:
    """Remove the candidates of ``files`` that no entry names and whose grace is over; keep the young ones listed."""
    index = _index()
    if not index.is_complete():  # entries it does not know may name the candidates: they wait for ``rebuild_index``
        _add_stat("sweep_waits", 1)
        return
    removed, sizes = _read_candidates(files)
    named = index.named(list(removed))
    now, kept = time.time(), []
    for sha, when in removed.items():
        blob = _blob(sha)
        if sha in named:
            continue
        try:
            young = now - max(when, blob.stat().st_mtime) < BLOB_GRACE_S
            size = blob.stat().st_size
            if not young:
                blob.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            add_pending([str(blob)])
            continue
        if young:
            kept.append(f"{sha} {int(when)}\n")
        else:
            _add_stat("blobs", 1)
            _add_stat("blob_bytes", size)
    for path, size_bytes in sizes.items():
        try:
            if path.stat().st_size == size_bytes:  # a process appended meanwhile: the file is read again next time
                path.unlink()
        except OSError:
            pass
    if kept:
        write_atomic(_candidates_folder() / f"kept-{os.getpid()}.txt", "".join(kept).encode("utf-8"), False)


def finish_run() -> None:
    """Remove the blobs no entry names any more: call once at the end of a build, before ``summary``. One process
    does it at a time; the others go on. Nothing with the cache off, or with ``ENV_KEEP_OLD``."""
    if not enabled() or keeps_old():
        return
    files = sorted(_candidates_folder().glob("*.txt")) if _candidates_folder().is_dir() else []
    if not files or not claim(IDENTITY_DIR, UNNAMED_CLAIM, UNNAMED_STALE_S):
        return
    try:
        _remove_unnamed(files)
    except OSError:  # a folder that cannot be read: the candidates stay for the next build
        pass
    finally:
        release(IDENTITY_DIR, UNNAMED_CLAIM)
