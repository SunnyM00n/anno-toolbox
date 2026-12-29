"""A user name or folder with letters outside ASCII (``Jürgen``, ``日本``): the main reads and writes follow the paths."""

import json
import shutil
from pathlib import Path

import pytest

from annotoolbox.infra import buildcache
from annotoolbox.mod import modlint
from annotoolbox.modloader import loadlog, mods
from annotoolbox.sources.overlay import CSourceTree

HOME = "Jürgen Müller 日本 ß"


@pytest.fixture
def home(tmp_path: Path) -> Path:
    folder = tmp_path / HOME
    try:
        folder.mkdir()
    except OSError:
        pytest.skip("this file system takes no such names")
    return folder


def test_the_install_is_read_and_its_archive_names_come_back_through_a_non_ascii_path(home, source_root):
    install = home / "Anno 2070 ä"
    shutil.copytree(source_root, install)
    tree = CSourceTree(install, cache_dir=home / "cache ö")
    assert tree.read_text("data/graphics/marker.txt") == "patch1"
    assert tree.archive_of("data/graphics/marker.txt") == "patch1"


def test_the_work_folder_keeps_and_reads_back_a_record(home):
    record = home / "work ü" / "shader-stage" / "record.json"
    buildcache.write_kept(record, {"format": 1, "fingerprint": "ä", "outputs": ["ö.fxo"]})
    assert buildcache.read_kept(record, {"format": 1, "fingerprint": "ä"}) == {
        "format": 1,
        "fingerprint": "ä",
        "outputs": ["ö.fxo"],
    }
    assert buildcache.read_kept(record, {"format": 2}) is None


def test_the_cache_folder_stores_and_returns_a_tree(home, monkeypatch):
    monkeypatch.setenv(buildcache.CACHE_ENV_VAR, str(home / "cache ä"))
    blob = home / "größe.txt"
    blob.write_text("inhalt", encoding="utf-8")
    sha = buildcache.file_digest(blob)
    buildcache.put_tree("unicode", "key ö", {"ä/ü.txt": (sha, blob)})
    found = buildcache.get_tree("unicode", "key ö")
    assert found is not None and Path(found["ä/ü.txt"][1]).read_text(encoding="utf-8") == "inhalt"


def test_a_mod_in_a_non_ascii_mods_folder_is_read_linted_and_matched_with_the_loader_log(home):
    mods_dir = home / "mods ä"
    mod = mods_dir / "Mod Ünï"
    mod.mkdir(parents=True)
    (mod / "modinfo.json").write_text(json.dumps({"ModID": "uni", "Version": "1.0"}), encoding="utf-8")
    (mod / "data").mkdir()
    (mod / "data" / "text ß.txt").write_text("x", encoding="utf-8")
    info, _ = mods.read_mod(mod)
    assert info is not None and info.m_mod_id == "uni"
    assert modlint.lint_mod(mod, folders=[mods_dir]) is not None
    (mods_dir / loadlog.LOG_FILE).write_text(
        '[2026-12-24 10:00:00.000] [Info] Load "Üni" uni@1.0 (from "' + str(mod) + '")\n'
        "[2026-12-24 10:00:01.000] [Warn] No matching node for /Ä\n"
        "[2026-12-24 10:00:02.000] [Info] Patching completed in 1.0 s\n",
        encoding="utf-8",
    )
    log = loadlog.read_log(mods_dir)
    assert log is not None and log.run_of("uni").problems and log.run_of("uni").folder == str(mod)
