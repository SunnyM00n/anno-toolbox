"""RDA archive reader, checked against archives written by a small test writer."""

from __future__ import annotations

import zlib
from pathlib import Path

import pytest
from tests.formats.formatfakes import write_rda

from annotoolbox.formats import rda, rdawrite
from annotoolbox.formats.rda import (
    FLAG_COMPRESSED,
    FLAG_CONTIGUOUS,
    FLAG_ENCRYPTED,
    V2_0,
    V2_2,
    CRdaArchive,
    CRdaError,
)
from annotoolbox.formats.rdathreads import CRdaThreadedWriter

FILES_A = {"data/config/a.xml": b"<A/>" * 100, "data/graphics/x.rdm": bytes(range(256)) * 3 + b"\x01"}
FILES_B = {"data/graphics/b.cfg": b"<m_Config/>", "data/graphics/b.ifo": b"<Info/>\r\n"}


@pytest.mark.parametrize("version", [V2_0, V2_2], ids=["v2.0", "v2.2"])
@pytest.mark.parametrize(
    "flags",
    [0, FLAG_COMPRESSED, FLAG_ENCRYPTED, FLAG_COMPRESSED | FLAG_ENCRYPTED],
    ids=["plain", "zlib", "xor", "zlib+xor"],
)
def test_roundtrip_per_file_blocks(tmp_path: Path, version: rda.SRdaVersion, flags: int):
    p = write_rda(tmp_path / "Data0.rda", [(flags, FILES_A), (flags, FILES_B)], version)
    a = CRdaArchive(p)
    assert a.version is version
    assert sorted(a.entries) == sorted(FILES_A | FILES_B)
    for name, content in (FILES_A | FILES_B).items():
        assert a.read(name) == content
    assert a.entries["data/graphics/x.rdm"].mtime == 1234567890


@pytest.mark.parametrize("version", [V2_0, V2_2], ids=["v2.0", "v2.2"])
def test_roundtrip_contiguous_block(tmp_path: Path, version: rda.SRdaVersion):
    flags = FLAG_CONTIGUOUS | FLAG_COMPRESSED | FLAG_ENCRYPTED
    p = write_rda(tmp_path / "patch1.rda", [(0, FILES_A), (flags, FILES_B)], version)
    a = CRdaArchive(p)
    assert a.entries["data/graphics/b.ifo"].contiguous
    assert a.read("data/graphics/b.ifo") == FILES_B["data/graphics/b.ifo"]
    assert a.read("data/graphics/b.cfg") == FILES_B["data/graphics/b.cfg"]
    assert a.read("data/config/a.xml") == FILES_A["data/config/a.xml"]


def test_later_block_overrides_earlier(tmp_path: Path):
    p = write_rda(tmp_path / "Data0.rda", [(0, {"data/f.txt": b"old"}), (FLAG_COMPRESSED, {"data/f.txt": b"new"})])
    assert CRdaArchive(p).read("data/f.txt") == b"new"


def test_index_cache_is_used_and_invalidated(tmp_path: Path):
    p = write_rda(tmp_path / "Data0.rda", [(FLAG_COMPRESSED | FLAG_ENCRYPTED, FILES_A)])
    cache = tmp_path / "cache"
    a = CRdaArchive(p, cache_dir=cache)
    assert len(a) == 2
    cache_file = cache / "Data0.rda.index.json"
    assert cache_file.is_file()
    # A second reader loads the cached index without parsing.
    b = CRdaArchive(p, cache_dir=cache)
    b._parse_index = lambda: (_ for _ in ()).throw(AssertionError("parsed instead of cached"))  # type: ignore[method-assign]
    assert b.read("data/config/a.xml") == FILES_A["data/config/a.xml"]
    # Rewriting the archive invalidates the cache.
    write_rda(p, [(0, {"data/other.txt": b"x"})])
    c = CRdaArchive(p, cache_dir=cache)
    assert sorted(c.entries) == ["data/other.txt"]


