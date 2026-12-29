"""The migration flow (``suite.carry.flow``): what a path holds, what a save may replace, and how an older file is
carried over."""

from __future__ import annotations

import json

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite.carry import flow
from annotoolbox.suite.carry.formats import SKind

CError = carry.CProjectFileError
PLAIN = SKind("plain")  # a kind with no format
V2 = SKind("two", 2)  # a file of format 2; format 1 files exist


def test_a_missing_file_is_empty_and_may_be_written(tmp_path):
    doc = carry.open(PLAIN, tmp_path / "a.json")
    assert doc.state == carry.MISSING and doc.require() == {} and not doc.is_trusted
    carry.save(tmp_path / "a" / "a.json", {"k": 1}, over=doc)
    assert carry.open(PLAIN, tmp_path / "a" / "a.json").data == {"k": 1}


@pytest.mark.parametrize("text", ["", "{not json", "[1, 2]", "null", "3"])
def test_a_file_that_is_no_json_object_is_damaged_never_empty(tmp_path, text):
    path = tmp_path / "a.json"
    path.write_text(text, encoding="utf-8")
    doc = carry.open(PLAIN, path)
    assert doc.state == carry.DAMAGED and doc.data == {}
    with pytest.raises(CError):
        doc.require()
    with pytest.raises(CError):
        carry.save(path, {"k": 1}, over=doc)
    assert path.read_text(encoding="utf-8") == text


def test_a_file_that_is_not_utf8_is_damaged(tmp_path):
    path = tmp_path / "a.json"
    path.write_bytes(b"\xff\xfe\x00{")
    assert carry.open(PLAIN, path).state == carry.DAMAGED


def test_a_damaged_file_is_set_aside_when_the_caller_asks_and_then_replaced(tmp_path):
    path = tmp_path / "a.json"
    path.write_text("{broken", encoding="utf-8")
    carry.save(path, {"k": 1}, over=carry.open(PLAIN, path), should_set_aside=True)
    kept = [file for file in tmp_path.iterdir() if ".unreadable-" in file.name]
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == "{broken"
    assert carry.open(PLAIN, path).data == {"k": 1}


def test_set_aside_names_are_never_taken_twice_and_a_backup_is_never_overwritten(tmp_path):
    path = tmp_path / "a.json"
    for _ in range(3):
        path.write_text("{broken", encoding="utf-8")
        carry.save(path, {"k": 1}, over=carry.open(PLAIN, path), should_set_aside=True)
    assert len([file for file in tmp_path.iterdir() if ".unreadable-" in file.name]) == 3
    for old in ("first", "second"):
        path.write_text(json.dumps({"format": 1, "old": old}), encoding="utf-8")
        carry.save(path, {}, over=carry.open(V2, path), should_keep_unknown=False)
    backups = sorted(file.name for file in tmp_path.glob("*.bak*"))
    assert backups == ["a.json.v1.bak", "a.json.v1.bak-2"]
    assert json.loads((tmp_path / "a.json.v1.bak").read_text(encoding="utf-8"))["old"] == "first"


def test_a_failed_write_after_a_set_aside_says_where_the_old_file_went(tmp_path, monkeypatch):
    path = tmp_path / "a.json"
    path.write_text("{broken", encoding="utf-8")
    doc = carry.open(PLAIN, path)

    def refuse(_path, _data):
        raise OSError("disk full")

    monkeypatch.setattr(flow, "write_atomic", refuse)
    with pytest.raises(CError, match=r"unreadable-.*|disk full") as caught:
        carry.save(path, {"k": 1}, over=doc, should_set_aside=True)
    kept = next(file for file in tmp_path.iterdir() if ".unreadable-" in file.name)
    assert str(kept) in str(caught.value) and kept.read_text(encoding="utf-8") == "{broken"


def test_a_failed_backup_or_set_aside_leaves_no_empty_reserved_file(tmp_path, monkeypatch):
    path = tmp_path / "a.json"
    path.write_text('{"format": 1}', encoding="utf-8")
    older = carry.open(V2, path)

    def refuse(_path, _data, *_a):
        raise OSError("disk full")

    monkeypatch.setattr(flow, "write_atomic", refuse)
    with pytest.raises(OSError):
        carry.save(path, {}, over=older)
    assert sorted(file.name for file in tmp_path.iterdir()) == ["a.json"]
    path.write_text("{broken", encoding="utf-8")
    broken = carry.open(PLAIN, path)

    def refuse_replace(_source, _target):
        raise OSError("locked")

    monkeypatch.setattr(flow.os, "replace", refuse_replace)
    with pytest.raises(OSError):
        carry.save(path, {"k": 1}, over=broken, should_set_aside=True)
    assert sorted(file.name for file in tmp_path.iterdir()) == ["a.json"]


