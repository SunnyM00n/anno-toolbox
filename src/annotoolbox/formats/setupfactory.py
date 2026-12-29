"""Setup Factory 8 and 9 installers: the files a setup program carries, listed and unpacked without running it.

``read(path)`` lists an installer (``SInstaller``: the setup's own files and the files it installs, with their
destination folders and install packages); ``extract(handle, entry)`` returns one file's bytes, checked against its
size and CRC-32. LZMA (the ``.lzma`` "alone" stream of Setup Factory 8 and 9) is read with the standard library; the
PKWARE DCL implode of older versions and LZMA2 raise ``CSetupFactoryError``. The layout: docs/formats/setup-factory.md.
"""

from __future__ import annotations

import io
import lzma
import re
import struct
import zlib
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import BinaryIO

from .errors import CFormatError

SIGNATURE = bytes(byte for value in range(0xE0, 0xE8) for byte in (value, value))  # Setup Factory 8 and later
SCRIPT_NAME = "irsetup.dat"
FILE_CLASS = b"CSetupFileData"
NAME_FIELD_BYTES = 264
MAX_SCRIPT_BYTES = 1 << 28  # what a file whose size the installer does not state (the script) may unpack to
MANY_FILES = 1000  # a first count above this is the low half of the script engine's size (docs "Setup files")
SCRIPT_ENGINE_NAME = "lua5.1.dll"  # the name the open-source readers give that record; the installer states none
_MANIFEST_VERSION = re.compile(rb'<assemblyIdentity[^>]*?version="(\d+)\.(\d+)\.\d+\.\d+"', re.DOTALL)


class CSetupFactoryError(CFormatError):
    """The file is no Setup Factory 8/9 installer, is cut short, or holds a compression this reader lacks."""


class ESetupCompression(Enum):
    STORED = "stored"
    LZMA = "lzma"


@dataclass(frozen=True)
class SPackedFile:
    """One file of the installer: where its packed bytes start, how many there are and what they unpack to."""

    name: str
    offset: int
    packed_size_bytes: int
    crc32: int  # of the unpacked bytes
    compression: ESetupCompression
    size_bytes: int = -1  # the unpacked size; -1 where the installer does not state it (the setup's own files)


@dataclass(frozen=True)
class SInstallFile:
    """A file the setup installs: its packed bytes, where it goes and the install packages it belongs to."""

    packed: SPackedFile
    source_path: str  # where the file lay on the author's machine when the setup was built
    destination: str  # the folder, with the setup's variables (``%AppFolder%\\data``)
    packages: tuple[str, ...]

    @property
    def install_path(self) -> str:
        """The installed path with ``/``, the folder variable kept (``%AppFolder%/data/x.dds``)."""
        folder = self.destination.replace("\\\\", "/").replace("\\", "/").rstrip("/")
        return f"{folder}/{self.packed.name}" if folder else self.packed.name


@dataclass(frozen=True)
class SInstaller:
    """An installer's listing: the Setup Factory version, the setup's own files and the files it installs."""

    version: tuple[int, int]  # (major, minor) from the run-time's manifest; (8, 0) when it names none
    setup_files: tuple[SPackedFile, ...]
    files: tuple[SInstallFile, ...]


class _CCursor:
    """Little-endian reads over a file handle that raise ``CSetupFactoryError`` instead of reading short."""

    def __init__(self, handle: BinaryIO) -> None:
        self.m_handle = handle
        position = handle.tell()
        self.m_size_bytes = handle.seek(0, io.SEEK_END)
        handle.seek(position)

    def take(self, count: int) -> bytes:
        self._check(count)
        return self.m_handle.read(count)

    def skip(self, count: int) -> None:
        """Steps over ``count`` bytes without reading them (a packed file can be large)."""
        self._check(count)
        self.m_handle.seek(count, io.SEEK_CUR)

    def _check(self, count: int) -> None:
        if count < 0:
            raise CSetupFactoryError(f"negative length {count}")
        if self.m_handle.tell() + count > self.m_size_bytes:
            raise CSetupFactoryError("the installer is cut short")

    def number(self, layout: str) -> int:
        return struct.unpack(layout, self.take(struct.calcsize(layout)))[0]  # pattern: ok (take checked the length)

    def string(self) -> str:
        """An MFC ``CString``: a byte length, 0xFF widening it to 16 and 0xFFFF to 32 bits, 0xFFFE marking UTF-16."""
        is_wide, length = False, self.number("<B")
        if length == 0xFF:
            length = self.number("<H")
            if length == 0xFFFE:
                is_wide, length = True, self.number("<B")
                if length == 0xFF:
                    length = self.number("<H")
            if length == 0xFFFF:
                length = self.number("<I")
        raw = self.take(2 * length if is_wide else length)
        text = raw.decode("utf-16-le", "replace") if is_wide else raw.decode("cp1252", "replace")
        return text.split("\0", 1)[0]

    def tell(self) -> int:
        return self.m_handle.tell()


