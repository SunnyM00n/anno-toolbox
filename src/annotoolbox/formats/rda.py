"""Reader for Anno RDA archives, and the codec and version records the writer shares.

"Resource File V2.0" (1404, 2070) and V2.2 (1404's History Edition archive, 2205, 1800, 117): blocks of zlib-compressed,
XOR-encrypted file tables, optionally one shared blob per block, deleted blocks. "Crypted Resource File V1.1" (1701):
one encrypted directory after the header. ``CRdaArchive`` reads; the writers (``CRdaWriter``, ``write_v*``) are in
``rdawrite``, and ``rda.write_v22`` and the other writer names still answer here (``__getattr__``). The byte layout,
the key stream, the seeds and the variants found in the games are in ``docs/formats/rda-format.md``.
"""

from __future__ import annotations

import io
import os
import struct
import threading
import zlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO

from ..infra.buildcache import write_atomic
from . import rdakept
from .errors import CFormatError
from .inflate import MAX_INFLATED_BYTES, inflate

FILE_PATH_BYTES = 520

FLAG_COMPRESSED = 1
FLAG_ENCRYPTED = 2
FLAG_CONTIGUOUS = 4  # "memory resident": the block's file data is one blob
FLAG_DELETED = 8

INDEX_CACHE_VERSION = 3
BLOB_KEPT_BYTES = 256 << 20  # decoded resident blobs one archive object holds (a resident block is cut at 64 MiB)


class CRdaError(CFormatError):
    pass


# The writers lie in rdawrite, which imports this module: they answer here by name when asked (a module-level
# ``__getattr__``, so ``rda.write_v22(...)`` and ``from .rda import CRdaWriter`` keep working), and are typed here.
if TYPE_CHECKING:
    from .rdawrite import BLOCK_MEMBERS as BLOCK_MEMBERS
    from .rdawrite import MAX_PATH_CHARS as MAX_PATH_CHARS
    from .rdawrite import RESIDENT_BYTES as RESIDENT_BYTES
    from .rdawrite import WRITABLE_FLAGS as WRITABLE_FLAGS
    from .rdawrite import CRdaWriter as CRdaWriter
    from .rdawrite import Member as Member
    from .rdawrite import SStored as SStored
    from .rdawrite import Stamps as Stamps
    from .rdawrite import archive_path as archive_path
    from .rdawrite import write_v11 as write_v11
    from .rdawrite import write_v11_file as write_v11_file
    from .rdawrite import write_v20 as write_v20
    from .rdawrite import write_v22 as write_v22
    from .rdawrite import write_v22_stored as write_v22_stored

_WRITER_NAMES = frozenset(
    {
        "BLOCK_MEMBERS",
        "MAX_PATH_CHARS",
        "RESIDENT_BYTES",
        "WRITABLE_FLAGS",
        "CRdaWriter",
        "Member",
        "SStored",
        "Stamps",
        "archive_path",
        "write_v11",
        "write_v11_file",
        "write_v20",
        "write_v22",
        "write_v22_stored",
    }
)


