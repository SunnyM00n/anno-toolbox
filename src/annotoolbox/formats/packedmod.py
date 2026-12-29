"""A packed mod's files as the game finds them: loose files first, then the members of its archives.

A packed mod keeps content in ``.rda`` archives listed by a descriptor (``data/<mod>/archives/archives.json``) and
has the packed loose files removed. ``CPackedMod(root, folder)`` reads the descriptor in ``folder`` and answers
``exists``, ``read``, ``size`` and ``paths`` by the lower-cased mod path; ``packed_folders(root)`` finds the folders
that hold a descriptor, so a reader needs no name of the mod that wrote it (docs/branch-build.md, 6.4).
"""

from __future__ import annotations

import json
import zlib
from collections.abc import Iterator
from pathlib import Path

from . import rda
from .errors import CFormatError

DESCRIPTOR = "archives.json"  # beside the archives: what the helper library mounts and checks
FORMAT = 1  # of the descriptor (and of the pack's cache): a change of the pack rules raises it
SAMPLE_BYTES = 64 << 10  # [I] what the helper library reads at three places of an archive before it mounts it


def sample_regions(size: int) -> list[tuple[int, int]]:
    """``(offset, length)`` of the pieces the archive's sample digest covers: the whole file up to three samples, else
    its start, middle and end. The helper library reads the same pieces before it mounts the archive."""
    if size <= 3 * SAMPLE_BYTES:
        return [(0, size)]
    return [(0, SAMPLE_BYTES), (size // 2 - SAMPLE_BYTES // 2, SAMPLE_BYTES), (size - SAMPLE_BYTES, SAMPLE_BYTES)]


def sample_crc(path: Path) -> str:
    """The descriptor's ``sample``: CRC-32 over the size (8 bytes, little endian) and ``sample_regions``, as 8 hex
    digits. It catches a truncated or swapped archive without reading gigabytes at the start of every game."""
    size = Path(path).stat().st_size
    crc = zlib.crc32(size.to_bytes(8, "little"))
    with Path(path).open("rb") as file:
        for offset, length in sample_regions(size):
            file.seek(offset)
            crc = zlib.crc32(file.read(length), crc)
    return f"{crc:08x}"


class CPackError(CFormatError):
    """The mod cannot be packed as asked (too many archives, a shard over the limit) or its descriptor is damaged."""


def read_descriptor(root: Path, folder: str) -> dict | None:
    """The mod's descriptor, None when the mod has none; ``CPackError`` when it is not one."""
    path = root / folder / DESCRIPTOR
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CPackError(f"{folder}/{DESCRIPTOR}: unreadable ({exc})") from exc
    archives = data.get("archives") if isinstance(data, dict) else None
    if not isinstance(archives, list) or not all(isinstance(archive, dict) for archive in archives):
        raise CPackError(f"{folder}/{DESCRIPTOR}: not a descriptor (no list of archives)")
    if data.get("format") != FORMAT:
        raise CPackError(f"{folder}/{DESCRIPTOR}: format {data.get('format')!r}, this build reads {FORMAT}")
    return data


def packed_folders(root: Path) -> list[str]:
    """The folders (``data/<mod>/archives``) below ``root`` that hold a descriptor, sorted."""
    data = Path(root) / "data"
    if not data.is_dir():
        return []
    return sorted(
        f"data/{child.name}/archives" for child in data.iterdir() if (child / "archives" / DESCRIPTOR).is_file()
    )


class CPackedMod:
    """The view; a mod without a descriptor (or ``folder`` None) is its loose files alone."""

    def __init__(self, root: Path, folder: str | None) -> None:
        self.m_root = Path(root)
        self.m_descriptor = read_descriptor(self.m_root, folder) if folder is not None else None
        self.m_archives: list[rda.CRdaArchive] = []
        self.m_members: dict[str, tuple[rda.CRdaArchive, rda.SRdaEntry]] = {}
        for archive_doc in (self.m_descriptor or {}).get("archives", []):
            path = self.m_root / str(archive_doc.get("path", ""))
            if not path.is_file():
                continue  # the pack check reports it
            archive = rda.CRdaArchive(path)
            self.m_archives.append(archive)
            for key, entry in archive.entries.items():
                self.m_members[key] = (archive, entry)  # the archive mounted last wins, as in the game

    @property
    def is_packed(self) -> bool:
        return self.m_descriptor is not None

    @property
    def archive_docs(self) -> list[dict]:
        """The descriptor's archive entries (none for a loose mod)."""
        return list((self.m_descriptor or {}).get("archives", []))

    def _loose(self, key: str) -> Path | None:
        path = self.m_root / key
        return path if path.is_file() else None

    def exists(self, key: str) -> bool:
        return self._loose(key) is not None or key.lower() in self.m_members

    def size(self, key: str) -> int | None:
        """The file's size, loose first; None when the mod has no such file."""
        if loose := self._loose(key):
            return loose.stat().st_size
        found = self.m_members.get(key.lower())
        return found[1].size if found else None

    def read(self, key: str) -> bytes:
        if loose := self._loose(key):
            return loose.read_bytes()
        found = self.m_members.get(key.lower())
        if found is None:
            raise FileNotFoundError(key)
        return found[0].read_entry(found[1])

    def archived(self, key: str) -> bool:
        return key.lower() in self.m_members

    def members(self) -> Iterator[tuple[str, rda.CRdaArchive, int]]:
        """Every archived file as (lower-cased mod path, its archive, its size), in the archives' order."""
        for key, (archive, entry) in self.m_members.items():
            yield key, archive, entry.size

    def paths(self, prefix: str) -> list[str]:
        """The lower-cased paths of the files in the folder ``prefix`` (ending in ``/``), loose and archived, sorted."""
        found = {key for key in self.m_members if key.startswith(prefix) and "/" not in key[len(prefix) :]}
        folder = self.m_root / prefix
        if folder.is_dir():
            found |= {f"{prefix}{entry.name}".lower() for entry in folder.iterdir() if entry.is_file()}
        return sorted(found)