def test_a_file_that_changed_since_it_was_read_is_not_overwritten(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"k": 1}', encoding="utf-8")
    doc = carry.open(PLAIN, path)
    path.write_text('{"k": 1, "other": "hand work"}', encoding="utf-8")
    with pytest.raises(carry.CProjectFileChanged):
        carry.save(path, {"k": 2}, over=doc)
    assert "hand work" in path.read_text(encoding="utf-8")
    created = carry.open(PLAIN, tmp_path / "b.json")  # missing when read, there when written
    (tmp_path / "b.json").write_text("{}", encoding="utf-8")
    with pytest.raises(CError):
        carry.save(tmp_path / "b.json", {"k": 1}, over=created)


def test_the_keys_this_version_does_not_know_survive_a_save(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"format": 2, "k": 1, "future": [1, 2]}', encoding="utf-8")
    carry.save(path, {"k": 2}, over=carry.open(V2, path), should_keep_unknown=True)
    assert carry.open(PLAIN, path).data == {"format": 2, "k": 2, "future": [1, 2]}
    carry.save(path, {"k": 3}, over=carry.open(PLAIN, path))  # by default a key the data lacks does not ride along
    assert carry.open(PLAIN, path).data == {"k": 3}


def test_a_newer_file_is_read_to_show_and_never_replaced_even_when_asked(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"format": 3, "k": 1}', encoding="utf-8")
    doc = carry.open(V2, path)
    assert doc.state == carry.NEWER and doc.format == 3 and doc.data["k"] == 1 and doc.is_read_only
    assert not doc.is_trusted
    with pytest.raises(CError):
        carry.save(path, {}, over=doc, should_set_aside=True)
    assert '"format": 3' in path.read_text(encoding="utf-8")


def test_an_older_file_is_carried_and_a_backup_is_kept_before_it_is_replaced(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"format": 1, "k": 1}', encoding="utf-8")
    doc = carry.open(V2, path)
    assert doc.state == carry.CARRIED and doc.is_trusted and doc.data == {"format": 2, "k": 1}
    assert path.read_text(encoding="utf-8") == '{"format": 1, "k": 1}'  # opening writes nothing
    carry.save(path, {"k": 1}, over=doc)
    assert (tmp_path / "a.json.v1.bak").read_text(encoding="utf-8") == '{"format": 1, "k": 1}'
    assert carry.open(V2, path).state == carry.CURRENT
    assert carry.open(PLAIN, tmp_path / "a.json.v1.bak").data["format"] == 1  # a kind with no format is not looked at


def test_a_file_without_a_format_is_older_than_any_asked_for(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"k": 1}', encoding="utf-8")
    doc = carry.open(SKind("one", 1), path)
    assert doc.state == carry.CARRIED and doc.format == 0 and doc.data == {"k": 1, "format": 1}


def test_a_write_leaves_no_half_file_can_sort_keys_and_puts_the_format_first(tmp_path):
    path = tmp_path / "a.json"
    carry.save(path, {"b": 1, "a": 2}, over=carry.open(PLAIN, path), is_sorted=True)
    assert path.read_text(encoding="utf-8").index('"a"') < path.read_text(encoding="utf-8").index('"b"')
    assert not list(tmp_path.glob("*.part"))
    other = tmp_path / "b.json"
    carry.save(other, {"z": 1}, over=carry.open(V2, other))
    assert list(json.loads(other.read_text(encoding="utf-8"))) == ["format", "z"]


def test_an_earlier_key_is_read_as_the_format_and_dropped_so_it_does_not_ride_along(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"version": 1, "k": 1}', encoding="utf-8")
    kind = SKind("renamed", 1, "format", "version")
    doc = carry.open(kind, path)
    assert doc.state == carry.CARRIED and doc.format == 1 and doc.data == {"k": 1, "format": 1}
    carry.save(path, {"k": 1}, over=doc)
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 1, "k": 1}
    assert (tmp_path / "a.json.v1.bak").is_file()


def test_a_step_runs_from_the_format_the_file_has_to_the_current_one(tmp_path):
    ran = []
    kind = SKind("steps", 3, steps={1: lambda data: ran.append(1) or data.update(a=1), 2: lambda data: ran.append(2)})
    path = tmp_path / "a.json"
    path.write_text('{"format": 2}', encoding="utf-8")
    assert carry.open(kind, path).data == {"format": 3} and ran == [2]
    path.write_text('{"format": 0}', encoding="utf-8")
    assert carry.open(kind, path).data == {"format": 3, "a": 1} and ran == [2, 1, 2]


def test_a_kind_is_found_by_name_and_an_unknown_one_is_a_mistake(tmp_path):
    assert carry.open("settings", tmp_path / "none.json").state == carry.MISSING
    with pytest.raises(KeyError):
        carry.open("no such kind", tmp_path / "none.json")


def test_misshapen_marks_trusted_data_the_reader_cannot_use_as_damaged(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"k": 7}', encoding="utf-8")
    doc = carry.misshapen(carry.open(PLAIN, path), KeyError("rows"))
    assert doc.state == carry.DAMAGED and doc.data == {} and "KeyError" in doc.reason
    with pytest.raises(CError):
        carry.save(path, {"k": 1}, over=doc)
    assert path.read_text(encoding="utf-8") == '{"k": 7}'
    missing = carry.open(PLAIN, tmp_path / "none.json")
    assert carry.misshapen(missing, KeyError("rows")) is missing