def test_decrypt_matches_reference_vector():
    # First keys of the V2.0 stream, computed from the LCG by hand.
    x = V2_0.seed
    keys = []
    for _ in range(3):
        x = (214013 * x + 2531011) & 0xFFFFFFFF
        keys.append((x >> 16) & 0x7FFF)
    plain = b"\x00\x00" * 3 + b"\x7f"
    enc = rda.decrypt(plain, V2_0.seed)
    assert [int.from_bytes(enc[i : i + 2], "little") for i in (0, 2, 4)] == keys
    assert enc[-1] == 0x7F  # odd trailing byte untouched
    assert rda.decrypt(enc, V2_0.seed) == plain


def test_corrupt_compressed_data_is_an_rda_error():
    with pytest.raises(CRdaError):
        rda._decode(bytes([0x78, 1]) + b"not zlib at all", rda.FLAG_COMPRESSED, V2_0.seed)


def test_a_stream_that_inflates_to_more_than_it_states_is_refused_without_building_it():
    bomb = zlib.compress(bytes(5_000_000), 9)  # 5 MB of zeros in about 5 KB
    with pytest.raises(CRdaError, match="more than the 100 bytes"):
        rda._decode(bomb, FLAG_COMPRESSED, V2_0.seed, 100)
    assert rda._decode(zlib.compress(b"abc"), FLAG_COMPRESSED, V2_0.seed, 3) == b"abc"


def test_a_v11_directory_larger_than_the_file_is_refused_before_it_is_read():
    blob = bytearray(rda.write_v11(FILES_A))
    head = bytearray(rda.decrypt(bytes(blob[: rda.V1_HEADER]), rda.V1_1.seed))
    head[-4:] = (0xFFFFFFFF).to_bytes(4, "little")  # four billion entries
    blob[: rda.V1_HEADER] = rda.decrypt(bytes(head), rda.V1_1.seed)
    with pytest.raises(CRdaError, match="does not fit"):
        len(CRdaArchive.from_bytes(bytes(blob)))


def test_keystream_is_the_same_under_threads():
    from concurrent.futures import ThreadPoolExecutor

    seed = 0x1234567
    sizes = [2 * n for n in range(1, 400, 7)] * 4
    rda._g_keystreams.pop(seed, None)
    want = {n: rda.decrypt(bytes(n), seed) for n in set(sizes)}
    rda._g_keystreams.pop(seed, None)
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda n: rda.decrypt(bytes(n), seed), sizes))
    assert got == [want[n] for n in sizes]


def test_bad_magic(tmp_path: Path):
    p = tmp_path / "Data0.rda"
    p.write_bytes(b"not an archive" * 10)
    with pytest.raises(CRdaError):
        _ = CRdaArchive(p).entries


@pytest.mark.parametrize("writer, version", [(rda.write_v20, V2_0), (rda.write_v22, V2_2)])
def test_written_archives_read_back(tmp_path: Path, writer, version: rda.SRdaVersion):
    files = {
        "data/levels/islands/normal/isle.isd": b"<Width>32</Width>\r\n" * 50,
        "data/loca/eng/txt/credits.txt": b"x",
    }
    path = tmp_path / "out.rda"
    path.write_bytes(writer(files, timestamp=7))
    arc = CRdaArchive(path)
    assert arc.version == version and {e.path: arc.read_entry(e) for e in arc} == files
    flags = {e.flags for e in arc}
    assert flags == ({FLAG_COMPRESSED | FLAG_ENCRYPTED} if version is V2_0 else {FLAG_COMPRESSED})  # as 2070's patch9


def test_a_1701_archive_reads(tmp_path: Path):
    """V1.1: the magic and the directory encrypted, the files zlib-compressed but not encrypted."""
    files = {"data/islands/test.isd": b"heights" * 300, "data/loca/eng/txt/menu.txt": b"x"}
    path = tmp_path / "data0.rda"
    raw = rda.write_v11(files, timestamp=7)
    assert b"Crypted" not in raw[:64] and raw[rda.V1_HEADER + 2 * rda.V1_ENTRY.size :][:2] == b"\x78\x01"
    path.write_bytes(raw)
    arc = CRdaArchive(path)
    assert arc.version is rda.V1_1 and {e.path: arc.read(e.path) for e in arc} == files
    assert {e.flags for e in arc} == {FLAG_COMPRESSED} and {e.mtime for e in arc} == {7}


