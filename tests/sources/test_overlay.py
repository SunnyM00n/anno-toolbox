import os
from pathlib import Path

import pytest
from tests.formats.formatfakes import write_rda

from annotoolbox.formats import rda
from annotoolbox.formats.rda import FLAG_COMPRESSED, FLAG_CONTIGUOUS, FLAG_ENCRYPTED
from annotoolbox.sources import overlay
from annotoolbox.sources.overlay import CSourceTree, classify_archive, files_directly_in, normalize


def test_classify_archive_ranks():
    # InitFileSystem's order: data, language, patch1..8, exedata, add-on, add-on language, patch9
    order = ["Data0", "data5", "eng3", "patch1", "patch8", "exedata", "addon1", "addon_ger1", "patch9"]
    ranks = [classify_archive(n)[0] for n in order]
    assert ranks == sorted(ranks) and len(set(ranks)) == len(ranks)
    assert classify_archive("eng3") == (203, "eng")
    assert classify_archive("addon_ger1") == (601, "ger")
    assert classify_archive("notes") is None


def test_normalize():
    assert normalize("data\\Graphics\\X.CFG") == "data/graphics/x.cfg"
    assert normalize("./data/a") == "data/a"
    assert normalize("/data/a") == "data/a"


def test_normalize_doubled_slashes_and_case():
    assert normalize("data/maps//X.psd") == "data/maps/x.psd"
    assert normalize("//Data/A.cfg", should_lower=False) == "Data/A.cfg"


def test_normalize_studio_paths():
    studio = "D:\\Projects\\anno8\\game\\data\\Graphics\\X.cfg"
    assert normalize(studio, should_cut_studio_path=True) == "data/graphics/x.cfg"
    assert normalize(studio, should_cut_studio_path=True, should_lower=False) == "data/Graphics/X.cfg"
    assert normalize(studio) == "d:/projects/anno8/game/data/graphics/x.cfg"


def test_the_tools_folders_follow_localappdata_or_the_xdg_folders_and_the_cache_lives_in_them(
    tmp_path: Path, monkeypatch
):
    from annotoolbox import paths
    from annotoolbox.infra.buildcache import cache_base

    monkeypatch.delenv("ANNO2070_CACHE", raising=False)
    monkeypatch.delenv("ANNO_LOCAL_DATA_DIR", raising=False)  # the tests set it; this test follows the variables
    app = "anno-toolbox"
    if paths.os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        assert paths.local_data_dir() == paths.config_dir() == tmp_path / app
        assert cache_base() == paths.cache_dir() == tmp_path / app / "cache"
        monkeypatch.delenv("LOCALAPPDATA")
        monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: tmp_path))
        assert paths.local_data_dir() == tmp_path / "AppData/Local" / app
        return
    for variable, folder in (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"), ("XDG_CACHE_HOME", "cache")):
        monkeypatch.setenv(variable, str(tmp_path / folder))
    assert paths.local_data_dir() == tmp_path / "data" / app
    assert paths.config_dir() == tmp_path / "config" / app
    assert cache_base() == paths.cache_dir() == tmp_path / "cache" / app
    for variable in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        monkeypatch.setenv(variable, "relative/path")  # the spec ignores a relative one
    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: tmp_path))
    assert paths.local_data_dir() == tmp_path / ".local/share" / app
    assert paths.config_dir() == tmp_path / ".config" / app
    assert paths.cache_dir() == tmp_path / ".cache" / app


def test_an_absolute_local_data_dir_variable_names_the_data_folder_itself(tmp_path: Path, monkeypatch):
    from annotoolbox import paths

    monkeypatch.setenv("ANNO_LOCAL_DATA_DIR", str(tmp_path / "profile"))
    assert paths.local_data_dir() == tmp_path / "profile"
    monkeypatch.setenv("ANNO_LOCAL_DATA_DIR", "relative/profile")  # a relative one is ignored
    assert paths.local_data_dir() != Path("relative/profile")


def test_the_documents_folder_on_linux_comes_from_the_user_dirs_file(tmp_path: Path, monkeypatch):
    from annotoolbox import paths

    if paths.os.name == "nt":
        pytest.skip("Windows asks the shell for its Documents folder")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: tmp_path / "home"))
    assert paths.documents_dir() == tmp_path / "home" / "Documents"
    (tmp_path / "user-dirs.dirs").write_text('# x\nXDG_DOCUMENTS_DIR="$HOME/Dokumente"\n', encoding="utf-8")
    assert paths.documents_dir() == tmp_path / "home" / "Dokumente"


