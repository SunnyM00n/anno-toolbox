"""The base view of a 2070 tree (sources/overlay.py): the add-on's layers left out, and what they supply."""

from pathlib import Path

from annotoolbox.sources.overlay import CSourceTree, is_addon_archive


def make(root: Path, archive: str, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / archive / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def tree_with_addon(tmp_path) -> CSourceTree:
    make(tmp_path, "data0", {"data/config/game/assets.xml": "base", "data/loca/eng/txt/addon/a.txt": "base text"})
    make(tmp_path, "patch1", {"data/config/game/assets.xml": "patched"})
    make(
        tmp_path,
        "addon0",
        {"addondata/config/balancing/addon_01_assets.xml": "addon", "data/loca/eng/txt/addon/a.txt": "addon text"},
    )
    make(tmp_path, "addon_eng0", {"data/loca/eng/txt/addon/b.txt": "addon only"})
    make(tmp_path, "patch9", {"data/credits.txt": "credits"})
    return CSourceTree(tmp_path, cache_dir=tmp_path / "cache")


def test_the_add_ons_archives_are_told_by_name():
    assert [is_addon_archive(name) for name in ("addon0", "addon_ger1", "addon1")] == [True, True, True]
    assert not any(is_addon_archive(name) for name in ("data0", "eng3", "patch9", "exedata", "notes", "addons"))


def test_the_base_view_leaves_the_add_ons_layers_out_and_keeps_patch9(tmp_path):
    tree = tree_with_addon(tmp_path)
    base = tree.base_view()
    assert tree.has_addon and not base.has_addon
    assert tree.exists("addondata/config/balancing/addon_01_assets.xml")
    assert not base.exists("addondata/config/balancing/addon_01_assets.xml")
    assert base.read_text("data/config/game/assets.xml") == "patched"  # the base's own layers stay
    assert base.read_text("data/loca/eng/txt/addon/a.txt") == "base text"  # the add-on's text file is not seen
    assert tree.read_text("data/loca/eng/txt/addon/a.txt") == "addon text"
    assert base.exists("data/credits.txt")  # patch9 is the base's (credits, epilepsy notice)
    assert tree.base_view() is base  # made once


def test_a_tree_without_an_add_on_is_its_own_base_view(tmp_path):
    make(tmp_path, "data0", {"data/a.txt": "x"})
    tree = CSourceTree(tmp_path, cache_dir=tmp_path / "cache")
    assert not tree.has_addon and tree.base_view() is tree and tree.addon_paths() == []


def test_the_add_ons_paths_are_the_ones_its_layers_win(tmp_path):
    tree = tree_with_addon(tmp_path)
    assert tree.addon_paths() == [
        "addondata/config/balancing/addon_01_assets.xml",
        "data/loca/eng/txt/addon/a.txt",
        "data/loca/eng/txt/addon/b.txt",
    ]
    assert tree.addon_paths("addondata/", ".xml") == ["addondata/config/balancing/addon_01_assets.xml"]
    assert tree.base_view().addon_paths() == []
