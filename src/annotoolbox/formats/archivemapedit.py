"""The archive map ``file_h.db`` of Anno 117 edited: archives added, their members mapped, paths taken out.

``edit_map(data, added, hidden)`` takes a map's bytes and returns a new document (docs/formats/archive-map.md,
"Writing"). The entries and archives it already has stay byte for byte; a member of an added archive takes over the
path's entry, and a hidden path leaves the map. ``sources.anno117.read_archive_map`` reads the result.
"""

from __future__ import annotations

import struct
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace

from . import filedb, rda
from .errors import CFormatError

KEY_NAME = "#32768"  # the unnamed attribute 0x8000: a path's hash in FileMap, an archive's path in ArchiveFiles
ENTRY_NAME = "#1"  # the unnamed tag 1: one entry, one archive
_FNV_OFFSET = 0xCBF29CE484222325
_FNV_PRIME = 0x100000001B3
CONTAINER_SUFFIXES = (".a7m", ".a7t")  # resource files: the game opens a member as <path>|<name>`n


class CArchiveMapEditError(CFormatError):
    """A map that is no archive map, or an added archive the map cannot name."""


@dataclass(frozen=True)
class SAddedArchive:
    """An archive the new map lists: ``path`` as the map stores it (``maindata/<name>.rda``) and the archive read."""

    path: str
    archive: rda.CRdaArchive


def path_key(path: str) -> bytes:
    """The key of a path in ``FileMap``: 64-bit FNV-1a over the UTF-16 units of the lower-cased path."""
    value = _FNV_OFFSET
    text = path.replace("\\", "/").lower()
    for unit in memoryview(text.encode("utf-16-le")).cast("H"):
        value = ((value ^ unit) * _FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return struct.pack("<Q", value)


def archive_names(data: bytes) -> list[str]:
    """The archive paths a map lists, in index order."""
    return [_archive_path(entry) for entry in _map_parts(_read(data))[1].children]


def listed_paths(data: bytes, paths: Iterable[str]) -> list[str]:
    """Which of ``paths`` the map has an entry for, sorted."""
    keys = {key.data for key in _map_parts(_read(data))[0].children[0::2]}
    return sorted(path for path in paths if path_key(path) in keys)


def _read(data: bytes) -> filedb.STag:
    try:
        return filedb.read(data)
    except filedb.CFileDBError as error:
        raise CArchiveMapEditError(f"not a readable archive map: {error}") from error


def _map_parts(root: filedb.STag) -> tuple[filedb.STag, filedb.STag]:
    """``FileMap`` and ``ArchiveFiles``."""
    files, archives = root.path("ArchiveMap/FileMap"), root.path("ArchiveMap/ArchiveFiles")
    if not isinstance(files, filedb.STag) or not isinstance(archives, filedb.STag) or len(files.children) % 2:
        raise CArchiveMapEditError("not an archive map: no ArchiveMap/FileMap and ArchiveFiles in pairs")
    return files, archives


def _archive_path(entry) -> str:
    name = entry.find(KEY_NAME) if isinstance(entry, filedb.STag) else None
    if name is None:
        raise CArchiveMapEditError("an archive of the map without its path")
    try:
        return name.data.decode("utf-16-le")
    except UnicodeDecodeError as error:
        raise CArchiveMapEditError(f"an archive path that is no text: {error}") from error


def _entry(path: str, index: int, member: rda.SRdaEntry) -> filedb.STag:
    """One entry tag; ``Flags`` only when the member's block sets any, as the game's map has it."""
    if member.flags & ~rda.FLAG_COMPRESSED:
        raise CArchiveMapEditError(f"{path}: block flags {member.flags}: only stored and compressed members are mapped")
    fields = [
        filedb.SAttrib("FileName", path.encode("utf-16-le")),
        filedb.SAttrib("ArchiveFileIndex", struct.pack("<I", index)),
        filedb.SAttrib("Position", struct.pack("<Q", member.offset)),
        filedb.SAttrib("CompressedSize", struct.pack("<Q", member.compressed_size)),
        filedb.SAttrib("UncompressedSize", struct.pack("<Q", member.size)),
        filedb.SAttrib("ModificationTime", struct.pack("<Q", member.mtime)),
    ]
    if member.flags:
        fields.append(filedb.SAttrib("Flags", struct.pack("<I", member.flags)))
    return filedb.STag(ENTRY_NAME, fields)


def _members(path: str, member: rda.SRdaEntry, archive: rda.CRdaArchive) -> Iterator[tuple[str, rda.SRdaEntry]]:
    """``path`` itself and, for a stored resource file, its members as ``path|name`` at their place in the archive:
    the game's map lists them so (the engine opens a template as ``x.a7t|gamedata.data``)."""
    yield path, member
    if not path.endswith(CONTAINER_SUFFIXES) or member.flags & rda.FLAG_COMPRESSED:
        return
    try:
        inner = rda.CRdaArchive.from_bytes(archive.read(path), path)
        for name, part in inner.entries.items():
            yield f"{path}|{name}", replace(part, offset=member.offset + part.offset)
    except rda.CRdaError:  # not a resource file after all: only the file itself is mapped
        return


class _CPairs:
    """``FileMap``'s pairs by key: an entry replaced in its place, a new one appended, a removed one left out."""

    def __init__(self, children: list) -> None:
        self.m_keys = children[0::2]
        self.m_entries = children[1::2]
        self.m_places = {key.data: place for place, key in enumerate(self.m_keys)}

    def put(self, path: str, entry: filedb.STag) -> None:
        key = path_key(path)
        place = self.m_places.get(key)
        if place is None:
            self.m_places[key] = len(self.m_keys)
            self.m_keys.append(filedb.SAttrib(KEY_NAME, key))
            self.m_entries.append(entry)
        else:
            self.m_entries[place] = entry

    def remove(self, path: str) -> None:
        place = self.m_places.pop(path_key(path), None)
        if place is not None:
            self.m_entries[place] = None

    def children(self) -> list:
        return [
            node
            for key, entry in zip(self.m_keys, self.m_entries, strict=True)
            if entry is not None
            for node in (key, entry)
        ]


def edit_map(data: bytes, added: Iterable[SAddedArchive], hidden: Iterable[str] = ()) -> bytes:
    """The map ``data`` with the ``added`` archives listed after its own, in order (a later member of a path wins), and
    without the ``hidden`` paths or the paths of an added archive's deleted blocks."""
    root = _read(data)
    files, archives = _map_parts(root)
    pairs = _CPairs(files.children)
    listed = {_archive_path(entry).lower() for entry in archives.children}
    gone = list(hidden)
    for item in added:
        if item.path.lower() in listed:
            raise CArchiveMapEditError(f"{item.path}: the map lists an archive of this path already")
        listed.add(item.path.lower())
        index = len(archives.children)
        path_field = filedb.SAttrib(KEY_NAME, item.path.encode("utf-16-le"))
        archives.children.append(filedb.STag(ENTRY_NAME, [path_field, filedb.SAttrib(KEY_NAME, b"\0")]))
        try:
            for outer, whole in item.archive.entries.items():
                for path, member in _members(outer, whole, item.archive):
                    pairs.put(path, _entry(path, index, member))
            gone += item.archive.deleted
        except rda.CRdaError as error:
            raise CArchiveMapEditError(f"{item.path}: {error}") from error
    for path in gone:
        pairs.remove(path)
    files.children = pairs.children()
    tag_ids, attr_ids = filedb.name_ids(data)
    return filedb.write(root, tag_ids, attr_ids, filedb.version(data))
