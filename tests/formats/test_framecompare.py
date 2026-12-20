"""The template comparison: what differs between two versions of a template file, by path, and which files two mod
folders share."""

from __future__ import annotations

import struct

import pytest

from annotoolbox.formats import filedb, framecompare, rda
from annotoolbox.formats.filedb import SAttrib, STag
from annotoolbox.formats.framecompare import ONLY_NEW, ONLY_OLD, ORDER, VALUE, SDifference


def _document(*children) -> STag:
    return STag("", list(children))


def _find(nodes: list[dict], name: str) -> dict:
    return next(node for node in nodes if name in (node.get("tag"), node.get("attr")))


def _differences(old: STag, new: STag) -> list[tuple[str, str]]:
    return [(difference.path, difference.kind) for difference in framecompare.compare_documents(old, new)]


def test_equal_documents_differ_nowhere_whatever_their_name_ids():
    children = [STag("A", [SAttrib("x", b"1")]), STag("B", [])]
    old = filedb.read(filedb.write(_document(*children)))
    new = filedb.read(filedb.write(_document(*children), {"B": 7, "A": 3}))
    assert (
        filedb.name_ids(filedb.write(_document(*children)))[0]
        != filedb.name_ids(filedb.write(_document(*children), {"B": 7, "A": 3}))[0]
    )
    assert framecompare.compare_documents(old, new) == []


def test_siblings_in_another_order_are_a_difference_of_their_parent():
    old = _document(STag("A", []), STag("B", []))
    new = _document(STag("B", []), STag("A", []))
    assert framecompare.compare_documents(old, new) == [SDifference("", ORDER, "A B", "B A")]


def test_a_changed_attribute_is_reported_at_its_path_with_both_values():
    old = _document(STag("A", [SAttrib("x", b"\x01\x02")]))
    new = _document(STag("A", [SAttrib("x", b"\x01\x03")]))
    assert framecompare.compare_documents(old, new) == [SDifference("/A/x", VALUE, "2 bytes 01 02", "2 bytes 01 03")]


def test_a_node_only_one_side_holds_is_reported_with_which_side():
    old = _document(STag("A", [SAttrib("gone", b"")]))
    new = _document(STag("A", [SAttrib("added", b"")]))
    assert sorted(_differences(old, new)) == [("/A/added", ONLY_NEW), ("/A/gone", ONLY_OLD)]


def test_equal_sibling_names_are_told_apart_by_their_place():
    old = _document(STag("A", [STag("#1", [SAttrib("v", b"1")]), STag("#1", [SAttrib("v", b"2")])]))
    new = _document(STag("A", [STag("#1", [SAttrib("v", b"1")]), STag("#1", [SAttrib("v", b"3")])]))
    assert _differences(old, new) == [("/A/#1[1]/v", VALUE)]


def test_a_tag_against_an_attribute_of_one_name_is_a_difference():
    old = _document(STag("A", []))
    new = _document(SAttrib("A", b""))
    assert _differences(old, new) == [("/A", VALUE)]


def test_a_long_value_is_shown_cut_short():
    old = _document(SAttrib("x", bytes(100)))
    new = _document(SAttrib("x", bytes(101)))
    (difference,) = framecompare.compare_documents(old, new)
    assert difference.old.startswith("100 bytes ") and difference.old.endswith("...")


def test_a_level_header_is_compared_as_text():
    assert framecompare.compare_bytes(b"<a/>", b"<a/>", ".a7te") == []
    assert [d.kind for d in framecompare.compare_bytes(b"<a/>", b"<b/>", ".a7te")] == [VALUE]


@pytest.mark.parametrize("suffix", [".a7t", ".a7tinfo"])
def test_a_file_that_holds_no_document_is_refused_with_the_comparisons_own_error(suffix):
    with pytest.raises(framecompare.CTemplateCompareError, match=suffix):
        framecompare.compare_bytes(b"not a template", b"not a template", suffix)
    with pytest.raises(framecompare.CTemplateCompareError):
        framecompare.compare_bytes(b"", b"", suffix)


def test_an_a7t_without_its_session_data_is_refused():
    empty = rda.write_v22({"other.data": b"x"})
    with pytest.raises(framecompare.CTemplateCompareError, match="gamedata.data"):
        framecompare.compare_bytes(empty, empty, ".a7t")


def test_two_mod_folders_are_compared_file_by_file(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    for folder in (old, new):
        (folder / "t").mkdir(parents=True)
        (folder / "t" / "same.a7te").write_bytes(b"<level/>")
    (old / "t" / "moved.a7te").write_bytes(b"1")
    (new / "t" / "moved.a7te").write_bytes(b"2")
    (old / "t" / "gone.a7tinfo").write_bytes(b"x")
    (new / "t" / "added.a7t").write_bytes(b"x")
    (new / "notes.txt").write_text("ignored", encoding="utf-8", newline="\n")
    report = framecompare.compare_folders(old, new)
    assert (report["shared"], report["identical"]) == (2, 1)
    assert report["only old"] == ["t/gone.a7tinfo"] and report["only new"] == ["t/added.a7t"]
    assert report["files"]["t/same.a7te"] == []
    assert report["files"]["t/moved.a7te"] == [{"path": "", "kind": VALUE, "old": "1 bytes 31", "new": "1 bytes 32"}]


def test_a_start_element_compares_by_its_position_bytes():
    old = _document(STag("T", [SAttrib("Position", struct.pack("<2i", 1, 2))]))
    new = _document(STag("T", [SAttrib("Position", struct.pack("<2i", 1, 3))]))
    assert _differences(old, new) == [("/T/Position", VALUE)]