def test_patch_overrides_base(source_root: Path):
    tree = CSourceTree(source_root)
    assert tree.read_text("data/graphics/marker.txt") == "patch1"
    assert tree.archive_of("data/graphics/marker.txt") == "patch1"
    assert [n for n, _ in tree.candidates("data/graphics/marker.txt")] == ["Data2", "patch1"]


def test_candidates_find_a_path_written_in_any_case_in_a_folder_or_an_archive(tmp_path: Path):
    from tests.formats.formatfakes import write_rda

    (tmp_path / "Data0" / "Data" / "Maps").mkdir(parents=True)
    (tmp_path / "Data0" / "Data" / "Maps" / "Foo.DDS").write_bytes(b"folder")
    write_rda(tmp_path / "patch1.rda", [(0, {"Data/Maps/Foo.dds": b"packed", "data/other.txt": b"x"})])
    tree = CSourceTree(tmp_path, cache_dir=tmp_path / "cache")
    found = tree.candidates("data/maps/foo.dds")
    assert [name for name, _ in found] == ["Data0", "patch1"]
    assert (
        found[0][1].lower().endswith("foo.dds")
        and Path(found[0][1]).is_file()
        and found[1][1] == "patch1.rda!Data/Maps/Foo.dds"
    )
    assert tree.candidates("data/maps/foo.dds") == found  # the archive's table is made once
    assert tree.candidates("maps/none.dds") == []


