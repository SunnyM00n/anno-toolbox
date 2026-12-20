"""The files a mod carries that are no patches: each is new, or replaces the game's file of its path, or is that file.

``mod_files(base, mod, compare_bytes)`` lists a mod's, ``classify`` makes one record from any source (a mod's file, an
archive member, a loose file) and ``digest`` is how two copies are compared. ``docs/apps/mod-diff.md`` "What a change is".
"""

from __future__ import annotations

import hashlib
import zipfile
from collections.abc import Callable
from functools import partial
from pathlib import Path

from ..formats.packedmod import DESCRIPTOR, CPackedMod, CPackError, packed_folders
from ..formats.rda import CRdaArchive, CRdaError
from ..modloader.mods import MODINFO_NAMES, CMod, patch_target
from .base import CGameBase
from .model import NEW, REPLACED, SAME, SFileChange


def digest(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def classify(
    base: CGameBase,
    path: str,
    size_bytes: int,
    read: Callable[[], bytes],
    should_compare: bool,
    source: str | tuple[str, str] = "",
) -> SFileChange:
    """The record of one file. ``should_compare``: read it (for its digest, and to tell a file that is the game's own, ``SAME``)."""
    data = read() if should_compare else None
    sha = digest(data) if data is not None else ""
    if not base.exists(path):
        return SFileChange(path, NEW, size_bytes, digest=sha, source=source)
    if data is None:
        return SFileChange(path, REPLACED, size_bytes, source=source)
    theirs = base.read_base(path)
    return SFileChange(
        path, SAME if theirs is not None and theirs == data else REPLACED, size_bytes, digest=sha, source=source
    )


def read_source(source: str | tuple[str, str]) -> bytes:
    """The bytes of a ``SFileChange.source``: a file, or a member of a ``.zip`` or a packed mod's ``.rda``
    (``archive.zip|path inside``); a pair is
    the mod's ``source_root`` and the file's path in it."""
    archive, bar, member = (source if isinstance(source, str) else "".join(source)).partition("|")
    if bar and archive.lower().endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            return z.read(member)
    if bar and archive.lower().endswith(".rda"):
        packed = CRdaArchive(archive)
        return packed.read_entry(packed.entries[member])
    return Path(archive).read_bytes()


def is_content(rel: str) -> bool:
    """Whether a mod's file is carried whole: no patch, no include, not the ``modinfo``."""
    low = rel.lower()
    return patch_target(rel) is None and low not in MODINFO_NAMES and not low.endswith(".include.xml")


def mod_files(base: CGameBase, mod: CMod, compare_bytes: int) -> list[SFileChange]:
    """The files of ``mod`` that are carried whole, by path; at most ``compare_bytes`` of them are compared with the
    game's byte for byte (the sizes come from the folder listing, a mod may hold half a million files). A packed mod's
    archives and descriptors are no files of its own: its archived members are listed, each with its archive."""
    out, root = [], mod.source_root  # one root string for the mod: a mod may carry half a million files
    packed = _packed_files(mod)
    for rel in mod.files():
        if not is_content(rel) or rel.lower() in packed.hidden:
            continue
        low = rel.lower()
        path = rel if low == rel else low  # the mod's own string where it is lower case already
        compare = len(out) < compare_bytes
        read = partial(mod.read, rel) if compare else bytes
        out.append(classify(base, path, mod.size_of(rel), read, compare, (root, rel)))
    loose = {change.path for change in out}
    for key, (archive_path, size) in packed.members.items():
        if key not in loose and is_content(key):
            compare = len(out) < compare_bytes
            read = partial(_member, archive_path, key) if compare else bytes
            change = classify(base, key, size, read, compare, f"{archive_path}|{key}")
            change.archive = archive_path.name
            out.append(change)
    return out


class _SPacked:
    """What a packed mod's descriptors say: the paths that are no files of the mod, and the archived members."""

    def __init__(self) -> None:
        self.hidden: set[str] = set()
        self.members: dict[str, tuple[Path, int]] = {}


def _packed_files(mod: CMod) -> _SPacked:
    found = _SPacked()
    root = Path(mod.m_folder)
    for folder in packed_folders(root):
        try:
            view = CPackedMod(root, folder)
        except (CPackError, CRdaError, OSError):
            continue  # a damaged pack stays what it is: files
        found.hidden.add(f"{folder}/{DESCRIPTOR}".lower())
        for doc in view.archive_docs:
            found.hidden.add(str(doc.get("path", "")).lower())
        for key, archive, size in view.members():
            found.members.setdefault(key, (Path(archive.m_path), size))
    return found


def _member(archive_path: Path, key: str) -> bytes:
    return read_source(f"{archive_path}|{key}")
