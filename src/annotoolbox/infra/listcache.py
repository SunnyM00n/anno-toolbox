"""Lists kept between starts (docs/build-cache.md, "The list cache"): what an app fills from a game's files (the archive
index of an install) is stored and read back at once, and rebuilt only when its inputs or its format number change.
``cached(kind, scope, key, build)`` is the entry; ``files_signature`` and ``folder_signature`` make the key's
signature from names, sizes and times (no game file is read or hashed).

A stored list is one entry of the store (``keptstore``) in the place its key names (``keptplace``: game, install and
build); a key without them lies in ``<cache root>/lists/``. It is only ever a copy: deleting the folder is always safe
(``cache clear lists``).
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from pathlib import Path

from . import buildcache, keptplace, keptservice, keptstore

LISTS_DIR = "lists"


def folder() -> Path:
    return buildcache.cache_base() / LISTS_DIR


def files_signature(files: Iterable[Path | str], *extra: object) -> str:
    """What changes when any of ``files`` does or one is added or removed: each one's path, size and time, then
    ``extra`` (a setting, the language). A file that cannot be read counts as missing."""
    parts: list[object] = list(extra)
    for path_text in sorted(str(path) for path in files):
        try:
            st = os.stat(path_text)
            parts.append(f"{path_text}:{st.st_size}:{st.st_mtime_ns}")
        except OSError:
            parts.append(f"{path_text}:-")
    return buildcache.digest(*parts)


def folder_signature(root: Path | str, *extra: object, suffixes: tuple[str, ...] = ()) -> str:
    """The same for every file below ``root`` (a mod folder, an extracted archive): the listing is walked, the files
    are not opened. ``suffixes`` limits it to those endings."""
    parts: list[object] = list(extra)
    stack = [str(root)]
    found: list[str] = []
    while stack:
        here = stack.pop()
        try:
            with os.scandir(here) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
                    elif not suffixes or entry.name.lower().endswith(suffixes):
                        st = entry.stat()
                        found.append(f"{entry.path}:{st.st_size}:{st.st_mtime_ns}")
        except OSError:
            found.append(f"{here}:-")
    return buildcache.digest(*parts, *sorted(found))


def path_of(kind: keptstore.SKind, scope: str, key: keptstore.SKey | None = None) -> Path:
    """The file of ``kind``'s list for ``scope`` (what tells one list of a kind from another: the install). In the
    place the key names when it names a game, an install and a build, else in the folder of lists."""
    if key is not None and key.game and key.install and key.build:
        return keptplace.entry_of(kind, scope, key)
    return folder() / f"{kind.name}-{buildcache.digest(scope)[:16]}.pkl"


def load(kind: keptstore.SKind, scope: str, key: keptstore.SKey):
    """The stored list when it was made for ``key`` by this format of ``kind``, else None (also when it is damaged, or
    when caching is off)."""
    return keptstore.read(path_of(kind, scope, key), kind, key)


def store(kind: keptstore.SKind, scope: str, key: keptstore.SKey, payload: object) -> None:
    """Keep ``payload`` (plain data: dicts, lists, strings, numbers) for ``load``; a failure to write is no failure."""
    keptstore.write(path_of(kind, scope, key), kind, key, payload)


def cached[T](kind: keptstore.SKind, scope: str, key: keptstore.SKey, build: Callable[[], T]) -> T:
    """The stored list when it fits ``key``, else ``build()``, stored; one process builds it at a time."""
    return keptservice.fetch(path_of(kind, scope, key), kind, key, build)