def test_extraction_leaves_no_temp_file_and_uses_a_name_of_its_own(tmp_path: Path, monkeypatch):
    path = tmp_path / "a.rda"
    path.write_bytes(rda.write_v20({"data/x.txt": b"abc"}))
    moved: list[str] = []
    real = rda.os.replace
    monkeypatch.setattr(rda.os, "replace", lambda s, d: (moved.append(Path(s).name), real(s, d))[1])
    arc = CRdaArchive(path)
    arc.extract("data/x.txt", tmp_path / "out" / "x.txt")
    arc.extract("data/x.txt", tmp_path / "out" / "x.txt")
    assert moved[0] != moved[1] and all(m.endswith(".part") for m in moved)
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["x.txt"]


def _read_all(path: Path) -> dict[str, bytes]:
    arc = CRdaArchive(path)
    return {e.path: arc.read_entry(e) for e in arc}


@pytest.mark.parametrize("flags", [0, FLAG_COMPRESSED])
def test_the_streaming_writer_round_trips_many_blocks(tmp_path: Path, monkeypatch, flags: int):
    monkeypatch.setattr(rdawrite, "BLOCK_MEMBERS", 7)
    files = {f"data/p/{i:03d}.bin": bytes([i]) * (i + 1) for i in range(30)}
    dest = tmp_path / "out" / "a.rda"
    with rda.CRdaWriter(dest, timestamp=5) as w:
        w.add_block(files.items(), flags)
    assert not dest.with_name("a.rda.part").exists()
    arc = CRdaArchive(dest)
    assert arc.version is V2_2 and _read_all(dest) == files
    assert {e.flags for e in arc} == {flags} and {e.mtime for e in arc} == {5}
    assert len({e.offset for e in arc}) == 30  # nothing equal, nothing shared


def test_levels_per_member_and_blocks_of_both_kinds_in_one_archive(tmp_path: Path):
    big = bytes(range(256)) * 64
    dest = tmp_path / "a.rda"
    with rda.CRdaWriter(dest) as w:
        w.add_block([("a/stored.bin", big)], 0)
        w.add_block([("a/x.dds", big), ("a/y.tmc", big)], level=lambda p: 0 if p.endswith(".dds") else 1)
    arc = CRdaArchive(dest)
    assert arc.entries["a/stored.bin"].compressed_size == len(big)
    assert arc.entries["a/x.dds"].compressed_size > len(big)  # zlib level 0: the data and a few bytes of framing
    assert arc.entries["a/y.tmc"].compressed_size < len(big) // 4
    assert _read_all(dest) == {"a/stored.bin": big, "a/x.dds": big, "a/y.tmc": big}


def test_equal_members_share_one_stored_copy_but_not_across_flags_or_levels(tmp_path: Path):
    data = b"same bytes " * 50
    dest = tmp_path / "a.rda"
    with rda.CRdaWriter(dest) as w:
        w.add_block([("s/one.bin", data), ("s/two.bin", data)], 0)
        w.add_block([("z/one.bin", data), ("z/two.bin", data)], FLAG_COMPRESSED, 1)
        w.add_block([("z/three.bin", data)], FLAG_COMPRESSED, 1)  # a later block shares an earlier block's copy
        w.add_block([("z/four.bin", data)], FLAG_COMPRESSED, 0)
    e = CRdaArchive(dest).entries
    assert e["s/one.bin"].offset == e["s/two.bin"].offset
    assert e["z/one.bin"].offset == e["z/two.bin"].offset == e["z/three.bin"].offset
    assert len({e["s/one.bin"].offset, e["z/one.bin"].offset, e["z/four.bin"].offset}) == 3
    assert set(_read_all(dest).values()) == {data}
    assert dest.stat().st_size < 4 * len(data) + 3 * 2000


