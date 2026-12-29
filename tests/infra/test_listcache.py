"""The lists kept between starts (``infra/listcache``): loaded while the signature of the inputs stands, rebuilt when a
file is added, removed or changed, and a damaged file is a rebuild, never trusted."""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

import pytest
from tests.formats.formatfakes import write_rda

from annotoolbox.formats import rda
from annotoolbox.infra import buildcache, keptplace, keptstore, listcache
from annotoolbox.sources import anno117
from annotoolbox.sources.overlay import CSourceTree

KIND = keptstore.SKind("t", 1, "install", False, "indexes")


def key(signature: str) -> keptstore.SKey:
    return keptstore.SKey(signature)


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    return tmp_path / "cache"


def test_a_list_is_built_once_while_its_signature_stands(tmp_path: Path):
    source = tmp_path / "a.bin"
    source.write_bytes(b"1234")
    built = []

    def build():
        built.append(1)
        return {"names": ["x", "y"]}

    sig = key(listcache.files_signature([source], "v1"))
    assert listcache.cached(KIND, "scope", sig, build) == {"names": ["x", "y"]}
    assert listcache.cached(KIND, "scope", sig, build) == {"names": ["x", "y"]}
    assert len(built) == 1


def test_a_changed_size_or_time_or_a_new_or_removed_file_changes_the_signature(tmp_path: Path):
    a, b = tmp_path / "a.bin", tmp_path / "b.bin"
    a.write_bytes(b"1234")
    base = listcache.files_signature([a], "v")
    assert listcache.files_signature([a], "v") == base
    assert listcache.files_signature([a], "w") != base  # what else the list depends on
    os.utime(a, ns=(1, 1))
    touched = listcache.files_signature([a], "v")
    assert touched != base
    a.write_bytes(b"12345")
    os.utime(a, ns=(1, 1))
    assert listcache.files_signature([a], "v") not in (base, touched)
    b.write_bytes(b"x")
    two = listcache.files_signature([a, b], "v")
    assert two != listcache.files_signature([a], "v")
    b.unlink()
    assert listcache.files_signature([a, b], "v") != two  # a file that went away counts


def test_a_folder_signature_sees_a_new_file_in_a_subfolder(tmp_path: Path):
    (tmp_path / "mod" / "data").mkdir(parents=True)
    (tmp_path / "mod" / "data" / "a.xml").write_text("1")
    before = listcache.folder_signature(tmp_path / "mod")
    assert listcache.folder_signature(tmp_path / "mod") == before
    (tmp_path / "mod" / "data" / "b.xml").write_text("2")
    assert listcache.folder_signature(tmp_path / "mod") != before
    assert listcache.folder_signature(tmp_path / "mod", suffixes=(".png",)) != before


def test_a_damaged_file_is_rebuilt(cache: Path):
    sig = key("v")
    listcache.store(KIND, "scope", sig, [1, 2, 3])
    (stored,) = (cache / listcache.LISTS_DIR).glob("t-*.pkl")
    for damaged in (b"", b"not a list file", stored.read_bytes()[:40]):
        stored.write_bytes(damaged)
        assert listcache.load(KIND, "scope", sig) is None
    assert listcache.cached(KIND, "scope", sig, lambda: [4]) == [4]
    assert listcache.load(KIND, "scope", sig) == [4]


def test_another_signature_is_a_miss_and_the_new_list_replaces_the_old(cache: Path):
    listcache.store(KIND, "scope", key("one"), [1])
    assert listcache.load(KIND, "scope", key("two")) is None
    listcache.store(KIND, "scope", key("two"), [2])
    assert listcache.load(KIND, "scope", key("two")) == [2]
    assert len(list((cache / listcache.LISTS_DIR).glob("t-*.pkl"))) == 1


def test_a_bypassed_cache_neither_reads_nor_writes(cache: Path, monkeypatch):
    listcache.store(KIND, "scope", key("one"), [1])
    monkeypatch.setenv("ANNO2070_NO_CACHE", "1")
    assert listcache.load(KIND, "scope", key("one")) is None
    listcache.store(KIND, "other", key("one"), [2])
    monkeypatch.delenv("ANNO2070_NO_CACHE")
    assert listcache.load(KIND, "other", key("one")) is None and listcache.load(KIND, "scope", key("one")) == [1]


def test_clearing_the_lists_group_removes_them(cache: Path):
    listcache.store(KIND, "scope", key("one"), [1])
    assert buildcache.folder_sizes()["lists"][0] == 1
    buildcache.clear(["lists"])
    assert listcache.load(KIND, "scope", key("one")) is None


def test_clearing_the_toolbox_group_removes_what_a_game_build_kept(cache: Path, tmp_path: Path):
    place = keptplace.place_of("anno117", tmp_path / "game", "b1")
    full = keptstore.SKey("sig", "anno117", place.install, "b1")
    listcache.store(KIND, "scope", full, [1])
    assert buildcache.folder_sizes()["toolbox"][0] == 1
    assert (cache / "lists").exists() is False  # a key with a place is not kept in the folder of lists
    buildcache.clear(["toolbox"])
    assert listcache.load(KIND, "scope", full) is None


# The 117 install


@pytest.fixture
def install(tmp_path: Path) -> Path:
    maindata = tmp_path / "maindata"
    maindata.mkdir()
    write_rda(maindata / "config.rda", [(0, {"data/a.txt": b"config", "data/b.txt": b"config"})])
    write_rda(maindata / "zz_patchfiles_200.rda", [(0, {"data/A.txt": b"patch", "data/c.txt": b"patch"})])
    return tmp_path


