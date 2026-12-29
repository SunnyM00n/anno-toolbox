"""The viewer's session logic without a window: the folder index, the file facts, Back's history and what is
remembered in the settings."""

from __future__ import annotations

from types import SimpleNamespace

from tests.sound.soundfakes import tree_of

from annotoolbox.infra.i18n import tr
from annotoolbox.viewer import viewsession


def test_the_index_is_built_with_the_tree_and_a_loose_folder_names_its_game():
    tree = tree_of({"data/a/b.cfg": b"x", "data/c.txt": b"y"})
    found, index = viewsession.with_index(tree, "anno1800")
    assert found is tree and tree.m_game == "anno1800" and index["data/"] == ({"a"}, ["c.txt"])


def test_the_facts_of_a_file_name_its_path_origin_and_size():
    tree = tree_of({"data/a.txt": b"hello"})
    rows = dict(viewsession.file_facts(tree, "data/a.txt"))
    assert rows[tr("common.path")] == "data/a.txt" and "5" in rows[tr("viewer.size")]


def test_the_facts_of_a_file_no_reader_takes_say_why():
    rows = viewsession.failed_facts("data/a.dds", ValueError("cut short"))
    assert rows[0][1] == "data/a.dds" and rows[1][1] == "ValueError: cut short"


def test_the_history_keeps_the_newest_files_and_goes_back_one_at_a_time():
    history: list[str] = []
    for number in range(viewsession.HISTORY + 5):
        history = viewsession.pushed_history(history, f"f{number}", f"f{number + 1}")
    assert len(history) == viewsession.HISTORY and history[-1] == f"f{viewsession.HISTORY + 4}"
    assert viewsession.pushed_history(["a"], "b", "b") == ["a"]  # the same file again: nothing added
    assert viewsession.pushed_history(["a"], "", "b") == ["a"]  # nothing shown yet
    path, rest = viewsession.popped_history(["a", "b"])
    assert (path, rest) == ("b", ["a"]) and viewsession.popped_history([]) == ("", [])


def test_the_game_and_the_file_shown_last_are_remembered_in_the_settings():
    settings = SimpleNamespace(apps={})
    viewsession.remember_game(settings, "anno117")
    viewsession.remember_file(settings, "data/a.cfg")
    assert settings.apps[viewsession.APP] == {"game": "anno117", "file": "data/a.cfg"}


def _kept_tree(files: dict[str, bytes], stamp: str = "s1"):
    tree = tree_of(files)
    tree.m_game, tree.m_stamp = "anno117", stamp
    return tree


def test_the_folder_index_is_kept_for_its_build_and_made_again_when_the_paths_change(tmp_path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    made = []
    real = viewsession.folder_index
    monkeypatch.setattr(viewsession, "folder_index", lambda paths: made.append(1) or real(paths))
    files = {"data/a/b.cfg": b"x", "data/c.txt": b"y"}
    first = viewsession.with_index(_kept_tree(files))[1]
    again = viewsession.with_index(_kept_tree(files))[1]
    assert again == first and again["data/"] == ({"a"}, ["c.txt"]) and len(made) == 1  # the second open read it back
    viewsession.with_index(_kept_tree({**files, "data/d.txt": b"z"}))  # a mod laid over it: other paths, same stamp
    assert len(made) == 2


def test_a_tree_without_a_stamp_is_indexed_each_time_and_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    tree = tree_of({"data/a.txt": b"x"})
    assert viewsession.with_index(tree)[1]["data/"] == (set(), ["a.txt"])
    assert not (tmp_path / "cache").exists() or not list((tmp_path / "cache").rglob("*.kept"))


def test_a_damaged_or_older_entry_is_dropped_and_the_index_made_again(tmp_path, monkeypatch):
    from annotoolbox.infra import keptstore
    from annotoolbox.sources import gameplace

    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    tree = _kept_tree({"data/a.txt": b"x"})
    keys = []
    real = viewsession.keptservice.fetch
    monkeypatch.setattr(
        viewsession.keptservice,
        "fetch",
        lambda path, kind, key, build: keys.append(key) or real(path, kind, key, build),
    )
    viewsession.with_index(tree)
    path = gameplace.place_of_tree(tree).entry(viewsession.FOLDER_KIND)
    assert path.is_file()
    older = keptstore.SKind("viewer-folder-index", 0, "install", False, "indexes", is_pickled=True)
    keptstore.write(path, older, keys[0], {"data/": "an index of an older shape"})  # a number the code no longer reads
    assert keptstore.read(path, viewsession.FOLDER_KIND, keys[0]) is None
    assert viewsession.with_index(tree)[1]["data/"] == (set(), ["a.txt"])
    assert keptstore.read(path, viewsession.FOLDER_KIND, keys[0]) is not None  # made again under today's number
    path.write_bytes(path.read_bytes()[:-9])  # cut short
    assert viewsession.with_index(tree)[1]["data/"] == (set(), ["a.txt"])


def test_a_kept_value_of_another_shape_is_no_folder_index():
    assert viewsession._is_folder_index(viewsession.folder_index(["a/b.txt"]))
    assert not viewsession._is_folder_index({"data/": "wrong shape"}) and not viewsession._is_folder_index([])