def compression_of(head: bytes) -> ESetupCompression:
    """The compression a packed file's first bytes name (docs §Compression)."""
    if head[:2] == b"\x5d\x00":
        return ESetupCompression.LZMA
    if head[:2] == b"\x00\x06":
        raise CSetupFactoryError("PKWARE DCL implode (Setup Factory 7 and older) is not read")
    if head[:1] == b"\x18":
        raise CSetupFactoryError("LZMA2 packed files are not read")
    raise CSetupFactoryError(f"unknown compression {head[:2].hex()}")


def unpack(data: bytes, entry: SPackedFile) -> bytes:
    """A packed file's bytes unpacked and checked against its stated size and CRC-32."""
    if entry.compression is ESetupCompression.LZMA:
        limit = entry.size_bytes + 1 if entry.size_bytes >= 0 else MAX_SCRIPT_BYTES  # a stream may not outgrow its size
        try:
            data = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE).decompress(data, max_length=limit)
        except lzma.LZMAError as error:
            raise CSetupFactoryError(f"{entry.name}: {error}") from error
    if entry.size_bytes >= 0 and len(data) != entry.size_bytes:
        raise CSetupFactoryError(f"{entry.name}: {len(data)} bytes, the installer states {entry.size_bytes}")
    if zlib.crc32(data) != entry.crc32:
        raise CSetupFactoryError(f"{entry.name}: CRC-32 mismatch")
    return data


def extract(handle: BinaryIO, entry: SPackedFile | SInstallFile) -> bytes:
    """One file of an open installer, unpacked and checked."""
    packed = entry.packed if isinstance(entry, SInstallFile) else entry
    handle.seek(packed.offset)
    return unpack(_CCursor(handle).take(packed.packed_size_bytes), packed)


def stub_size(head: bytes) -> int:
    """Where the setup program's PE image ends and the installer's data begins (its last section's end)."""
    try:
        if head[:2] != b"MZ":
            raise CSetupFactoryError("not a Windows program")
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        if head[pe : pe + 4] != b"PE\0\0":
            raise CSetupFactoryError("not a Windows program")
        section_count, optional_bytes = struct.unpack_from("<H12xH", head, pe + 6)
        table = pe + 24 + optional_bytes
        return max(
            (sum(struct.unpack_from("<II", head, table + 40 * i + 16)) for i in range(section_count)),
            default=0,
        )
    except struct.error as error:
        raise CSetupFactoryError("the program header is cut short") from error


def version_of(stub: bytes) -> tuple[int, int]:
    """The Setup Factory version the run-time's manifest states; (8, 0) when it states none (docs §Version)."""
    if b"Setup Factory" not in stub:
        return (8, 0)
    found = _MANIFEST_VERSION.search(stub)
    return (int(found[1]), int(found[2])) if found else (8, 0)


def read(path: Path) -> SInstaller:
    """The listing of a Setup Factory 8/9 installer, reading only its headers and the setup script."""
    with path.open("rb") as handle:
        head = handle.read(1 << 22)
        start = stub_size(head)
        handle.seek(start)
        cursor = _CCursor(handle)
        if cursor.take(len(SIGNATURE)) != SIGNATURE:
            raise CSetupFactoryError("no Setup Factory 8/9 data after the program")
        version = version_of(head[:start])
        setup_files = _read_setup_files(cursor)
        script_entry = next((entry for entry in setup_files if entry.name == SCRIPT_NAME), None)
        if script_entry is None:
            raise CSetupFactoryError(f"the installer carries no {SCRIPT_NAME}")
        script = extract(handle, script_entry)
        payload = setup_files[-1].offset + setup_files[-1].packed_size_bytes
        files = _read_file_list(script, version, script_entry.compression, payload)
        end = files[-1].packed.offset + files[-1].packed.packed_size_bytes if files else payload
        if end > cursor.m_size_bytes:
            raise CSetupFactoryError("the installer is cut short: its payload ends past the file")
    return SInstaller(version=version, setup_files=setup_files, files=files)


