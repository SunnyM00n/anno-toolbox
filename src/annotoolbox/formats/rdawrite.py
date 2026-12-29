"""RDA archives written: V1.1, V2.0 and V2.2 (docs/formats/rda-format.md, "Writing").

``write_v20`` / ``write_v22`` / ``write_v22_stored`` / ``write_v11`` make an archive in memory, ``write_v11_file`` and
``CRdaWriter`` write one to disk member by member (many members per block, equal content shared). ``SStored`` takes a
member as it lies in another archive. The reader is ``rda.CRdaArchive``; the codec and the version records are
``rda``'s.
"""

from __future__ import annotations

import hashlib
import os
import struct
import zlib
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from .rda import (
    FILE_PATH_BYTES,
    FLAG_COMPRESSED,
    FLAG_CONTIGUOUS,
    FLAG_DELETED,
    FLAG_ENCRYPTED,
    V1_1,
    V1_ENTRY,
    V1_FLAGS_STORED,
    V1_FLAGS_ZLIB,
    V1_HEADER,
    V1_PATH_CHARS,
    V1_TRAILER,
    V2_0,
    V2_2,
    VERSIONS,
    CRdaArchive,
    CRdaError,
    SRdaEntry,
    SRdaVersion,
    decrypt,
    encode,
)


@dataclass(frozen=True)
class SStored:
    """A member taken as it lies in another archive: ``packed`` is its bytes as stored (compressed and encrypted as that
    block's flags say), ``size`` its size. A writer given one uses the bytes as they are, so a member nobody changed
    stays what it was whatever made the compression (not for a resident member)."""

    archive: CRdaArchive
    entry: SRdaEntry

    @property
    def size(self) -> int:
        return self.entry.size

    @property
    def packed(self) -> bytes:
        return self.archive.stored_bytes(self.entry)


Member = bytes | Path | SStored
Stamps = int | Mapping[str, int]  # one modification time for every file, or one per path


def _stamp(timestamp: Stamps, path: str) -> int:
    return timestamp.get(path, 0) if isinstance(timestamp, Mapping) else timestamp


WRITABLE_FLAGS = FLAG_COMPRESSED | FLAG_ENCRYPTED


def check_flags(flags: int, allowed: int = WRITABLE_FLAGS) -> None:
    if flags & ~allowed:
        raise CRdaError(f"block flags {flags}: only flags {allowed} (stored, compressed, encrypted) are written here")


def write_v22(files: dict[str, bytes], timestamp: Stamps = 0, *, flags: int = FLAG_COMPRESSED) -> bytes:
    """A V2.2 archive in the layout of 117's island ``.a7m`` files: one block per file, file data
    and file headers zlib-compressed (flag 1), blocks chained, the last one pointing at the end.
    ``flags`` can be any mix of compressed and encrypted (2205 ships encrypted, uncompressed blocks)."""
    return _write(files, V2_2, flags, timestamp)


def write_v22_stored(files: dict[str, bytes], timestamp: Stamps = 0) -> bytes:
    """A V2.2 archive with nothing compressed or encrypted (flags 0), as 117's savegames are."""
    return _write(files, V2_2, 0, timestamp)


def write_v20(
    files: dict[str, bytes], timestamp: Stamps = 0, *, flags: int = WRITABLE_FLAGS, is_verbatim: bool = False
) -> bytes:
    """A V2.0 archive like 2070's ``patch9.rda`` (flags 3); ``is_verbatim``: the game's paths, only length checked."""
    return _write(files, V2_0, flags, timestamp, is_verbatim)