@pytest.fixture
def parsed(monkeypatch) -> list[str]:
    """The archives whose index was parsed from the file (not read from a kept list: the archive's own kept index is
    off, so that the 117 list under test is the only one)."""
    monkeypatch.setenv("ANNO_OPEN_RDA_INDEX", "0")
    found: list[str] = []
    original = rda.CRdaArchive._parse_index

    def spy(self):
        found.append(self.m_path.name)
        return original(self)

    monkeypatch.setattr(rda.CRdaArchive, "_parse_index", spy)
    return found


def test_the_117_list_is_kept_and_no_archive_is_opened_the_second_time(install: Path, parsed: list[str]):
    first = anno117.CAnno117Files(install)
    assert sorted(set(parsed)) == ["config.rda", "zz_patchfiles_200.rda"]
    parsed.clear()
    second = anno117.CAnno117Files(install)
    assert parsed == []
    assert second.iter_paths("data/") == first.iter_paths("data/")
    assert second.archive_of("data/a.txt") == "zz_patchfiles_200.rda"
    assert second.read("data/a.txt") == b"patch" and second.read("data/b.txt") == b"config"
    assert second.holders("data/a.txt") == ["config.rda", "zz_patchfiles_200.rda"]
    assert second.deleted() == first.deleted() == []


def test_a_new_changed_or_removed_117_archive_makes_the_list_again(install: Path, parsed: list[str]):
    anno117.CAnno117Files(install)
    maindata = install / "maindata"
    write_rda(maindata / "zz_patchfiles_300.rda", [(0, {"data/new.txt": b"new"})])
    parsed.clear()
    files = anno117.CAnno117Files(install)
    assert parsed and files.exists("data/new.txt")
    anno117.CAnno117Files(install)
    parsed.clear()
    assert anno117.CAnno117Files(install).exists("data/new.txt") and parsed == []
    os.utime(maindata / "zz_patchfiles_300.rda", ns=(5, 5))  # a changed time is a change
    anno117.CAnno117Files(install)
    assert parsed
    (maindata / "zz_patchfiles_300.rda").unlink()
    parsed.clear()
    assert not anno117.CAnno117Files(install).exists("data/new.txt")


def test_the_117_list_lies_in_the_place_of_its_game_install_and_build(install: Path, cache: Path):
    files = anno117.CAnno117Files(install)
    place = keptplace.place_of("anno117", install, files._m_key.build)
    assert place.build == keptplace.stamp_of(
        file for file in [*(install / "maindata").glob("*.rda"), *(install / "maindata").glob("*.db")]
    )
    assert place.entry(anno117.INDEX_KIND, buildcache.digest(files._m_scope)[:16]).is_file()
    assert place.entry(anno117.INDEX_KIND, buildcache.digest(files._m_scope)[:16]).is_relative_to(cache / "toolbox")
    assert keptplace.source_of(place.install_folder) == {
        "game": "anno117",
        "install": place.install,
        "folder": str(install.absolute()),
    }
    assert not (cache / listcache.LISTS_DIR).exists()


def test_a_damaged_117_list_is_made_again(install: Path, cache: Path, parsed: list[str]):
    anno117.CAnno117Files(install)
    for stored in (cache / "toolbox").glob("**/anno117-index/*.kept"):
        stored.write_bytes(stored.read_bytes()[:30])
    parsed.clear()
    files = anno117.CAnno117Files(install)
    assert parsed and files.read("data/c.txt") == b"patch"


def test_a_raised_format_number_makes_the_117_list_again(install: Path, parsed: list[str], monkeypatch):
    anno117.CAnno117Files(install)
    parsed.clear()
    monkeypatch.setattr(anno117, "INDEX_KIND", replace(anno117.INDEX_KIND, format=anno117.INDEX_KIND.format + 1))
    assert anno117.CAnno117Files(install).exists("data/c.txt") and parsed


def test_the_lists_do_not_depend_on_a_hash_of_the_code(install: Path, source_root: Path, monkeypatch):
    def hashed(*modules):
        raise AssertionError(f"the code was hashed: {modules}")

    monkeypatch.setattr(buildcache, "code_version", hashed)
    assert anno117.CAnno117Files(install).holders("data/c.txt") == ["zz_patchfiles_200.rda"]
    assert len(CSourceTree(source_root))


def test_a_stored_117_list_of_another_shape_is_made_again(install: Path, parsed: list[str]):
    files = anno117.CAnno117Files(install)
    listcache.store(anno117.INDEX_KIND, files._m_scope, files._m_key, {"index": 5})
    parsed.clear()
    assert anno117.CAnno117Files(install).read("data/c.txt") == b"patch" and parsed
    parsed.clear()
    assert anno117.CAnno117Files(install).exists("data/c.txt") and parsed == []


# The 2070 overlay


def test_the_overlay_list_follows_its_archives_and_folders(source_root: Path):
    first = CSourceTree(source_root)
    again = CSourceTree(source_root)
    assert again._m_index == first._m_index
    assert sorted(again.iter_paths()) == sorted(first.iter_paths())
    folders = [a for a in first.m_archives if a.rda is None]
    assert folders
    new = folders[0].path / "data" / "added_after_listing.txt"
    new.parent.mkdir(parents=True, exist_ok=True)
    new.write_text("x")
    changed = CSourceTree(source_root)
    assert changed.exists("data/added_after_listing.txt") and not first.exists("data/added_after_listing.txt")
    new.unlink()
    assert not CSourceTree(source_root).exists("data/added_after_listing.txt")


def test_a_damaged_overlay_list_is_made_again(source_root: Path, cache: Path):
    first = CSourceTree(source_root)
    for stored in (cache / listcache.LISTS_DIR).glob("overlay-index-*.pkl"):
        stored.write_bytes(b"torn")
    assert CSourceTree(source_root)._m_index == first._m_index
