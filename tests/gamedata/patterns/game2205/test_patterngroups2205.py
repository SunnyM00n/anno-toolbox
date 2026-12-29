"""The asset files 2205's group files include (patterngroups2205): the walk from the root group file through nested
groups, files the tree lacks, loops, the files no list reaches and a group file that does not read."""

from __future__ import annotations

import pytest
from tests.fakes import FakeTree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game2205 import patterngroups2205

ASSET = "data/config/game/asset/"


def group(*names: str, nested: tuple[str, ...] = ()) -> str:
    inner = "".join(f"<Group><Name>n</Name><FileName>{name}</FileName></Group>" for name in nested)
    own = "".join(f"<Group><Name>g</Name><FileName>{name}</FileName></Group>" for name in names)
    return f"<AssetList><Groups>{own}<Group><Name>holder</Name><Groups>{inner}</Groups></Group></Groups><Assets/></AssetList>"


def tree(**more: str) -> FakeTree:
    files = {
        f"{ASSET}assets.xml": group(f"{ASSET}a.xml", f"{ASSET}missing.xml", "data/dlc01/config/game/asset/asset.xml"),
        f"{ASSET}a.xml": group(nested=(f"{ASSET}b.xml", f"{ASSET}a.xml")),  # a group inside a group, and itself
        f"{ASSET}b.xml": "<Group><Assets><Asset><Values><FileName>not-a-group.xml</FileName></Values></Asset></Assets></Group>",
        "data/dlc01/config/game/asset/asset.xml": group(),
        f"{ASSET}lonely.xml": "<Group/>",
    }
    files.update(more)
    return FakeTree(files)


def test_the_walk_follows_nested_groups_in_order_and_leaves_out_what_the_tree_lacks():
    assert patterngroups2205.included_files(tree()) == [
        f"{ASSET}a.xml",
        "data/dlc01/config/game/asset/asset.xml",
        f"{ASSET}b.xml",
    ]  # a file named twice is listed once, a loop ends, an asset's FileName is no include


def test_the_files_no_list_reaches_are_the_unlisted_ones_and_the_root_is_not_one():
    files = [f"{ASSET}assets.xml", f"{ASSET}a.xml", f"{ASSET}lonely.xml", f"{ASSET}b.xml"]
    assert patterngroups2205.unlisted_files(tree(), files) == [f"{ASSET}lonely.xml"]


def test_names_are_compared_without_case_and_backslashes():
    odd = group("Data\\Config\\Game\\Asset\\A.xml")
    found = patterngroups2205.included_files(tree(**{f"{ASSET}assets.xml": odd}))
    assert found == [f"{ASSET}a.xml", f"{ASSET}b.xml"]


def test_an_install_without_the_root_group_file_includes_nothing():
    assert patterngroups2205.included_files(FakeTree({})) == []


def test_a_group_file_that_is_not_xml_raises_the_patterns_error():
    with pytest.raises(patterndata.CPatternError, match="assets.xml"):
        patterngroups2205.included_files(tree(**{f"{ASSET}assets.xml": "<not xml"}))
    with pytest.raises(patterndata.CPatternError, match="a.xml"):
        patterngroups2205.included_files(FakeTree({**tree().files, f"{ASSET}a.xml": "<broken"}))
    broken = FakeTree(tree().files, broken=(f"{ASSET}a.xml",))
    with pytest.raises(patterndata.CPatternError, match="not readable"):
        patterngroups2205.included_files(broken)