def test_two_threads_asking_for_an_archives_keys_make_the_table_once(source_root: Path):
    import threading
    import time
    from types import SimpleNamespace

    entries = [SimpleNamespace(path="Data/A.rdm"), SimpleNamespace(path="Data/B.rdm")]
    passes = []

    class SlowArchive:
        def __iter__(self):
            passes.append(1)
            time.sleep(0.05)  # long enough for the second thread to ask while the first still reads
            return iter(entries)

    archive = SimpleNamespace(cache_id="slow", rda=SlowArchive())
    tree = CSourceTree(source_root)
    tables = []
    threads = [threading.Thread(target=lambda: tables.append(tree._rda_keys(archive))) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(passes) == 1 and all(table is tables[0] for table in tables)
    assert tables[0] == {"data/a.rdm": "Data/A.rdm", "data/b.rdm": "Data/B.rdm"}


def test_language_filter(source_root: Path):
    eng = CSourceTree(source_root, language="eng")
    assert "ger0" not in [a.name for a in eng.m_archives]
    assert "eng0" in [a.name for a in eng.m_archives]
    ger = CSourceTree(source_root, language="ger")
    assert "ger0" in [a.name for a in ger.m_archives]
    assert "eng0" not in [a.name for a in ger.m_archives]


def test_ignored_folders(source_root: Path):
    tree = CSourceTree(source_root)
    assert tree.m_ignored_folders == ["notes"]
    assert not tree.exists("readme.txt")


def test_resolve_texture_variants(source_root: Path):
    tree = CSourceTree(source_root)
    hit = tree.resolve_texture("data\\graphics\\buildings\\bakery\\maps\\bakery_diff.png")
    assert hit is not None and hit.name == "bakery_diff_0.dds"
    assert tree.resolve_texture("data/graphics/buildings/bakery/maps/missing.png") is None


def test_glob_and_iter(source_root: Path):
    tree = CSourceTree(source_root)
    assert tree.glob("data/config/dlc_*/assets.xml") == []
    assert tree.glob("addondata/config/balancing/*_assets.xml") == ["addondata/config/balancing/addon_01_assets.xml"]
    assert list(tree.iter_paths("data/graphics/buildings", suffix=".rdm")) == [
        "data/graphics/buildings/bakery/rdm/bakery_lod0.rdm"
    ]


def test_iter_paths_gives_the_sorted_keys_of_a_prefix_and_sorts_the_index_once(source_root: Path, monkeypatch):
    sorts: list[int] = []

    def counting(items):
        sorts.append(1)
        return sorted(items)

    tree = CSourceTree(source_root)
    keys = sorted(tree._m_index)
    monkeypatch.setattr(overlay, "sorted", counting, raising=False)
    prefixes = ["", "data/", "data/graphics/buildings", "addondata/", keys[0], keys[-1], "\\Data\\", "zz", "0"]
    for prefix in prefixes:
        start = normalize(prefix)
        assert list(tree.iter_paths(prefix)) == [key for key in keys if key.startswith(start)], prefix
        assert list(tree.iter_paths(prefix, suffix=".RDM")) == [
            key for key in keys if key.startswith(start) and key.endswith(".rdm")
        ]
    assert len(sorts) == 1


def test_files_directly_in_skips_subfolders_and_sorts_by_name():
    class FakeFolderTree:
        def iter_paths(self, prefix, suffix=None):
            return [prefix + "b.isd", prefix + "a.isd", prefix + "sub/c.isd"]

    got = files_directly_in(FakeFolderTree(), "data/x/", ".isd")
    assert list(got) == ["a", "b"] and got["a"] == "data/x/a.isd"


def test_an_archive_path_that_leaves_the_cache_is_not_extracted(tmp_path: Path, monkeypatch):
    from annotoolbox.formats import rda, rdawrite

    rda_path = tmp_path / "data0.rda"
    monkeypatch.setattr(
        rdawrite, "archive_path", lambda path: path
    )  # the writer refuses such a path: build the hostile file
    rda_path.write_bytes(rda.write_v22({"data/ok.txt": b"x", "../../escape.txt": b"y"}))
    tree = CSourceTree.from_archives([rda_path], tmp_path / "cache")
    assert tree.resolve("data/ok.txt").read_bytes() == b"x"
    with pytest.raises(ValueError, match="leaves the cache"):
        tree.resolve("../../escape.txt")
    assert not (tmp_path / "escape.txt").exists()


# The tree over .rda files


@pytest.fixture
def rda_root(tmp_path: Path) -> Path:
    root = tmp_path / "maindata"
    root.mkdir()
    write_rda(
        root / "Data0.rda",
        [
            (
                FLAG_COMPRESSED | FLAG_ENCRYPTED,
                {"data/graphics/marker.txt": b"data0", "data/graphics/m/maps/t_diff_0.dds": b"DDS "},
            )
        ],
    )
    write_rda(
        root / "patch1.rda",
        [
            (
                FLAG_CONTIGUOUS | FLAG_COMPRESSED | FLAG_ENCRYPTED,
                {"data/graphics/marker.txt": b"patch1", "data/graphics/m/m.cfg": b"<m_Config/>"},
            )
        ],
    )
    write_rda(root / "eng0.rda", [(0, {"data/loca/eng/txt/guids.txt": b"\xff\xfe" + "1=One\n".encode("utf-16-le")})])
    write_rda(root / "ger0.rda", [(0, {"data/loca/ger/txt/guids.txt": b"\xff\xfe" + "1=Eins\n".encode("utf-16-le")})])
    write_rda(root / "checksums.rda", [(0, {"checksums.txt": b"x"})])
    (root / "extracted_patch2").mkdir()
    return root


def test_source_tree_reads_rda_archives(rda_root: Path, tmp_path: Path):
    cache = tmp_path / "cache"
    tree = CSourceTree(rda_root, cache_dir=cache)
    assert [a.name for a in tree.m_archives] == ["Data0", "eng0", "patch1"]  # 2070 mounts languages before patches
    assert all(a.kind == "rda" for a in tree.m_archives)
    assert tree.m_ignored_folders == ["checksums.rda", "extracted_patch2"]
    assert len(tree) == 4  # marker.txt is counted once
    assert tree.read_text("data/graphics/marker.txt") == "patch1"
    assert tree.archive_of("data/graphics/marker.txt") == "patch1"
    assert tree.locate("data/graphics/marker.txt") == "patch1.rda!data/graphics/marker.txt"
    assert [n for n, _ in tree.candidates("data/graphics/marker.txt")] == ["Data0", "patch1"]
    assert tree.texture_key("data\\graphics\\m\\maps\\t_diff.png") == "data/graphics/m/maps/t_diff_0.dds"
    assert not (cache / "files").exists()  # nothing extracted so far

    p = tree.resolve("data/graphics/m/m.cfg")
    assert p is not None and p.read_bytes() == b"<m_Config/>"
    assert p.is_relative_to(cache / "files" / "patch1")
    assert tree.resolve("data/graphics/m/m.cfg") == p  # cached, not re-extracted
    t = tree.resolve_texture("data/graphics/m/maps/t_diff.png")
    assert t is not None and t.name == "t_diff_0.dds"
    assert tree.resolve("nope.txt") is None


def test_a_held_extracted_file_is_waited_for_and_said_once(rda_root: Path, tmp_path: Path, monkeypatch):
    tree = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    real_open, refusals = Path.open, {"left": 2}

    def held_open(self, *args, **kwargs):  # a scanner holds the freshly written file for two tries
        if self.name == "m.cfg" and refusals["left"]:
            refusals["left"] -= 1
            raise PermissionError(13, "held by another process", str(self))
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", held_open)
    monkeypatch.setattr(overlay, "HELD_WAIT_S", 0.0)
    overlay.reset_held()
    with pytest.warns(RuntimeWarning, match="held by another process") as said:
        path = tree.resolve("data/graphics/m/m.cfg")
        refusals["left"] = 1
        assert tree.resolve("data/graphics/m/m.cfg") == path  # the kept file, held once more: waited for, not said
    assert len(said) == 1 and not refusals["left"] and path.read_bytes() == b"<m_Config/>"
    refusals["left"] = overlay.HELD_TRIES  # held for good: the error after the last try
    with pytest.raises(PermissionError):
        tree.resolve("data/graphics/m/m.cfg")


def test_a_kept_file_from_an_earlier_run_is_not_opened_to_check_it(rda_root: Path, tmp_path: Path, monkeypatch):
    tree = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    path = tree.resolve("data/graphics/m/m.cfg")
    real_open, opened = Path.open, []

    def counting_open(self, *args, **kwargs):
        opened.append(self.name)
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", counting_open)
    assert tree.resolve("data/graphics/m/m.cfg") == path and "m.cfg" in opened  # just written: a scanner may hold it
    opened.clear()
    monkeypatch.setattr(overlay, "HELD_YOUNG_S", -1.0)  # every kept file is old now
    assert tree.resolve("data/graphics/m/m.cfg") == path and "m.cfg" not in opened


def test_trees_over_one_install_share_each_archive_object_and_an_edited_archive_is_another(
    rda_root: Path, tmp_path: Path, monkeypatch
):
    first = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    second = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    rdas = {a.name: a.rda for a in first.m_archives if a.rda is not None}
    assert rdas and all(a.rda is rdas[a.name] for a in second.m_archives if a.rda is not None)  # one index load each
    other = CSourceTree(rda_root, cache_dir=tmp_path / "other")
    assert all(a.rda is not rdas[a.name] for a in other.m_archives if a.rda is not None)  # its own index folder
    name = next(iter(rdas))
    path = rdas[name].m_path
    then = path.stat().st_mtime_ns + 5_000_000_000
    os.utime(path, ns=(then, then))  # replaced by an update
    third = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    assert next(a.rda for a in third.m_archives if a.name == name) is not rdas[name]
    monkeypatch.setattr(overlay, "ARCHIVES_KEPT", 1)
    overlay.shared_archive(path, tmp_path / "cache" / "index")
    assert len(overlay._g_archives) == 1  # the oldest go first


def test_an_extraction_never_replaces_a_copy_another_process_made(rda_root: Path, tmp_path: Path, monkeypatch):
    tree = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    dest = tmp_path / "cache" / "files" / "patch1" / "data" / "graphics" / "m" / "m.cfg"
    archive = next(archive for archive in tree.m_archives if archive.name == "patch1")
    real_read, theirs = archive.rda.read, {}

    def racing_read(stored: str) -> bytes:  # another worker writes its copy while this one reads the archive
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"<m_Config/>")
        theirs["file"] = dest.stat().st_ino
        return real_read(stored)

    monkeypatch.setattr(archive.rda, "read", racing_read)
    assert tree.resolve("data/graphics/m/m.cfg") == dest
    assert dest.stat().st_ino == theirs["file"] and [p.name for p in dest.parent.iterdir()] == ["m.cfg"]