def _v11_record(path: str, data: bytes | SStored, offset_bytes: int, flags: int, stamp: int) -> tuple[bytes, bytes]:
    """A V1.1 directory record and the bytes of the file as stored (a ``SStored`` member as it is)."""
    try:
        raw_path = path.encode("latin-1")
    except UnicodeEncodeError:
        raise CRdaError(f"path {path!r}: V1.1 paths are Latin-1") from None
    if len(raw_path) > V1_PATH_CHARS:
        raise CRdaError(f"path {path!r} is over {V1_PATH_CHARS} characters")
    if isinstance(data, SStored):
        return V1_ENTRY.pack(raw_path, offset_bytes, data.entry.compressed_size, data.size, flags, stamp), data.packed
    packed = zlib.compress(data, 1) if flags == V1_FLAGS_ZLIB else data
    return V1_ENTRY.pack(raw_path, offset_bytes, len(packed), len(data), flags, stamp), packed


def write_v11(files: dict[str, bytes], timestamp: Stamps = 0, *, should_compress: bool = True) -> bytes:
    """A V1.1 archive in the layout of 1701's ``data0.rda``: header and directory encrypted, file
    data zlib-compressed (flags 7) or stored (6), then the four trailing bytes the shipped archives end in."""
    head = V1_1.magic.ljust(V1_HEADER - 4, b"\0") + struct.pack("<I", len(files))
    flags = V1_FLAGS_ZLIB if should_compress else V1_FLAGS_STORED
    offset = V1_HEADER + len(files) * V1_ENTRY.size
    table, body = bytearray(), bytearray()
    for path, data in files.items():
        record, packed = _v11_record(path, data, offset + len(body), flags, _stamp(timestamp, path))
        table += record
        body += packed
    return decrypt(head, V1_1.seed) + decrypt(bytes(table), V1_1.seed) + bytes(body) + bytes(V1_TRAILER)