def test_members_stored_in_two_archives_at_the_same_place_do_not_share_a_copy(tmp_path: Path):
    first = CRdaArchive(write_rda(tmp_path / "one.rda", [(0, {"a.bin": b"first bytes"})]))
    second = CRdaArchive(write_rda(tmp_path / "two.rda", [(0, {"b.bin": b"other bytes"})]))
    assert first.entries["a.bin"].offset == second.entries["b.bin"].offset  # the same place, other archives
    assert first.entries["a.bin"].compressed_size == second.entries["b.bin"].compressed_size
    dest = tmp_path / "out.rda"
    with rda.CRdaWriter(dest) as w:
        w.add_block(
            [
                ("a.bin", rda.SStored(first, first.entries["a.bin"])),
                ("b.bin", rda.SStored(second, second.entries["b.bin"])),
            ],
            0,  # as the two archives' blocks are stored
        )
    assert _read_all(dest) == {"a.bin": b"first bytes", "b.bin": b"other bytes"}


def test_the_streaming_writer_takes_files_and_refuses_what_the_game_would_not_find(tmp_path: Path):
    src = tmp_path / "f.bin"
    src.write_bytes(b"from disk")
    dest = tmp_path / "a.rda"
    with rda.CRdaWriter(dest) as w:
        w.add_block([("ok/f.bin", src)])
    assert _read_all(dest) == {"ok/f.bin": b"from disk"}
    bad = ["Data/x", chr(92).join("ab"), "./a", "/a", " a", "", "a/" + "x" * 260]
    for path in bad:
        with pytest.raises(CRdaError):
            rda.archive_path(path)
    with rda.CRdaWriter(tmp_path / "b.rda") as w:
        with pytest.raises(CRdaError, match="empty"):
            w.add_block([("a/empty", b"")])
        with pytest.raises(CRdaError, match="twice"):
            w.add_block([("a/x", b"1")])
            w.add_block([("a/x", b"2")])
        with pytest.raises(CRdaError, match="flags"):
            w.add_block([("a/y", b"1")], FLAG_CONTIGUOUS)


def _write_with_jobs(dest: Path, sources: list, jobs: int) -> bytes:
    with CRdaThreadedWriter(dest, timestamp=3, jobs=jobs) as w:
        w.add_blocks(
            [
                (sources[:5], FLAG_COMPRESSED, lambda path: 0 if path.endswith(".dds") else 1),
                (sources[5:9], 0, 1),
                (sources[9:], FLAG_COMPRESSED | FLAG_ENCRYPTED, 6),
            ]
        )
    return dest.read_bytes()


def test_members_prepared_in_threads_give_the_same_archive_as_a_serial_write(tmp_path: Path):
    files = tmp_path / "files"
    files.mkdir()
    sources: list = []
    for number in range(14):
        data = bytes([number % 5]) * (3000 + number * 17) + number.to_bytes(2, "little") * 500
        if number % 3 == 0:
            (files / f"f{number}.bin").write_bytes(data)
            sources.append((f"d/f{number}.dds" if number % 2 else f"d/f{number}.bin", files / f"f{number}.bin"))
        else:
            sources.append((f"d/f{number}.bin", data))
    sources.append(("d/twin_a.bin", b"same bytes" * 40))
    sources.append(("d/twin_b.bin", b"same bytes" * 40))  # content shared: one stored copy in either write
    serial = _write_with_jobs(tmp_path / "serial.rda", sources, 1)
    for jobs in (2, 5):
        assert _write_with_jobs(tmp_path / f"jobs{jobs}.rda", sources, jobs) == serial
    assert _read_all(tmp_path / "serial.rda")["d/twin_b.bin"] == b"same bytes" * 40


def test_a_threaded_write_refuses_what_a_serial_write_refuses_and_leaves_no_file(tmp_path: Path):
    sources = [("a/ok.bin", b"fine" * 10), ("a/gone.bin", tmp_path / "missing.bin"), ("A/bad", b"x")]
    for jobs in (1, 3):
        dest = tmp_path / f"w{jobs}.rda"
        with pytest.raises(OSError), CRdaThreadedWriter(dest, jobs=jobs) as w:
            w.add_blocks([(sources[:2], FLAG_COMPRESSED, 1), (sources[2:], FLAG_COMPRESSED, 1)])
        assert not dest.exists() and not list(tmp_path.glob("*.part"))
        with pytest.raises(CRdaError, match="capital"), CRdaThreadedWriter(tmp_path / f"x{jobs}.rda", jobs=jobs) as w:
            w.add_blocks([([("a/ok.bin", b"fine")], 1, 1), ([("A/bad", b"x"), ("a/more.bin", b"y")], 1, 1)])
        assert not list(tmp_path.glob("x*"))


