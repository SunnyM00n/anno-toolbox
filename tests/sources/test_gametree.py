"""``sources.gametree``: a folder of loose files as a game's tree, a mod folder laid over it, where a file comes from."""

from __future__ import annotations

import pytest
from tests.ddsfiles import rgba8_dds
from tests.formats.formatfakes import write_packed_mod, write_rda

from annotoolbox.sources import gametree


def _files(root, files: dict[str, bytes]):
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return root


def test_a_loose_folder_reads_by_lower_case_keys_and_says_where_a_file_is(tmp_path):
    tree = gametree.loose_tree(_files(tmp_path / "game", {"Data/A.cfg": b"a", "data/b/c.dds": b"c"}), "game")
    assert tree.m_paths == ["data/a.cfg", "data/b/c.dds"]
    assert tree.read("DATA\\A.cfg") == b"a" and tree.origin("data/a.cfg") == "game"
    assert tree.under("data/b/") == ["data/b/c.dds"] and tree.origin("nope") is None
    with pytest.raises(FileNotFoundError):
        tree.read("data/nope")


def test_a_mod_folder_over_the_game_wins_and_adds(tmp_path):
    game = gametree.loose_tree(_files(tmp_path / "game", {"data/a.cfg": b"game", "data/b.cfg": b"b"}), "game")
    both = game.over(_files(tmp_path / "mod", {"data/a.cfg": b"mod", "data/new.cfg": b"n"}), "my mod")
    assert both.read("data/a.cfg") == b"mod" and both.origin("data/a.cfg") == "my mod"
    assert both.read("data/b.cfg") == b"b" and both.origin("data/b.cfg") == "game"
    assert both.m_paths == ["data/a.cfg", "data/b.cfg", "data/new.cfg"]


def test_a_game_folder_without_its_archives_is_read_as_loose_files(tmp_path):
    tree = gametree.open_game("anno117", _files(tmp_path / "117", {"data/x.xml": b"<a/>"}))
    assert tree.m_game == "anno117" and tree.read("data/x.xml") == b"<a/>"
    with pytest.raises(ValueError):
        gametree.open_game("anno9999", tmp_path)


def test_every_folder_that_carries_a_path_is_named_the_winner_first(tmp_path):
    game = gametree.loose_tree(_files(tmp_path / "game", {"data/a.cfg": b"game", "data/b.cfg": b"b"}), "game")
    both = game.over(_files(tmp_path / "mod", {"data/a.cfg": b"mod"}), "my mod")
    assert both.origins("data/a.cfg") == ["my mod", "game"] and both.origins("data/b.cfg") == ["game"]
    assert both.origins("data/none.cfg") == [] and both.m_deleted == []


def test_a_loose_tree_names_the_real_file_and_a_mod_folder_over_it_too(tmp_path):
    game = gametree.loose_tree(_files(tmp_path / "game", {"Data/A.cfg": b"a", "data/b.cfg": b"b"}), "game")
    both = game.over(_files(tmp_path / "mod", {"data/b.cfg": b"mod"}), "my mod")
    assert game.local("DATA/a.cfg") == tmp_path / "game" / "Data" / "A.cfg" and game.local("data/none") is None
    assert both.local("data/b.cfg") == tmp_path / "mod" / "data" / "b.cfg" and both.local("data/a.cfg") is None


def test_the_stamp_of_a_game_changes_with_its_files_and_opens_nothing(tmp_path):
    root = _files(tmp_path / "117", {"data/x.xml": b"<a/>"})
    before = gametree.game_stamp("anno117", root)
    assert before == gametree.game_stamp("anno117", root) == gametree.open_game("anno117", root).m_stamp
    (root / "data" / "x.xml").write_bytes(b"<a>more</a>")
    assert gametree.game_stamp("anno117", root) != before
    with pytest.raises(ValueError):
        gametree.game_stamp("anno9999", root)


def test_a_packed_mod_reads_like_a_loose_one(tmp_path):
    loose = {"data/own/loose.cfg": b"loose", "data/own/m/a.rdm": b"loose a"}
    root = write_packed_mod(tmp_path / "mod", loose, {"data/own/m/a.rdm": b"a", "data/own/m/b.rdm": b"b"})
    tree = gametree.loose_tree(root, "mod")
    assert tree.under("data/own/m/") == ["data/own/m/a.rdm", "data/own/m/b.rdm"]
    assert tree.read("data/own/m/b.rdm") == b"b" and tree.read("data/own/m/a.rdm") == b"loose a"  # loose wins
    assert tree.local("data/own/m/b.rdm") is None and tree.local("data/own/loose.cfg") is not None


def test_a_damaged_descriptor_leaves_the_archived_files_out(tmp_path):
    root = write_packed_mod(tmp_path / "mod", {}, {"data/own/m/b.rdm": b"b"})
    (root / "data/own/archives/archives.json").write_text("{not json", encoding="utf-8", newline="\n")
    assert "data/own/m/b.rdm" not in gametree.loose_tree(root).m_paths


PICTURE = "data/gui/a_0.dds"


def _install_2070(tmp_path):
    """A 2070 install of one archive holding an 8 px picture, and a set that replaces it at 16 px."""
    np = pytest.importorskip("numpy")
    pixels = np.full((8, 8, 4), 200, np.uint8)
    root = tmp_path / "2070"
    (root / "maindata").mkdir(parents=True)
    (root / "Anno5.exe").write_bytes(b"")
    write_rda(root / "maindata" / "data0.rda", [(0, {PICTURE: rgba8_dds(pixels)})])
    larger = rgba8_dds(np.full((16, 16, 4), 200, np.uint8))
    return root, _files(tmp_path / "set", {PICTURE: larger}), larger


def test_a_2070_tree_reads_the_replaced_textures_and_knows_the_games_size(tmp_path):
    root, textures, larger = _install_2070(tmp_path)
    plain = gametree.open_game("anno2070", root, tmp_path / "cache")
    replaced = gametree.open_game("anno2070", root, tmp_path / "cache", textures)
    assert replaced.read(PICTURE) == larger != plain.read(PICTURE)
    assert replaced.original_size(PICTURE) == (8, 8) and plain.original_size(PICTURE) is None
    assert replaced.m_stamp != plain.m_stamp  # what a view keeps for the plain tree does not serve this one
    over = replaced.over(_files(tmp_path / "mod", {PICTURE: b"own"}), "mod")
    assert over.read(PICTURE) == b"own" and over.original_size(PICTURE) is None


def test_other_games_take_no_replacements(tmp_path):
    game = _files(tmp_path / "117", {"data/x.xml": b"<a/>"})
    tree = gametree.open_game("anno117", game, None, tmp_path / "no-such-set")
    assert tree.read("data/x.xml") == b"<a/>" and tree.original_size("data/x.xml") is None
