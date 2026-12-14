"""Where the Toolbox keeps what it builds (``infra/keptplace``): one folder per game, install and build, a
``source.json`` per install, and a stamp that changes with any archive."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from annotoolbox.infra import keptplace, keptstore

KIND = keptstore.SKind("t-place", 1, "install", False, "indexes")


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    return tmp_path / "cache"


def test_an_entry_lies_under_the_game_the_install_and_the_build(tmp_path: Path, cache: Path):
    place = keptplace.place_of("anno117", tmp_path / "game", "0000000000000001")
    entry = place.entry(KIND, "list")
    assert entry == cache / "toolbox" / "anno117" / place.install / "0000000000000001" / "t-place" / "list.kept"
    assert place.install == keptstore.install_id(tmp_path / "game")
    assert place.key("sig", (("language", "en"),), "1.0") == keptstore.SKey(
        "sig", "anno117", place.install, "0000000000000001", (("language", "en"),), "1.0"
    )


def test_a_name_that_is_no_plain_folder_name_is_hashed_and_an_empty_one_is_unknown():
    assert keptplace.folder_name("abc-1.2_x") == "abc-1.2_x"
    assert keptplace.folder_name("") == "unknown"
    for odd in ("..", "a/b", "a b", "x" * 41, "ü"):
        name = keptplace.folder_name(odd)
        assert name != odd and len(name) == 16 and "/" not in name
    assert keptplace.folder_name("a/b") == keptplace.folder_name("a/b")


def test_the_stamp_changes_with_the_size_or_time_of_any_file_and_ignores_a_missing_one(tmp_path: Path):
    a, b = tmp_path / "a.rda", tmp_path / "b.rda"
    a.write_bytes(b"12")
    b.write_bytes(b"3")
    base = keptplace.stamp_of([a, b])
    assert keptplace.stamp_of([b, a]) == base  # the order of the list does not matter
    os.utime(a, ns=(5, 5))
    changed = keptplace.stamp_of([a, b])
    assert changed != base
    b.write_bytes(b"33")
    assert keptplace.stamp_of([a, b]) not in (base, changed)
    assert keptplace.stamp_of([a, tmp_path / "gone.rda"]) == keptplace.stamp_of([a])


def test_the_install_remembers_its_folder_once_and_a_damaged_note_is_no_install(tmp_path: Path):
    place = keptplace.place_of("anno1800", tmp_path / "game", "0000000000000001")
    assert keptplace.source_of(place.install_folder) is None
    keptplace.remember(place)
    note = place.install_folder / keptplace.SOURCE_FILE
    first = note.stat().st_mtime_ns
    keptplace.remember(place)
    assert note.stat().st_mtime_ns == first  # unchanged: not written again
    assert keptplace.source_of(place.install_folder)["folder"] == str((tmp_path / "game").absolute())
    for damaged in (b"", b"[1]", b'{"folder": 5}', b"{not json"):
        note.write_bytes(damaged)
        assert keptplace.source_of(place.install_folder) is None
    keptplace.remember(place)  # a damaged note is written whole again
    assert keptplace.source_of(place.install_folder) is not None


def test_the_build_folders_of_an_install_are_listed(tmp_path: Path):
    place = keptplace.place_of("anno117", tmp_path / "game", "0000000000000001")
    assert keptplace.build_folders(place) == []
    for build in ("0000000000000001", "0000000000000000"):
        keptplace.place_of("anno117", tmp_path / "game", build).entry(KIND).parent.mkdir(parents=True)
    assert [folder.name for folder in keptplace.build_folders(place)] == ["0000000000000000", "0000000000000001"]


def test_the_folders_the_builds_share_are_no_build_folders(tmp_path: Path):
    place = keptplace.place_of("anno117", tmp_path / "game", "0000000000000001")
    for name in ("index", "index117", "ui", "0000000000000001", "ABCDEF0123456789", "000000000000000"):
        (place.install_folder / name).mkdir(parents=True)
    assert [folder.name for folder in keptplace.build_folders(place)] == ["0000000000000001"]
    assert keptplace.is_build_name(keptplace.stamp_of([])) and not keptplace.is_build_name("ui")


def test_the_install_folder_of_an_unset_game_folder_is_the_unknown_one():
    assert keptplace.install_folder_of("anno117", "").name == "unknown"