def test_source_tree_accepts_install_root(rda_root: Path, tmp_path: Path):
    tree = CSourceTree(rda_root.parent, cache_dir=tmp_path / "cache")
    assert tree.m_root == rda_root
    assert tree.exists("data/graphics/marker.txt")


def test_source_tree_mixes_folders_and_archives(rda_root: Path, tmp_path: Path):
    (rda_root / "patch2" / "data" / "graphics").mkdir(parents=True)
    (rda_root / "patch2" / "data" / "graphics" / "marker.txt").write_text("patch2")
    tree = CSourceTree(rda_root, cache_dir=tmp_path / "cache")
    assert [(a.name, a.kind) for a in tree.m_archives] == [
        ("Data0", "rda"),
        ("eng0", "rda"),
        ("patch1", "rda"),
        ("patch2", "folder"),
    ]
    assert tree.read_text("data/graphics/marker.txt") == "patch2"
    assert tree.locate("data/graphics/marker.txt") == str(rda_root / "patch2" / "data" / "graphics" / "marker.txt")


def test_same_named_archives_in_two_folders_keep_their_own_cache_files(tmp_path: Path):
    """1404 ships data0..5 in maindata and in addon: equal names, equal sizes, different contents."""
    base, addon = tmp_path / "maindata", tmp_path / "addon"
    base.mkdir()
    addon.mkdir()
    a = rda.write_v20({"data/x.txt": b"BASE", "data/y.txt": b"only here"})
    b = rda.write_v20({"data/x.txt": b"ADDN"})  # the same size as the base game's file
    (base / "data0.rda").write_bytes(a)
    (addon / "data0.rda").write_bytes(b)
    cache = tmp_path / "cache"
    tree = CSourceTree.from_archives([base / "data0.rda", addon / "data0.rda"], cache_dir=cache)
    assert len({x.cache_id for x in tree.m_archives}) == 2
    assert tree.resolve("data/x.txt").read_bytes() == b"ADDN"  # the later archive wins
    assert tree.resolve("data/y.txt").read_bytes() == b"only here"
    assert len(list((cache / "index").rglob("*.index.json"))) == 2  # one index each, not one overwritten
    again = CSourceTree.from_archives([base / "data0.rda", addon / "data0.rda"], cache_dir=cache)
    assert again.resolve("data/x.txt").read_bytes() == b"ADDN"
    assert again.resolve("data/y.txt").read_bytes() == b"only here"