def write_v11_file(
    dest: str | Path, members: Iterable[tuple[str, Member]], timestamp: Stamps = 0, *, should_compress: bool = True
) -> Path:
    """``write_v11`` to disk, one member at a time (files are read when their turn comes), under ``<dest>.part``."""
    dest = Path(dest)
    members = list(members)  # the directory comes first, so the count must be known
    flags = V1_FLAGS_ZLIB if should_compress else V1_FLAGS_STORED
    part = dest.with_name(dest.name + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with part.open("wb") as file:
            file.write(bytes(V1_HEADER + len(members) * V1_ENTRY.size))
            table = bytearray()
            for path, source in members:
                data = source if isinstance(source, bytes | SStored) else Path(source).read_bytes()
                record, packed = _v11_record(path, data, file.tell(), flags, _stamp(timestamp, path))
                table += record
                file.write(packed)
            file.write(bytes(V1_TRAILER))
            head = V1_1.magic.ljust(V1_HEADER - 4, b"\0") + struct.pack("<I", len(members))
            file.seek(0)
            file.write(decrypt(head, V1_1.seed) + decrypt(bytes(table), V1_1.seed))
        os.replace(part, dest)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    return dest


MAX_PATH_CHARS = FILE_PATH_BYTES // 2 - 1  # the path field is UTF-16 with a terminator
BLOCK_MEMBERS = 10_000  # members per block: one block's directory stays a few MB however big the archive
RESIDENT_BYTES = 64 << 20  # a resident block's blob is built in memory: it is cut at this many bytes of members


def archive_path(path: str) -> str:
    """``path`` if the game's mount can find it, else ``CRdaError``: lower case, forward slashes, no leading ``./`` or
    ``/``, no blanks at the ends, at most 259 characters (docs/formats/rda-format.md, "Paths the game finds")."""
    problem = None
    if not path or len(path) > MAX_PATH_CHARS:
        problem = f"empty or over {MAX_PATH_CHARS} characters"
    elif path != path.strip() or "\\" in path or path.startswith(("/", "./")):
        problem = "blanks at an end, a backslash or a leading ./ or /"
    elif any("A" <= character <= "Z" for character in path):
        problem = "a capital letter (the game looks up the lower-cased path)"
    elif ".." in path.split("/") or ":" in path.split("/")[0]:
        problem = "a .. step or a drive (an archive path is relative to the game's root)"
    if problem:
        raise CRdaError(f"path {path!r} cannot be found by the game: {problem}")
    return path


class CRdaWriter:
    """A V2.x archive written to disk member by member, many members per block (docs/formats/rda-format.md, "Writing").

    ``add_block`` takes ``(path, data)`` pairs, ``flags`` any mix of ``FLAG_COMPRESSED`` and ``FLAG_ENCRYPTED`` (0 is
    stored), a zlib ``level`` per member. With ``allow_resident`` a block can also be ``FLAG_CONTIGUOUS`` (one shared
    blob; 117's game refuses such members). ``add_deleted`` lists paths in a deleted block. Equal content shares one
    copy, so two paths can name one offset. Written to ``<dest>.part``, moved into place by ``close``.
    """

    def __init__(
        self,
        dest: str | Path,
        version: SRdaVersion = V2_2,
        timestamp: Stamps = 0,
        *,
        should_dedup: bool = True,
        allow_resident: bool = False,
        reuse: Mapping[tuple[str, bytes, int], bytes] | None = None,
        allow_empty: bool = False,
    ) -> None:
        if version not in VERSIONS:
            raise CRdaError(f"cannot write version {version.name} with RdaWriter")
        self._m_reuse = (
            reuse or {}
        )  # ("directory" or "blob", blake2b-16 of the decoded bytes, flags) -> as an archive stored it
        self.m_dest = Path(dest)
        self.m_version = version
        self.m_timestamp = timestamp
        self.m_dedup = should_dedup
        self.m_allow_resident = allow_resident
        self.m_allow_empty = allow_empty  # the games' own archives hold a few members of size 0
        self.m_members = 0
        self._m_uint = struct.Struct("<" + version.uint)
        self._m_paths: set[str] = set()
        self._m_shared: dict[tuple[bytes, int, int], tuple[int, int]] = {}
        self._m_headers: list[int] = []  # file offset of each block header
        self._m_part = self.m_dest.with_name(self.m_dest.name + ".part")
        self.m_dest.parent.mkdir(parents=True, exist_ok=True)
        self._m_f = self._m_part.open("wb+")
        self._m_f.write(
            version.magic + b"\0" * (version.padding + self._m_uint.size)
        )  # first block's offset patched later

    def __enter__(self) -> CRdaWriter:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        if exc_type is None:
            self.close()
        else:
            self.abort()

    @property
    def copies(self) -> int:
        """How many stored copies the members share out (with ``dedup``)."""
        return len(self._m_shared)

    def abort(self) -> None:
        if not self._m_f.closed:
            self._m_f.close()
        self._m_part.unlink(missing_ok=True)

    def _fits(self) -> None:
        if self._m_f.tell() > self.m_version.max_value:
            raise CRdaError(
                f"the archive passes the {self.m_version.max_value + 1} bytes a V{self.m_version.name} field holds"
            )

    def add_block(
        self,
        members: Iterable[tuple[str, Member]],
        flags: int = FLAG_COMPRESSED,
        level: int | Callable[[str], int] = 1,
    ) -> None:
        """The members as one or more blocks (see the class); ``level`` is one number or a function of the path
        (a resident block takes the value for its first path)."""
        resident = flags & FLAG_CONTIGUOUS
        if resident and not self.m_allow_resident:
            raise CRdaError(
                f"block flags {flags}: resident members (flag 4) are refused, the game finds none (allow_resident)"
            )
        check_flags(flags & ~FLAG_CONTIGUOUS)
        chunk: list[tuple[str, Member]] = []
        weight = 0
        for member in members:
            if resident and chunk and weight >= RESIDENT_BYTES:
                self._write_resident(chunk, flags, level)
                chunk, weight = [], 0
            chunk.append(member)
            source = member[1]
            weight += (
                len(source)
                if isinstance(source, bytes)
                else source.size
                if isinstance(source, SStored)
                else Path(source).stat().st_size
            )
            if len(chunk) == BLOCK_MEMBERS:
                (self._write_resident if resident else self._write_block)(chunk, flags, level)
                chunk, weight = [], 0
        if chunk:
            (self._write_resident if resident else self._write_block)(chunk, flags, level)

    def add_deleted(self, paths: Iterable[str]) -> None:
        """A deleted block (flag 8) for ``paths``: the game has no such file, whatever an older archive holds."""
        todo = list(paths)
        for start in range(0, len(todo), BLOCK_MEMBERS):
            directory = bytearray()
            for path in todo[start : start + BLOCK_MEMBERS]:
                self._register(archive_path(path))
                directory += path.encode("utf-16-le").ljust(FILE_PATH_BYTES, b"\0")
                directory += self.m_version.file_header_tail.pack(0, 0, 0, 0, 0)
            self._finish_block(
                directory, bytes(directory), FLAG_DELETED, len(directory) // self.m_version.file_header_size
            )

    def add_empty(self, flags: int) -> None:
        """A block that lists no file (the games' tools leave some at the end of an archive): a header, no directory."""
        self._finish_block(b"", b"", flags, 0)

    def _register(self, path: str) -> None:
        if path in self._m_paths:
            raise CRdaError(f"path {path!r} is in the archive twice")
        self._m_paths.add(path)

    def _member(self, path: str, source: Member, ahead: tuple | None = None) -> bytes | SStored:
        archive_path(path)
        if ahead is not None:
            data = ahead[0]
        else:
            data = source if isinstance(source, bytes | SStored) else Path(source).read_bytes()
        if not data and not self.m_allow_empty:
            raise CRdaError(f"member {path!r} is empty (the game never finds an empty member)")
        self._register(path)
        return data

    def _finish_block(
        self, directory: bytes | bytearray, stored: bytes, flags: int, count: int, resident: bytes = b""
    ) -> None:
        """The directory (``stored`` is how it lies in the file), a resident block's two sizes, the block header."""
        file = self._m_f
        file.write(stored)
        file.write(resident)
        self._m_headers.append(file.tell())
        file.write(self.m_version.block_header.pack(flags, count, len(stored), len(directory), 0))
        self._fits()
        self.m_members += count

    def _store(
        self, data: bytes | SStored, flags: int, level: int, ahead: tuple | None = None
    ) -> tuple[tuple[int, int], int]:
        """Write one member's bytes: ``((offset, stored size), size)``. Equal content shares one copy (``dedup``); a
        ``SStored`` member shares only as it did in its archive; a member that stores nothing lies at offset 0. ``ahead``:
        what ``_prepare`` made of the member in a thread."""
        if isinstance(data, SStored):
            packed, size = data.packed, data.size
            place = f"{data.archive.m_path.resolve()}:{data.entry.offset}:{data.entry.compressed_size}"
            key = (place.encode(), flags, -1)
        elif ahead is not None and ahead[1] is not None:
            packed, size, key = ahead[2], len(data), (ahead[1], flags, level)
        else:
            packed, size, key = None, len(data), (hashlib.blake2b(data, digest_size=16).digest(), flags, level)
        where = self._m_shared.get(key) if self.m_dedup else None
        if where is None:
            if packed is None:
                assert isinstance(data, bytes)  # a ``SStored`` member always has its packed bytes
                packed = encode(data, flags, level, self.m_version.seed)
            where = (self._m_f.tell() if packed else 0, len(packed))
            self._m_f.write(packed)
            self._fits()
            self._m_shared[key] = where
        return where, size

    def _taken_ahead(self) -> tuple | None:
        """What a thread made of the next member (``CRdaThreadedWriter``); None: the writer makes it itself."""
        return None

    def _write_block(self, chunk: list, flags: int, level: int | Callable[[str], int]) -> None:
        version = self.m_version
        directory = bytearray()
        for path, source in chunk:
            ahead = self._taken_ahead()
            data = self._member(path, source, ahead)
            member_level = level(path) if callable(level) else level
            where, size = self._store(data, flags, member_level, ahead)
            directory += path.encode("utf-16-le").ljust(FILE_PATH_BYTES, b"\0")
            directory += version.file_header_tail.pack(where[0], where[1], size, _stamp(self.m_timestamp, path), 0)
        digest = hashlib.blake2b(directory, digest_size=16).digest()
        stored = self._m_reuse.get(("directory", digest, flags)) or encode(bytes(directory), flags, 1, version.seed)
        self._finish_block(directory, stored, flags, len(chunk))

    def _write_resident(self, chunk: list, flags: int, level: int | Callable[[str], int]) -> None:
        """One block whose file data is a single blob: blob, file headers, the blob's two sizes, the block header."""
        version = self.m_version
        blob, directory = bytearray(), bytearray()
        for path, source in chunk:
            data = self._member(path, source)
            if isinstance(data, SStored):
                raise CRdaError(
                    f"member {path!r}: a resident block holds one blob, its members cannot be taken as stored"
                )
            directory += path.encode("utf-16-le").ljust(FILE_PATH_BYTES, b"\0")
            directory += version.file_header_tail.pack(
                len(blob), len(data), len(data), _stamp(self.m_timestamp, path), 0
            )
            blob += data
        blob_key = ("blob", hashlib.blake2b(blob, digest_size=16).digest(), flags)
        packed = self._m_reuse.get(blob_key) or encode(
            bytes(blob), flags, level(chunk[0][0]) if callable(level) else level, version.seed
        )
        self._m_f.write(packed)
        sizes = version.blob_info.pack(len(packed), len(blob))
        digest = hashlib.blake2b(directory, digest_size=16).digest()
        stored = self._m_reuse.get(("directory", digest, flags)) or encode(bytes(directory), flags, 1, version.seed)
        self._finish_block(directory, stored, flags, len(chunk), sizes)

    def close(self) -> Path:
        """Chain the blocks, move the archive to its name, return it."""
        file, uint = self._m_f, self._m_uint
        end = file.seek(0, os.SEEK_END)
        for k, position in enumerate(self._m_headers):
            next_offset = self._m_headers[k + 1] if k + 1 < len(self._m_headers) else end
            file.seek(position + 8 + 2 * uint.size)
            file.write(uint.pack(next_offset))
        file.seek(self.m_version.first_block_pos)
        file.write(uint.pack(self._m_headers[0] if self._m_headers else end))
        file.close()
        os.replace(self._m_part, self.m_dest)
        return self.m_dest


def _write(
    files: dict[str, bytes], version: SRdaVersion, flags: int, timestamp: Stamps, is_verbatim: bool = False
) -> bytes:
    check_flags(flags)
    uint = struct.Struct("<" + version.uint)
    out = bytearray(version.magic + b"\0" * version.padding + b"\0" * uint.size)  # first-block offset patched below
    block_offsets = []
    for path, data in files.items():
        if not is_verbatim:
            archive_path(path)
        elif not path or len(path) > MAX_PATH_CHARS:  # the game's own entries: only a cut path field is refused
            raise CRdaError(f"path {path!r} is empty or over {MAX_PATH_CHARS} characters")
        packed = encode(data, flags, 1, version.seed)  # the vanilla files use the fastest level (header 78 01)
        data_offset = len(out)
        out += packed
        header = path.encode("utf-16-le").ljust(FILE_PATH_BYTES, b"\0")
        header += version.file_header_tail.pack(data_offset, len(packed), len(data), _stamp(timestamp, path), 0)
        packed_header = encode(header, flags, 1, version.seed)
        out += packed_header
        block_offsets.append(len(out))
        out += version.block_header.pack(flags, 1, len(packed_header), len(header), 0)
    for k, block_offset in enumerate(block_offsets):
        next_offset = block_offsets[k + 1] if k + 1 < len(block_offsets) else len(out)
        uint.pack_into(out, block_offset + 8 + 2 * uint.size, next_offset)
    uint.pack_into(out, version.first_block_pos, block_offsets[0] if block_offsets else len(out))
    return bytes(out)