def test_an_empty_member_and_a_path_twice_are_refused_with_threads_as_without(tmp_path: Path):
    for jobs in (1, 4):
        with pytest.raises(CRdaError, match="empty"), CRdaThreadedWriter(tmp_path / "e.rda", jobs=jobs) as w:
            w.add_blocks([([("a/ok.bin", b"fine"), ("a/empty", b"")], FLAG_COMPRESSED, 1)])
        with pytest.raises(CRdaError, match="twice"), CRdaThreadedWriter(tmp_path / "t.rda", jobs=jobs) as w:
            w.add_blocks([([("a/x", b"1")], FLAG_COMPRESSED, 1), ([("a/x", b"2")], FLAG_COMPRESSED, 1)])
        with pytest.raises(CRdaError, match="flags"), CRdaThreadedWriter(tmp_path / "f.rda", jobs=jobs) as w:
            w.add_blocks([([("a/y", b"1")], FLAG_ENCRYPTED << 4, 1)])


def test_a_failed_write_leaves_neither_part_nor_archive(tmp_path: Path):
    dest = tmp_path / "a.rda"
    with pytest.raises(CRdaError):
        with rda.CRdaWriter(dest) as w:
            w.add_block([("A/capital", b"x")])
    assert list(tmp_path.iterdir()) == []


def test_an_archive_without_members_is_readable(tmp_path: Path):
    dest = tmp_path / "a.rda"
    with rda.CRdaWriter(dest):
        pass
    assert len(CRdaArchive(dest)) == 0


def test_the_v20_writer_encrypts_and_reads_back(tmp_path: Path):
    dest = tmp_path / "a.rda"
    with rda.CRdaWriter(dest, V2_0) as w:
        w.add_block([("a/x.bin", b"data " * 40)], FLAG_COMPRESSED | FLAG_ENCRYPTED)
    assert _read_all(dest) == {"a/x.bin": b"data " * 40}


def test_unwritable_or_broken_index_cache_does_not_fail_the_read(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO_OPEN_RDA_INDEX", "0")  # the JSON cache is under test, not the marshalled one
    p = write_rda(tmp_path / "Data0.rda", [(FLAG_COMPRESSED, FILES_A)])
    blocked = tmp_path / "cache"
    blocked.write_text("a file where the cache folder should be")
    assert CRdaArchive(p, cache_dir=blocked).read("data/config/a.xml") == FILES_A["data/config/a.xml"]
    cache = tmp_path / "cache2"
    CRdaArchive(p, cache_dir=cache).entries  # noqa: B018 - writes the cache
    (cache / "Data0.rda.index.json").write_text("[1, 2]")  # valid JSON of another shape
    assert CRdaArchive(p, cache_dir=cache).read("data/config/a.xml") == FILES_A["data/config/a.xml"]


def test_an_archive_cut_inside_its_header_is_one_clear_error():
    for blob in (rda.write_v22(FILES_A), rda.write_v20(FILES_A)):
        version = rda.detect_version(blob)
        with pytest.raises(CRdaError, match="truncated"):
            len(CRdaArchive.from_bytes(blob[: version.first_block_pos + 2]))
    with pytest.raises(CRdaError, match="truncated"):
        len(CRdaArchive.from_bytes(rda.write_v11(FILES_A)[:100]))


def test_a_member_at_a_position_no_file_holds_is_a_rda_error_not_an_overflow():
    archive = CRdaArchive.from_bytes(rda.write_v22(FILES_A))
    entry = rda.SRdaEntry("data/config/a.xml", 0, (1 << 64) - 1, 10, 10, 0)
    with pytest.raises(CRdaError):
        archive.read_entry(entry)
    with pytest.raises(CRdaError):
        archive.stored_bytes(entry)
