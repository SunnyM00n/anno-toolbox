"""The cleanup of what the Toolbox keeps (``infra/keptclean``): old builds, installs that are gone, the known leftovers,
the pictures' cap, and the one-time move out of the workspace (``infra/keptmigrate``)."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from annotoolbox.infra import buildcache, keptclean, keptmigrate, keptplace, keptstore

KIND = keptstore.SKind("t-clean", 1, "install", False, "indexes")
PICTURE = keptstore.register(keptstore.SKind("t-clean-picture", 1, "install", False, "pictures"))


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    return tmp_path / "cache"


def _entry(game_folder: Path, build: str, age_s: float = 0.0, kind=KIND, size: int = 10, game: str = "anno117") -> Path:
    game_folder.mkdir(exist_ok=True)  # an install whose folder is there
    place = keptplace.place_of(game, game_folder, build)
    path = place.entry(kind, f"e{size}")
    keptstore.write(path, kind, place.key("s"), "x" * size)
    keptplace.remember(place)
    stamp = time.time() - age_s
    os.utime(path, (stamp, stamp))
    return path


def test_builds_beyond_the_current_and_one_before_are_offered_and_nothing_else(tmp_path: Path):
    game = tmp_path / "game"
    for build, age in (
        ("0000000000000001", 400),
        ("0000000000000002", 300),
        ("0000000000000003", 200),
        ("0000000000000004", 100),
    ):
        _entry(game, build, age)
    place = keptplace.place_of("anno117", game, "0000000000000004")
    items = keptclean.plan({("anno117", place.install): "0000000000000004"})
    assert sorted(item.path.name for item in items if item.why == "older build") == [
        "0000000000000001",
        "0000000000000002",
    ]
    assert all(item.size_bytes > 0 for item in items)
    assert keptclean.plan({("anno117", place.install): "0000000000000001"}) != items  # the current one is never offered
    assert "0000000000000001" not in {
        item.path.name for item in keptclean.plan({("anno117", place.install): "0000000000000001"})
    }


def test_the_newest_build_is_the_current_one_when_none_is_named(tmp_path: Path):
    for build, age in (("0000000000000001", 300), ("0000000000000002", 200), ("0000000000000003", 100)):
        _entry(tmp_path / "game", build, age)
    assert [item.path.name for item in keptclean.plan() if item.why == "older build"] == ["0000000000000001"]


def test_an_install_whose_folder_is_gone_is_offered_whole_and_one_without_a_note_is_left(tmp_path: Path):
    kept, gone = tmp_path / "kept", tmp_path / "gone"
    kept.mkdir()
    gone.mkdir()
    _entry(kept, "0000000000000001")
    _entry(gone, "0000000000000001")
    _entry(tmp_path / "unnoted", "0000000000000001")
    keptplace.place_of("anno117", tmp_path / "unnoted", "0000000000000001").install_folder.joinpath(
        keptplace.SOURCE_FILE
    ).unlink()
    gone.rmdir()
    items = [item for item in keptclean.plan() if item.why == "install gone"]
    assert [item.path.name for item in items] == [keptplace.place_of("anno117", gone, "0000000000000001").install]


def test_removing_deletes_what_it_was_given_and_only_inside_the_cache_and_the_workspace(tmp_path: Path, cache: Path):
    outside = tmp_path / "precious"
    outside.mkdir()
    (outside / "x.txt").write_text("keep")
    inside = cache / "toolbox" / "anno117" / "i" / "old"
    inside.mkdir(parents=True)
    (inside / "f.kept").write_bytes(b"1234")
    done = keptclean.remove(
        [keptclean.SUnused(outside, 4, "old copy"), keptclean.SUnused(inside, 4, "older build")], tmp_path / "ws"
    )
    assert (done.count, done.freed_bytes, done.busy) == (1, 4, ())
    assert not inside.exists() and (outside / "x.txt").read_text() == "keep"
    assert keptclean.remove([keptclean.SUnused(cache.parent / "x", 0, "old copy")]).count == 0  # not below the cache


def test_a_folder_that_is_in_use_is_named_kept_and_deleted_at_the_next_start(tmp_path: Path, cache: Path, monkeypatch):
    held = cache / "toolbox" / "anno117" / "i" / "old"
    held.mkdir(parents=True)
    (held / "f.kept").write_bytes(b"1")
    real = keptclean.shutil.rmtree

    def refuse(path, *args, **kwargs):
        raise PermissionError(5, "in use")

    monkeypatch.setattr(keptclean.shutil, "rmtree", refuse)
    done = keptclean.remove([keptclean.SUnused(held, 1, "older build")])
    assert done.count == 0 and done.busy == (str(held),) and held.exists()
    monkeypatch.setattr(keptclean.shutil, "rmtree", real)
    retried = keptclean.retry_pending()
    assert retried.count == 1 and not held.exists()
    assert not (cache / "toolbox" / buildcache.PENDING_FILE).exists()
    assert keptclean.retry_pending().count == 0  # nothing left to do


def test_the_known_leftovers_are_offered_with_their_sizes_and_the_users_own_files_are_not(tmp_path: Path, cache: Path):
    (cache / "lists").mkdir(parents=True)
    (cache / "lists" / "anno117-index-1.pkl").write_bytes(b"x" * 100)
    (cache / "lists" / "readme.txt").write_text("not a list")
    tiny, big = cache / "maindata-0123456789", cache / "maindata-abcdef0123"
    for folder, size in ((tiny, 50), (big, keptclean.TEST_FOLDER_MAX_BYTES + 1)):
        (folder / "index").mkdir(parents=True)
        (folder / "index" / "a.json").write_bytes(b"x" * size)
        os.utime(folder / "index" / "a.json", (1, 1))
    busy = cache / "maindata-1111111111"
    (busy / "index").mkdir(parents=True)
    (busy / "index" / "a.json").write_bytes(b"x")  # written just now: a run may be filling it
    workspace = tmp_path / "ws"
    ui = workspace / "game-index" / "anno117" / "ui"
    ui.mkdir(parents=True)
    for name in ("ui-index.json", "ui-users.json", "field-names.json"):
        (ui / name).write_bytes(b"{}")
    (workspace / "game-index" / "anno117" / "index117").mkdir()
    (workspace / "game-index" / "anno117" / "index117" / "a.json").write_bytes(b"12")
    (workspace / "asset-cache" / "files").mkdir(parents=True)
    (workspace / "asset-cache" / "files" / "c.xml").write_bytes(b"123")
    (workspace / "asset-cache" / "sounds").mkdir()
    (workspace / "asset-cache" / "sounds" / "s.wav").write_bytes(b"4")
    found = {item.path: (item.why, item.size_bytes) for item in keptclean.leftovers(workspace)}
    assert found[cache / "lists" / "anno117-index-1.pkl"] == ("old lists", 100)
    assert found[tiny] == ("small source folder", 50) and big not in found and busy not in found
    assert found[ui / "ui-index.json"][0] == "old copy" and ui / "field-names.json" not in found  # the user's own
    assert found[workspace / "game-index" / "anno117" / "index117"] == ("old copy", 2)
    assert found[workspace / "asset-cache" / "files"] == ("old copy", 3)
    assert workspace / "asset-cache" / "sounds" not in found and cache / "lists" / "readme.txt" not in found
    assert not any(path.name == "field-names.json" for path in found)
    assert keptclean.leftovers(None) and all(workspace not in item.path.parents for item in keptclean.leftovers(None))


def test_the_pictures_cap_drops_the_least_recently_used_first(tmp_path: Path):
    game = tmp_path / "game"
    old = _entry(game, "0000000000000001", 300, PICTURE, 40)
    middle = _entry(game, "0000000000000001", 200, PICTURE, 41)
    new = _entry(game, "0000000000000001", 100, PICTURE, 42)
    index = _entry(game, "0000000000000001", 400, KIND, 43)  # an index is never counted
    thumbs = keptplace.place_of("anno117", game, "0000000000000001").install_folder / "ui" / "thumbs" / "t.kept"
    thumbs.parent.mkdir(parents=True)
    thumbs.write_bytes(b"y" * 50)
    os.utime(thumbs, (time.time() - 500,) * 2)
    total = sum(size for _used, size, _path in keptclean.picture_files())
    assert total == sum(path.stat().st_size for path in (old, middle, new, thumbs))
    done = keptclean.prune_pictures(total - old.stat().st_size - thumbs.stat().st_size + 1)
    assert not thumbs.exists() and not old.exists() and middle.exists() and new.exists() and index.exists()
    assert done.count == 2 and keptclean.prune_pictures(10**9).count == 0


def test_a_picture_that_is_read_is_renewed_at_most_once_an_hour(tmp_path: Path):
    path = tmp_path / "p.kept"
    path.write_bytes(b"1")
    os.utime(path, (time.time() - 7200,) * 2)
    keptclean.touch(path)
    assert time.time() - path.stat().st_mtime < 60
    fresh = path.stat().st_mtime_ns
    keptclean.touch(path)
    assert path.stat().st_mtime_ns == fresh
    keptclean.touch(tmp_path / "gone.kept")  # a missing file is no failure


# The move out of the workspace


def test_the_workspaces_index_sets_and_thumbnails_move_once_and_the_users_own_file_stays(tmp_path: Path):
    old, new = tmp_path / "ws" / "game-index" / "anno117", tmp_path / "new"
    for name in ("index117", "ui/thumbs"):
        (old / name).mkdir(parents=True)
        (old / name / "a.json").write_text("{}")
    (old / "ui" / "field-names.json").write_text("{}")
    assert keptmigrate.migrate_game(old, new) == ["index117", "ui/thumbs"]
    assert (new / "index117" / "a.json").is_file() and (new / "ui" / "thumbs" / "a.json").is_file()
    assert (old / "ui" / "field-names.json").is_file() and not (old / "index117").exists()
    assert keptmigrate.is_migrated(new)
    (old / "index117").mkdir()
    assert keptmigrate.migrate_game(old, new) == []  # once per install


def test_a_folder_the_new_place_has_already_is_not_overwritten(tmp_path: Path):
    old, new = tmp_path / "old", tmp_path / "new"
    (old / "index").mkdir(parents=True)
    (old / "index" / "a.json").write_text("old")
    (new / "index").mkdir(parents=True)
    (new / "index" / "a.json").write_text("new")
    assert keptmigrate.migrate_game(old, new) == []
    assert (new / "index" / "a.json").read_text() == "new" and (old / "index" / "a.json").read_text() == "old"


def test_nothing_to_move_still_marks_the_install(tmp_path: Path):
    assert keptmigrate.migrate_game(tmp_path / "none", tmp_path / "new") == []
    assert keptmigrate.is_migrated(tmp_path / "new")
    assert buildcache.read_kept(tmp_path / "new" / keptmigrate.MARKER, {}) == {}


# What the audit of 2026-12-14 found


B1, B2, B3 = "0000000000000001", "0000000000000002", "0000000000000003"


def _shared_folders(game: Path) -> list[Path]:
    """The folders every build of an install shares, beside its builds (``keptplace``: where it lies)."""
    folder = keptplace.place_of("anno117", game, B1).install_folder
    made = [folder / "ui" / "thumbs" / "a.kept", folder / "index117" / "x.json", folder / "index" / "y" / "z.json"]
    for path in made:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"live")
    return [folder / "ui", folder / "index117", folder / "index"]


def test_the_folders_every_build_shares_are_no_builds_and_are_never_offered(tmp_path: Path):
    game = tmp_path / "game"
    for build, age in ((B1, 300), (B2, 200), (B3, 100)):
        _entry(game, build, age)
    shared = _shared_folders(game)
    place = keptplace.place_of("anno117", game, B3)
    assert sorted(seen.build for seen in keptclean.scan_builds()) == [B1, B2, B3]
    assert [folder.name for folder in keptplace.build_folders(place)] == [B1, B2, B3]
    items = keptclean.plan({("anno117", place.install): B3})
    assert [item.path.name for item in items] == [B1]  # the oldest build only: ui, index117 and index stay
    done = keptclean.remove(items)
    assert done.count == 1 and all(folder.exists() for folder in shared)
    assert keptclean.plan({("anno117", place.install): B3}) == []


def test_an_install_on_a_drive_that_is_not_there_is_not_gone(tmp_path: Path, monkeypatch):
    unplugged = tmp_path / "unplugged"
    unplugged.mkdir()
    _entry(unplugged, B1)
    unplugged.rmdir()
    assert [path.name for path in keptclean.gone_installs()] != []  # its folder is missing and its drive is there
    monkeypatch.setattr(keptclean, "_is_reachable", lambda folder: False)
    assert keptclean.gone_installs() == []  # the drive or share is not there: nothing is known of the install
    assert keptclean.plan() == []


def test_a_drive_that_is_not_there_is_not_reachable():
    assert keptclean._is_reachable(Path("relative/folder"))
    if os.name == "nt":
        missing = next(letter for letter in "ZYXWVUTSRQ" if not Path(f"{letter}:\\").exists())
        assert not keptclean._is_reachable(Path(f"{missing}:\\games\\anno"))
        assert keptclean._is_reachable(Path(Path.cwd().anchor) / "games")


def test_removing_touches_only_the_workspaces_known_folders_and_never_follows_a_link_out(tmp_path: Path, cache: Path):
    workspace = tmp_path / "ws"
    mine = [
        workspace / "game-index" / "anno117" / "index",
        workspace / "asset-cache" / "files",
        workspace / "editor-cache",
    ]
    precious = [workspace / "island-edits" / "a.json", workspace / "project.json", workspace / "game-index" / "x.keep"]
    for path in [*mine[:2], *precious[:2]]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("data")
    mine[2].mkdir(parents=True)
    (mine[2] / "m.png").write_text("data")
    precious[2].write_text("keep")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep")
    link = cache / "toolbox" / "anno117" / "i" / "link"
    link.parent.mkdir(parents=True)
    if os.name == "nt":
        import subprocess

        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], check=True, capture_output=True)
    else:
        link.symlink_to(outside, target_is_directory=True)
    items = [keptclean.SUnused(path, 4, "old copy") for path in [*mine, *precious[:2], link]]
    done = keptclean.remove(items, workspace)
    assert done.count == 3 and not any(path.exists() for path in mine)  # the editor cache itself goes too
    assert all(path.exists() for path in precious[:2]) and (outside / "keep.txt").read_text() == "keep"
    assert keptclean.remove([keptclean.SUnused(precious[2], 4, "old copy")], workspace).count == 1  # game-index/*


def test_the_old_png_and_json_thumbnails_are_offered_and_the_new_entries_are_not(tmp_path: Path, cache: Path):
    place = keptplace.place_of("anno117", tmp_path / "game", B1)
    thumbs = place.install_folder / "ui" / "thumbs"
    thumbs.mkdir(parents=True)
    for name in ("a.png", "a.json", "b.kept"):
        (thumbs / name).write_bytes(b"12345")
    workspace = tmp_path / "ws"
    old = workspace / "game-index" / "anno117" / "ui" / "thumbs"
    old.mkdir(parents=True)
    (old / "c.png").write_bytes(b"123")
    (old / "d.kept").write_bytes(b"1")  # a game without a folder keeps its live thumbnails here
    found = {item.path: item.why for item in keptclean.leftovers(workspace)}
    assert found[thumbs / "a.png"] == found[thumbs / "a.json"] == found[old / "c.png"] == "old copy"
    assert thumbs / "b.kept" not in found and old / "d.kept" not in found and old not in found


def test_a_failed_copy_leaves_no_half_folder_and_no_marker_and_the_next_start_tries_again(tmp_path: Path, monkeypatch):
    old, new = tmp_path / "old", tmp_path / "new"
    (old / "index117").mkdir(parents=True)
    (old / "index117" / "a.json").write_text("{}")
    real_copy = keptmigrate.shutil.copytree

    def torn(source, target, *args, **kwargs):
        Path(target).mkdir(parents=True)
        (Path(target) / "half.json").write_text("{")
        raise OSError("disk full")

    monkeypatch.setattr(keptmigrate.os, "rename", lambda *args: (_ for _ in ()).throw(OSError("another volume")))
    monkeypatch.setattr(keptmigrate.shutil, "copytree", torn)
    assert keptmigrate.migrate_game(old, new) == []
    assert (old / "index117" / "a.json").is_file() and not (new / "index117").exists()
    assert not (new / "index117.tmp").exists() and not keptmigrate.is_migrated(new)
    monkeypatch.setattr(keptmigrate.shutil, "copytree", real_copy)
    assert keptmigrate.migrate_game(old, new) == [
        "index117"
    ]  # across volumes: a copy, then the rename, then the source goes
    assert (new / "index117" / "a.json").is_file() and not (old / "index117").exists()
    assert not (new / "index117.tmp").exists() and keptmigrate.is_migrated(new)
