"""An archive's index kept between starts (``formats.rdakept``): the entries read back equal the parsed ones, a rewritten
or touched archive is a new entry, a damaged entry is a miss, the verify switch raises on a difference, and with the
switch at 0 nothing is kept."""

from __future__ import annotations

import marshal
import os
from pathlib import Path

import pytest
from tests.formats.formatfakes import write_rda

from annotoolbox.formats import rda, rdakept
from annotoolbox.formats.rda import FLAG_COMPRESSED, FLAG_CONTIGUOUS, FLAG_ENCRYPTED, V2_0, V2_2, CRdaArchive
from annotoolbox.infra import buildcache

FILES = {"data/config/a.xml": b"<A/>" * 50, "data/graphics/x.rdm": bytes(range(256))}
BLOCKS = [(FLAG_COMPRESSED | FLAG_ENCRYPTED, FILES), (FLAG_CONTIGUOUS | FLAG_COMPRESSED, {"data/b.cfg": b"<c/>"})]


def _parse_forbidden(archive: CRdaArchive) -> None:
    archive._parse_index = lambda: (_ for _ in ()).throw(AssertionError("parsed instead of kept"))  # type: ignore[method-assign]


@pytest.mark.parametrize("version", [V2_0, V2_2], ids=["v2.0", "v2.2"])
def test_a_kept_index_equals_the_parsed_one_and_is_not_parsed_again(tmp_path: Path, monkeypatch, version):
    path = write_rda(tmp_path / "data0.rda", BLOCKS, version)
    first = CRdaArchive(path)
    parsed = dict(first.entries)  # parsed, kept
    second = CRdaArchive(path)
    _parse_forbidden(second)
    assert second.entries == parsed and second.deleted == first.deleted
    assert second.read("data/b.cfg") == b"<c/>" and second.entries["data/b.cfg"].contiguous


def test_the_index_is_kept_unless_the_switch_is_zero(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(rdakept.ENV, raising=False)
    assert rdakept.is_on()
    monkeypatch.setenv(rdakept.ENV, "0")
    assert not rdakept.is_on()
    path = write_rda(tmp_path / "data0.rda", BLOCKS)
    assert len(CRdaArchive(path)) == 3
    assert not (buildcache.root() / rdakept.NAMESPACE).exists()


def test_a_rewritten_or_touched_archive_is_a_new_entry(tmp_path: Path):
    path = write_rda(tmp_path / "data0.rda", BLOCKS)
    assert len(CRdaArchive(path)) == 3
    write_rda(path, [(0, {"data/other.txt": b"x"})])
    assert sorted(CRdaArchive(path).entries) == ["data/other.txt"]
    stamp = path.stat()
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 5_000_000_000))
    again = CRdaArchive(path)
    assert sorted(again.entries) == ["data/other.txt"]


def test_a_damaged_or_foreign_entry_is_a_miss(tmp_path: Path):
    path = write_rda(tmp_path / "data0.rda", BLOCKS)
    key = rdakept.key_of(path, rda.INDEX_CACHE_VERSION)
    assert key is not None
    for blob in (
        b"",
        b"not marshal",
        b"\xfa\xfa\xfa",
        marshal.dumps(5),
        marshal.dumps(([("x",)], [])),
    ):
        buildcache.put(rdakept.NAMESPACE, key, blob)
        assert len(CRdaArchive(path)) == 3


def test_a_machine_without_a_home_folder_parses_the_index_and_keeps_nothing(tmp_path: Path, monkeypatch):
    def no_home():
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.delenv(buildcache.CACHE_ENV_VAR, raising=False)
    monkeypatch.setattr(buildcache, "cache_dir", no_home)
    path = write_rda(tmp_path / "data0.rda", BLOCKS)
    assert len(CRdaArchive(path)) == 3


def test_a_missing_archive_has_no_key(tmp_path: Path):
    assert rdakept.key_of(tmp_path / "gone.rda", 3) is None
    assert rdakept.load(tmp_path / "gone.rda", 3) is None


def test_verify_raises_where_the_kept_index_differs(tmp_path: Path, monkeypatch):
    path = write_rda(tmp_path / "data0.rda", BLOCKS)
    archive = CRdaArchive(path)
    rows = [tuple(getattr(entry, name) for name in rda.SRdaEntry.__slots__) for entry in archive.entries.values()]
    rows[0] = (*rows[0][:4], rows[0][4] + 1, *rows[0][5:])  # a size that is not the archive's
    rdakept.save(path, rda.INDEX_CACHE_VERSION, rows, [])
    assert len(CRdaArchive(path).entries) == 3  # trusted without the verify switch
    monkeypatch.setenv("ANNO_OPEN_VERIFY", "1")
    with pytest.raises(ValueError, match="differs"):
        _ = CRdaArchive(path).entries