def _read_setup_files(cursor: _CCursor) -> tuple[SPackedFile, ...]:
    """The setup's own files after the signature: the setup program, the script engine and the numbered list."""
    cursor.skip(10)
    entries = [_read_blob(cursor, "irsetup.exe", cursor.number("<q"))]
    count = cursor.number("<I")
    if count > MANY_FILES:
        cursor.m_handle.seek(-4, io.SEEK_CUR)
        entries.append(_read_blob(cursor, SCRIPT_ENGINE_NAME, cursor.number("<q")))
        count = cursor.number("<I")
    for _ in range(count):
        name = cursor.take(NAME_FIELD_BYTES).split(b"\0", 1)[0].decode("cp1252", "replace")
        packed_size_bytes, crc32 = cursor.number("<q"), cursor.number("<I")
        cursor.skip(4)
        offset = cursor.tell()
        compression = compression_of(cursor.take(2))
        cursor.skip(packed_size_bytes - 2)
        entries.append(SPackedFile(name, offset, packed_size_bytes, crc32, compression))
    return tuple(entries)


def _read_blob(cursor: _CCursor, name: str, size_bytes: int) -> SPackedFile:
    """A stored file without a CRC (the setup program, its script engine): only its place is kept."""
    offset = cursor.tell()
    cursor.skip(size_bytes)
    return SPackedFile(name, offset, size_bytes, 0, ESetupCompression.STORED, size_bytes)


def _read_file_list(
    script: bytes, version: tuple[int, int], compression: ESetupCompression, payload: int
) -> tuple[SInstallFile, ...]:
    """The script's serialised ``CSetupFileData`` array, each entry placed after the previous one's packed bytes."""
    marker = script.find(FILE_CLASS)
    if marker < 8:
        raise CSetupFactoryError(f"{SCRIPT_NAME} holds no file list")
    count = struct.unpack_from("<H", script, marker - 8)[0]  # pattern: ok (marker >= 8 holds the two bytes)
    if count == 0xFFFF:  # MFC widens the count to 32 bits there, which moves the header (docs §File list)
        raise CSetupFactoryError("a file list of 65,535 entries or more is not read")
    cursor = _CCursor(io.BytesIO(script))
    cursor.m_handle.seek(marker + len(FILE_CLASS) + 5)
    files, offset = [], payload
    for _ in range(count):
        entry = _read_file_entry(cursor, version, compression, offset)
        files.append(entry)
        offset += entry.packed.packed_size_bytes
    return tuple(files)


def _read_file_entry(
    cursor: _CCursor, version: tuple[int, int], compression: ESetupCompression, offset: int
) -> SInstallFile:
    """One ``CSetupFileData`` entry; the skipped fields are flags, file times and texts this reader does not need."""
    source_path, name, *_ = (cursor.string() for _ in range(6))
    cursor.skip(2)
    size_bytes = cursor.number("<q")
    cursor.skip(1 + 4 + 8 + 16 + 8 + 25)
    destination = cursor.string()
    cursor.skip(11 if version >= (9, 3) else 10)
    _skip_strings(cursor, 5)
    cursor.skip(1)
    _skip_strings(cursor, 1)
    cursor.skip(8)
    _skip_strings(cursor, 1)
    cursor.skip(3)
    is_compressed = cursor.number("<B") != 0
    cursor.skip(2 + 10)
    cursor.skip(2 * cursor.number("<H"))
    if version >= (10, 0):
        cursor.skip(2 * cursor.number("<H"))
    _skip_strings(cursor, 1)
    cursor.skip(2)
    _skip_strings(cursor, 2)
    packages = tuple(cursor.string() for _ in range(cursor.number("<H")))
    _skip_strings(cursor, 1)
    packed_size_bytes, crc32 = cursor.number("<q"), cursor.number("<I")
    cursor.skip(8)
    kind = compression if is_compressed else ESetupCompression.STORED
    packed = SPackedFile(name, offset, packed_size_bytes, crc32, kind, size_bytes)
    return SInstallFile(packed=packed, source_path=source_path, destination=destination, packages=packages)


def _skip_strings(cursor: _CCursor, count: int) -> None:
    for _ in range(count):
        cursor.string()
