"""Setup Factory installers: a synthetic package listed and unpacked, and every damaged form refused."""

from __future__ import annotations

import io
import struct
from pathlib import Path

import pytest
from tests.formats.formatfakes import SFakeInstallFile, setup_factory_installer

from annotoolbox.formats import setupfactory
from annotoolbox.formats.setupfactory import CSetupFactoryError, ESetupCompression

FILES = [
    SFakeInstallFile("%AppFolder%\\\\data\\\\graphics", "a_diff_0.dds", b"texture " * 50, packages=("eisblau",)),
    SFakeInstallFile("%AppFolder%\\maindata", "patch8.rda", b"archive", packages=("mod",), is_compressed=False),
    SFakeInstallFile("%AppFolder%", "readme.txt", b"", source_path="D:\\" + "x" * 300),
]


def _write(tmp_path: Path, data: bytes) -> Path:
    path = tmp_path / "setup.exe"
    path.write_bytes(data)
    return path


def _extract_all(path: Path, installer: setupfactory.SInstaller) -> list[bytes]:
    with path.open("rb") as handle:
        return [setupfactory.extract(handle, entry) for entry in installer.files]


@pytest.mark.parametrize("version", [(9, 1), (9, 3), (10, 0)])
def test_lists_and_extracts_every_file(tmp_path, version):
    path = _write(tmp_path, setup_factory_installer(FILES, version=version))
    installer = setupfactory.read(path)
    assert installer.version == version
    assert [entry.name for entry in installer.setup_files] == ["irsetup.exe", "irsetup.dat"]
    assert [entry.install_path for entry in installer.files] == [
        "%AppFolder%/data/graphics/a_diff_0.dds",
        "%AppFolder%/maindata/patch8.rda",
        "%AppFolder%/readme.txt",
    ]
    assert [entry.packages for entry in installer.files] == [("eisblau",), ("mod",), ()]
    assert [entry.packed.compression for entry in installer.files] == [
        ESetupCompression.LZMA,
        ESetupCompression.STORED,
        ESetupCompression.LZMA,
    ]
    assert installer.files[2].source_path == "D:\\" + "x" * 300
    assert _extract_all(path, installer) == [file.data for file in FILES]


def test_reads_the_script_dll_and_wide_strings(tmp_path):
    files = [
        SFakeInstallFile("%AppFolder%", "b.cfg", b"<m_Config/>", source_path="C:\\mod\\\u00e9t\u00e9", is_wide=True)
    ]
    path = _write(tmp_path, setup_factory_installer(files, lua_size_bytes=1500))
    installer = setupfactory.read(path)
    assert [entry.name for entry in installer.setup_files] == [
        "irsetup.exe",
        setupfactory.SCRIPT_ENGINE_NAME,
        "irsetup.dat",
    ]
    assert installer.setup_files[1].packed_size_bytes == 1500
    assert installer.files[0].source_path == "C:\\mod\\\u00e9t\u00e9"
    assert _extract_all(path, installer) == [b"<m_Config/>"]


def test_a_manifest_without_a_version_reads_as_eight():
    assert setupfactory.version_of(b"no manifest here") == (8, 0)
    assert setupfactory.version_of(b"Setup Factory Run-time without an identity") == (8, 0)


def test_a_damaged_payload_fails_its_crc(tmp_path):
    data = bytearray(setup_factory_installer(FILES))
    data[-1] ^= 0xFF  # the last file is LZMA-packed, so its stream or its CRC breaks
    path = _write(tmp_path, bytes(data))
    installer = setupfactory.read(path)
    with path.open("rb") as handle, pytest.raises(CSetupFactoryError):
        setupfactory.extract(handle, installer.files[2])


def test_a_stream_that_outgrows_its_stated_size_is_cut_short():
    import lzma

    big = lzma.compress(bytes(1 << 20), format=lzma.FORMAT_ALONE)
    entry = setupfactory.SPackedFile("x", 0, len(big), 0, ESetupCompression.LZMA, 10)
    with pytest.raises(CSetupFactoryError, match="11 bytes, the installer states 10"):  # not the whole megabyte
        setupfactory.unpack(big, entry)


def test_a_stored_file_with_a_wrong_crc_is_refused(tmp_path):
    data = bytearray(setup_factory_installer(FILES))
    path = _write(tmp_path, bytes(data))
    stored = setupfactory.read(path).files[1]
    data[stored.packed.offset] ^= 0xFF
    path.write_bytes(bytes(data))
    with path.open("rb") as handle, pytest.raises(CSetupFactoryError, match="CRC"):
        setupfactory.extract(handle, stored)


@pytest.mark.parametrize(
    "damage",
    [
        lambda data: b"",
        lambda data: b"ZM" + data[2:],
        lambda data: data[:0x40] + b"XX" + data[0x42:],
        lambda data: data[: setupfactory.stub_size(data)] + bytes(16) + data[setupfactory.stub_size(data) + 16 :],
        lambda data: data[: setupfactory.stub_size(data) + 60],
        lambda data: data[: len(data) // 2],
    ],
    ids=["empty", "no-mz", "no-pe", "no-signature", "cut-in-header", "cut-in-script"],
)
def test_damaged_installers_raise_the_readers_error(tmp_path, damage):
    path = _write(tmp_path, damage(setup_factory_installer(FILES)))
    with pytest.raises(CSetupFactoryError):
        setupfactory.read(path)


def test_older_and_unknown_compressions_are_named():
    with pytest.raises(CSetupFactoryError, match="PKWARE"):
        setupfactory.compression_of(b"\x00\x06")
    with pytest.raises(CSetupFactoryError, match="LZMA2"):
        setupfactory.compression_of(b"\x18\x00")
    with pytest.raises(CSetupFactoryError, match="unknown"):
        setupfactory.compression_of(b"PK")


def test_a_script_without_a_file_list_is_refused():
    with pytest.raises(CSetupFactoryError, match="no file list"):
        setupfactory._read_file_list(b"\0" * 64, (9, 1), ESetupCompression.LZMA, 0)


def test_a_file_list_with_a_widened_count_is_refused():
    script = bytes(8) + struct.pack("<H", 0xFFFF) + bytes(6) + setupfactory.FILE_CLASS
    with pytest.raises(CSetupFactoryError, match="65,535"):
        setupfactory._read_file_list(script, (9, 1), ESetupCompression.LZMA, 0)


def test_a_skip_past_the_end_is_refused():
    cursor = setupfactory._CCursor(io.BytesIO(b"abc"))
    with pytest.raises(CSetupFactoryError, match="cut short"):
        cursor.skip(4)
    with pytest.raises(CSetupFactoryError, match="negative"):
        cursor.take(-1)