def test_an_extracted_file_older_than_its_archive_is_extracted_again(tmp_path: Path):
    import os

    root = tmp_path / "game"
    root.mkdir()
    path = root / "patch1.rda"
    path.write_bytes(rda.write_v20({"data/x.txt": b"1111"}))
    tree = CSourceTree(root, cache_dir=tmp_path / "cache")
    got = tree.resolve("data/x.txt")
    assert got.read_bytes() == b"1111"
    got.write_bytes(b"2222")  # stale content of the same size, as a replaced archive would leave
    os.utime(got, (1, 1))
    assert tree.resolve("data/x.txt").read_bytes() == b"1111"


def _install_with_packs(tmp_path: Path, *names: str) -> Path:
    for name in names:
        (tmp_path / name / "data").mkdir(parents=True)
        (tmp_path / name / "data" / f"{name}.txt").write_text(name, encoding="utf-8")
    return tmp_path


def test_an_install_with_one_other_language_pack_uses_that_pack(tmp_path: Path):
    root = _install_with_packs(tmp_path, "data0", "ger0")
    assert overlay.installed_languages(root) == ["ger"]
    with pytest.warns(RuntimeWarning, match="only the 'ger' language pack"):  # the switch is said, not silent
        assert overlay.language_for(root, "eng") == "ger"  # --lang is the default "eng": the install's only pack
    assert overlay.language_for(root, "ger") == "ger"


def test_an_install_with_several_other_packs_and_none_asked_for_stops_and_names_them(tmp_path: Path):
    root = _install_with_packs(tmp_path, "data0", "ger0", "fra0", "addon_ger0")
    with pytest.raises(overlay.CLanguageError, match="no language pack 'eng'.*fra, ger"):
        overlay.language_for(root, "eng")
    assert overlay.language_for(root, "fra") == "fra"  # the one asked for is used


def test_an_install_without_any_language_pack_keeps_the_language_asked_for(tmp_path: Path):
    assert overlay.language_for(_install_with_packs(tmp_path, "data0"), "eng") == "eng"
    assert overlay.language_for(tmp_path / "no such install", "eng") == "eng"