def __getattr__(name: str):
    if name in _WRITER_NAMES:
        from . import rdawrite

        return getattr(rdawrite, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


@dataclass(frozen=True)
class SRdaVersion:
    name: str
    magic: bytes
    padding: int
    uint: str  # struct code
    seed: int

    @property
    def uint_size(self) -> int:
        return struct.calcsize("<" + self.uint)

    @property
    def max_value(self) -> int:
        """The largest offset or size a field of this version holds (V2.0: 4 GiB - 1)."""
        return (1 << (8 * self.uint_size)) - 1

    @property
    def first_block_pos(self) -> int:
        return len(self.magic) + self.padding

    @property
    def block_header(self) -> struct.Struct:
        return struct.Struct("<II" + self.uint * 3)

    @property
    def file_header_tail(self) -> struct.Struct:
        return struct.Struct("<" + self.uint * 5)

    @property
    def file_header_size(self) -> int:
        return FILE_PATH_BYTES + self.file_header_tail.size

    @property
    def blob_info(self) -> struct.Struct:
        return struct.Struct("<" + self.uint * 2)


V2_0 = SRdaVersion("2.0", "Resource File V2.0".encode("utf-16-le"), 1008, "I", 0xA2C2A)
V2_2 = SRdaVersion("2.2", b"Resource File V2.2", 766, "Q", 0x71C71C71)
# 1701: a 256-byte magic field and the file count, encrypted as one stream with V2.0's seed
V1_1 = SRdaVersion("1.1", b"Crypted Resource File V1.1", 230, "I", 0xA2C2A)
VERSIONS = (V2_0, V2_2)
V1_HEADER = 260  # magic field, uint32 file count
V1_ENTRY = struct.Struct("<256s5I")  # ASCII path, data_offset, compressed_size, size, flags, mtime
V1_FLAGS_ZLIB = 7  # the flags 1701's archives carry: 7 with zlib, 6 stored
V1_FLAGS_STORED = 6
V1_TRAILER = 4  # zero bytes after the last file
V1_PATH_CHARS = 255  # the 256-byte path field keeps a terminator


def detect_version(head: bytes) -> SRdaVersion | None:
    for version in VERSIONS:
        if head.startswith(version.magic):
            return version
    if decrypt(head[: len(V1_1.magic) + 1], V1_1.seed).startswith(V1_1.magic):
        return V1_1
    return None


def version_named(name: str) -> SRdaVersion:
    """The version for ``"1.1"``, ``"2.0"`` or ``"2.2"``."""
    for version in (V1_1, *VERSIONS):
        if version.name == name:
            return version
    raise CRdaError(f"unknown RDA version {name!r} (known: 1.1, 2.0, 2.2)")


# Encryption

_LCG_MUL = 214013
_LCG_INC = 2531011
_g_keystreams: dict[int, tuple[bytearray, int]] = {}
_keystream_lock = threading.Lock()  # sound readers decrypt from thread pools


def _keystream_bytes(seed: int, byte_count: int) -> bytes:
    """Return the first ``n`` bytes of the XOR key stream for ``seed`` (grown lazily)."""
    with _keystream_lock:
        keystream, state = _g_keystreams.get(seed, (bytearray(), seed))
        need = (byte_count + 1) // 2
        have = len(keystream) // 2
        if need > have:
            out = bytearray()
            for _ in range(need - have):
                state = (_LCG_MUL * state + _LCG_INC) & 0xFFFFFFFF
                out += ((state >> 16) & 0x7FFF).to_bytes(2, "little")
            keystream.extend(out)
            _g_keystreams[seed] = (keystream, state)
        return bytes(keystream[:byte_count])


def decrypt(data: bytes, seed: int) -> bytes:
    """XOR ``data`` with the key stream (a trailing odd byte is left as is)."""
    even = len(data) & ~1
    if even == 0:
        return data
    keystream = _keystream_bytes(seed, even)
    body = (int.from_bytes(data[:even], "little") ^ int.from_bytes(keystream, "little")).to_bytes(even, "little")
    return body + data[even:]


def _decode(data: bytes, flags: int, seed: int, expected_size: int | None = None) -> bytes:
    if flags & FLAG_ENCRYPTED:
        data = decrypt(data, seed)
    if flags & FLAG_COMPRESSED:
        data = inflate(data, MAX_INFLATED_BYTES if expected_size is None else expected_size, CRdaError)[0]
    if expected_size is not None and len(data) != expected_size:
        raise CRdaError(f"decoded {len(data)} bytes, expected {expected_size}")
    return data


def encode(data: bytes, flags: int, level: int, seed: int) -> bytes:
    """The inverse of ``_decode``: compress, then encrypt (the XOR is its own inverse)."""
    if flags & FLAG_COMPRESSED:
        data = zlib.compress(data, level)
    return decrypt(data, seed) if flags & FLAG_ENCRYPTED else data


# Entries


@dataclass(frozen=True, slots=True)  # an install's index holds about a million: no dict each
class SRdaEntry:
    path: str  # as stored in the archive (forward slashes)
    flags: int
    offset: int  # absolute, or relative to the block blob when flags & FLAG_CONTIGUOUS
    compressed_size: int
    size: int
    mtime: int
    blob_offset: int = 0  # only for contiguous blocks
    blob_compressed_size: int = 0
    blob_size: int = 0

    @property
    def contiguous(self) -> bool:
        return bool(self.flags & FLAG_CONTIGUOUS)


@dataclass(frozen=True)
class SRdaBlock:
    """One block header and where its parts lie (V2 only)."""

    offset: int  # of the block header
    flags: int
    file_count: int
    headers_start: int  # the file headers sit before the block header (and before a resident block's two sizes)
    headers_size: int  # as stored
    headers_decoded_size: int
    next_offset: int
    blob_offset: int = 0  # resident blocks: the data blob before the file headers
    blob_stored_size: int = 0
    blob_size: int = 0


class CRdaArchive:
    """One ``.rda`` file, or the bytes of one (``data=``, ``from_bytes``). Parsing the index is lazy and cached on disk."""

    def __init__(self, path: str | Path, cache_dir: str | Path | None = None, *, data: bytes | None = None) -> None:
        self.m_path = Path(path)
        self._m_data = data
        if data is None and not self.m_path.is_file():
            raise FileNotFoundError(self.m_path)
        self.m_cache_dir = Path(cache_dir) if cache_dir and data is None else None
        self._m_version: SRdaVersion | None = None
        self._m_entries: dict[str, SRdaEntry] | None = None
        self._m_deleted: frozenset[str] = frozenset()
        self._m_blobs: dict[int, bytes] = {}

    @classmethod
    def from_bytes(cls, data: bytes, name: str = "<memory>") -> CRdaArchive:
        """An archive held in memory, such as an ``.a7m`` file read out of another archive."""
        return cls(name, data=data)

    def _open(self) -> BinaryIO:
        return io.BytesIO(self._m_data) if self._m_data is not None else self.m_path.open("rb")

    # Index

    @property
    def version(self) -> SRdaVersion:
        if self._m_version is None:
            with self._open() as file:
                head = file.read(64)
            detected = detect_version(head)
            if detected is None:
                raise CRdaError(f"{self.m_path}: not an RDA archive (unknown magic)")
            self._m_version = detected
        return self._m_version

    @property
    def entries(self) -> dict[str, SRdaEntry]:
        if self._m_entries is None:
            self._m_entries, self._m_deleted = (
                rdakept.read(self.m_path, INDEX_CACHE_VERSION, SRdaEntry, self._m_data is None, self._parse_index)
                or self._load_cached_index()
                or self._parse_index()
            )
        return self._m_entries

    @property
    def deleted(self) -> frozenset[str]:
        """The paths the archive lists in deleted blocks (flag 8): the game has no such file; ``entries`` lacks them."""
        _ = self.entries  # loads the index
        return self._m_deleted

    def __len__(self) -> int:
        return len(self.entries)

    def __contains__(self, path: str) -> bool:
        return path in self.entries

    def __iter__(self) -> Iterator[SRdaEntry]:
        return iter(self.entries.values())

    def _load_cached_index(self) -> tuple[dict[str, SRdaEntry], frozenset[str]] | None:
        return rdakept.read_json(self.m_path, self.m_cache_dir, INDEX_CACHE_VERSION, SRdaEntry)

    def _save_cached_index(self, entries: dict[str, SRdaEntry], deleted: frozenset[str]) -> None:
        rdakept.write(self.m_path, INDEX_CACHE_VERSION, entries, deleted, self._m_data is None)
        rdakept.write_json(self.m_path, self.m_cache_dir, INDEX_CACHE_VERSION, entries, deleted)

    def _parse_index(self) -> tuple[dict[str, SRdaEntry], frozenset[str]]:
        if self.version is V1_1:
            entries, deleted = self._parse_v1(), frozenset()
        else:
            entries, dead = {}, set()
            with self._open() as file:
                for block in self._walk_blocks(file):
                    for entry in self._parse_block(file, block):  # later blocks override earlier ones
                        if block.flags & FLAG_DELETED:
                            entries.pop(entry.path, None)
                            dead.add(entry.path)
                        else:
                            dead.discard(entry.path)
                            entries[entry.path] = entry
            deleted = frozenset(dead)
        self._save_cached_index(entries, deleted)
        return entries, deleted

    def blocks(self) -> Iterator[SRdaBlock]:
        """Every block header in chain order (V2 archives; V1.1 has no blocks)."""
        if self.version is V1_1:
            raise CRdaError(f"{self.m_path}: a V1.1 archive has no blocks")
        with self._open() as file:
            yield from self._walk_blocks(file)

    def block_members(self) -> Iterator[tuple[SRdaBlock, list[SRdaEntry]]]:
        """Every block with the entries its directory lists, in chain order (V2 only; a deleted block's entries too)."""
        if self.version is V1_1:
            raise CRdaError(f"{self.m_path}: a V1.1 archive has no blocks")
        with self._open() as file:
            for block in self._walk_blocks(file):
                yield block, list(self._parse_block(file, block))

    def _walk_blocks(self, file: BinaryIO) -> Iterator[SRdaBlock]:
        version = self.version
        file_size = file.seek(0, os.SEEK_END)
        file.seek(version.first_block_pos)
        first = file.read(version.uint_size)
        if len(first) != version.uint_size:
            raise CRdaError(f"{self.m_path}: truncated archive header")
        (next_block,) = struct.unpack("<" + version.uint, first)
        seen: set[int] = set()
        while 0 < next_block < file_size and next_block not in seen:
            seen.add(next_block)
            file.seek(next_block)
            raw = file.read(version.block_header.size)
            if len(raw) != version.block_header.size:
                raise CRdaError(f"{self.m_path}: truncated block header at {next_block}")
            flags, file_count, stored, decoded, following = version.block_header.unpack(raw)
            headers_start, blob_offset, blob_stored, blob_size = next_block - stored, 0, 0, 0
            if flags & FLAG_CONTIGUOUS and file_count and not flags & FLAG_DELETED:
                sizes_at = next_block - version.blob_info.size
                file.seek(max(sizes_at, 0))
                sizes = file.read(version.blob_info.size)
                if sizes_at < 0 or len(sizes) != version.blob_info.size:
                    raise CRdaError(f"{self.m_path}: truncated resident block at {next_block}")
                blob_stored, blob_size = version.blob_info.unpack(sizes)
                headers_start -= version.blob_info.size
                blob_offset = headers_start - blob_stored
            if headers_start < 0 or blob_offset < 0 or (file_count and file_count * version.file_header_size > decoded):
                raise CRdaError(f"{self.m_path}: block at {next_block} states sizes that leave the file")
            yield SRdaBlock(
                next_block,
                flags,
                file_count,
                headers_start,
                stored,
                decoded,
                following,
                blob_offset,
                blob_stored,
                blob_size,
            )
            next_block = following

    def _parse_v1(self) -> dict[str, SRdaEntry]:
        """V1.1: the directory right after the header, one encrypted stream of ``V1_ENTRY`` records.
        Only bit 1 of an entry's flags is the zlib flag of V2; the data is never encrypted (1701
        sets 6 or 7 on every file)."""
        with self._open() as file:
            head = decrypt(file.read(V1_HEADER), V1_1.seed)
            if len(head) != V1_HEADER:
                raise CRdaError(f"{self.m_path}: truncated V1.1 header")
            (count,) = struct.unpack_from("<I", head, V1_HEADER - 4)
            if count * V1_ENTRY.size > file.seek(0, os.SEEK_END) - V1_HEADER:  # before a read of 4 billion entries
                raise CRdaError(f"{self.m_path}: the V1.1 directory of {count} entries does not fit the file")
            file.seek(V1_HEADER)
            table = decrypt(file.read(count * V1_ENTRY.size), V1_1.seed)
        if len(table) != count * V1_ENTRY.size:
            raise CRdaError(f"{self.m_path}: truncated V1.1 directory")
        entries = {}
        for raw_path, offset, compressed_size, size, flags, mtime in V1_ENTRY.iter_unpack(table):
            path = raw_path.split(b"\0", 1)[0].decode("latin-1").replace("\\", "/")
            entries[path] = SRdaEntry(path, flags & FLAG_COMPRESSED, offset, compressed_size, size, mtime)
        return entries

    def _parse_block(self, file: BinaryIO, block: SRdaBlock) -> Iterator[SRdaEntry]:
        """The entries of one block, a deleted block's too (their flags say so); empty blocks give none."""
        if not block.file_count:
            return
        version = self.version
        file.seek(block.headers_start)
        raw = file.read(block.headers_size)
        headers = _decode(
            raw, block.flags & (FLAG_COMPRESSED | FLAG_ENCRYPTED), version.seed, block.headers_decoded_size
        )
        record_size = version.file_header_size
        if len(headers) < block.file_count * record_size:
            raise CRdaError(f"{self.m_path}: block at {block.offset} has truncated file headers")
        for i in range(block.file_count):
            record = headers[i * record_size : (i + 1) * record_size]
            path = record[:FILE_PATH_BYTES].decode("utf-16-le", errors="replace").rstrip("\0")
            data_offset, compressed_size, size, mtime, _unused = version.file_header_tail.unpack(
                record[FILE_PATH_BYTES:]
            )
            blob = (block.blob_offset, block.blob_stored_size, block.blob_size)
            yield SRdaEntry(path, block.flags, data_offset, compressed_size, size, mtime, *blob)

    # Contents

    def read(self, path: str) -> bytes:
        entry = self.entries.get(path)
        if entry is None:
            raise FileNotFoundError(f"{self.m_path.name}:{path}")
        return self.read_entry(entry)

    def read_all(self, paths: Iterable[str] | None = None) -> dict[str, bytes]:
        """The bytes of every member (or of ``paths``, in that order); a missing path or bad data is an ``CRdaError``."""
        try:
            return {path: self.read(path) for path in (self.entries if paths is None else paths)}
        except FileNotFoundError as error:
            raise CRdaError(f"no member {error}") from None

    def read_entry(self, entry: SRdaEntry) -> bytes:
        if entry.contiguous:
            blob = self._blob(entry)
            data = blob[entry.offset : entry.offset + entry.size]
            if len(data) != entry.size:
                raise CRdaError(f"{self.m_path.name}:{entry.path}: blob slice out of range")
            return data
        with self._open() as file:
            raw = self._read_at(file, entry.offset, entry.compressed_size, entry.path)
        if len(raw) != entry.compressed_size:
            raise CRdaError(f"{self.m_path.name}:{entry.path}: truncated data")
        return _decode(raw, entry.flags, self.version.seed, entry.size)

    def _read_at(self, file: BinaryIO, offset: int, size: int, what: str) -> bytes:
        """``size`` bytes at ``offset``; a position or size the file system cannot take (a hostile 64-bit field) is a
        ``CRdaError``, not an ``OverflowError``."""
        try:
            file.seek(offset)
            return file.read(size)
        except (OverflowError, OSError, ValueError, MemoryError):
            raise CRdaError(f"{self.m_path.name}:{what}: {size} bytes at {offset} cannot be read") from None

    def stored_bytes(self, entry: SRdaEntry) -> bytes:
        """The member's bytes as they lie in the file (compressed, encrypted); not for a resident member."""
        with self._open() as file:
            return self._read_at(file, entry.offset, entry.compressed_size, entry.path)

    def directory_of(self, block: SRdaBlock) -> tuple[bytes, bytes]:
        """A block's file directory as ``(stored, decoded)``: the bytes in the file and what they decode to."""
        with self._open() as file:
            file.seek(block.headers_start)
            stored = file.read(block.headers_size)
        flags = block.flags & (FLAG_COMPRESSED | FLAG_ENCRYPTED)
        return stored, _decode(stored, flags, self.version.seed, block.headers_decoded_size)

    def blob_of(self, block: SRdaBlock) -> tuple[bytes, bytes]:
        """A resident block's data blob as ``(stored, decoded)``."""
        with self._open() as file:
            file.seek(block.blob_offset)
            stored = file.read(block.blob_stored_size)
        return stored, _decode(
            stored, block.flags & (FLAG_COMPRESSED | FLAG_ENCRYPTED), self.version.seed, block.blob_size
        )

    def _blob(self, entry: SRdaEntry) -> bytes:
        blob = self._m_blobs.pop(entry.blob_offset, None)  # popped and put back last: the order is the use
        if blob is None:
            with self._open() as file:
                raw = self._read_at(file, entry.blob_offset, entry.blob_compressed_size, entry.path)
            blob = _decode(raw, entry.flags, self.version.seed, entry.blob_size)
        self._m_blobs[entry.blob_offset] = blob
        while len(self._m_blobs) > 1 and sum(map(len, self._m_blobs.values())) > BLOB_KEPT_BYTES:
            self._m_blobs.pop(next(iter(self._m_blobs)))  # the least recently read goes first; the newest stays
        return blob

    def open_member(self, path: str) -> CRdaArchive:
        """A member that is an archive itself (an ``.a6m`` / ``.a7m`` / ``.a7t`` file, ``rd3d.data``), read in memory."""
        return CRdaArchive.from_bytes(self.read(path), f"{self.m_path.name}|{path.rsplit('/', 1)[-1]}")

    def extract(self, path: str, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(dest, self.read(path), is_synchronous=False)
        return dest
