"""2205's datasets as a stored table (patterndatasets2205): the lists read from datasets.xml, the table written and
checked, and a file or table that does not read."""

from __future__ import annotations

import pytest
from tests.fakes import FakeTree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game2205 import patterndatasets2205

DATASETS = (
    "<DataSets><Group><Name>Global</Name>"
    "<DataSet><Name>Region</Name><Items><Item><Name>Earth</Name></Item><Item><Name>Moon</Name></Item></Items></DataSet>"
    "<DataSet><Name>Empty</Name><Items/></DataSet><DataSet><Items><Item><Name>NoName</Name></Item></Items></DataSet>"
    "</Group></DataSets>"
)


def test_the_lists_are_read_with_their_members_in_file_order_and_unnamed_ones_left_out():
    found = patterndatasets2205.read(FakeTree({patterndatasets2205.DATASET_FILE: DATASETS}))
    assert found == {"Region": ("Earth", "Moon"), "Empty": ()}


def test_a_list_named_twice_keeps_the_last_members():
    twice = DATASETS.replace(
        "</Group>", "<DataSet><Name>Region</Name><Items><Item><Name>Mars</Name></Item></Items></DataSet></Group>"
    )
    found = patterndatasets2205.read(FakeTree({patterndatasets2205.DATASET_FILE: twice}))
    assert found["Region"] == ("Mars",)


def test_a_missing_or_damaged_datasets_file_raises_the_patterns_error():
    with pytest.raises(patterndata.CPatternError, match="datasets.xml"):
        patterndatasets2205.read(FakeTree({}))
    with pytest.raises(patterndata.CPatternError, match="datasets.xml"):
        patterndatasets2205.read(FakeTree({patterndatasets2205.DATASET_FILE: "<DataSets"}))


def test_update_writes_the_table_and_check_finds_nothing_then_what_changed(tmp_path):
    path = tmp_path / "datasets.json"
    kept = {"Region": ("Earth", "Moon"), "Gone": ("A",)}
    assert patterndatasets2205.update(kept, "data18", path) == ["datasets: 2 lists, 3 members"]
    assert patterndatasets2205.check(kept, path) == []
    fresh = {"Region": ("Earth", "Mars"), "Added": ("B",)}
    assert patterndatasets2205.check(fresh, path) == [
        "datasets: new list Added",
        "datasets: gone list Gone",
        "datasets: new member Region.Mars",
        "datasets: gone member Region.Moon",
    ]


def test_check_without_a_table_says_so_and_a_file_that_is_not_a_table_raises(tmp_path):
    assert patterndatasets2205.check({}, tmp_path / "none.json") == ["datasets: no file (run update)"]
    for text in ("not json", "[1]", '{"datasets": []}', '{"datasets": {"A": 1}}'):
        path = tmp_path / "bad.json"
        path.write_text(text, encoding="utf-8", newline="\n")
        with pytest.raises(patterndata.CPatternError, match="datasets file"):
            patterndatasets2205.stored(path)


def test_the_stored_table_holds_the_installs_lists():
    kept = patterndatasets2205.stored()
    assert kept is not None and len(kept) > 100
    assert "Region" in kept and "Earth" in kept["Region"]
