"""The import and archive records (``importmeta``, ``archiverecord``) write through the migration flow and say, instead of
reading as none, why a record cannot be used."""

from __future__ import annotations

import json

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite.project import archiverecord, importmeta


def test_a_meta_record_is_written_with_its_format_and_read_back(tmp_path):
    importmeta.write_meta(tmp_path, importmeta.SMeta(source="x"))
    assert (
        json.loads(importmeta.meta_path(tmp_path).read_text(encoding="utf-8"))["format"]
        == carry.formats.KINDS["importmeta"].current
    )
    assert importmeta.read_meta(tmp_path).source == "x" and importmeta.meta_note(tmp_path) == ""


def test_a_newer_meta_record_is_never_replaced_and_says_why(tmp_path):
    path = importmeta.meta_path(tmp_path)
    text = json.dumps({"format": 9, "source": "x"})
    path.write_text(text, encoding="utf-8")
    assert importmeta.read_meta(tmp_path) is None and "newer" in importmeta.meta_note(tmp_path)
    with pytest.raises(carry.CProjectFileError):
        importmeta.write_meta(tmp_path, importmeta.SMeta(source="y"))
    assert path.read_text(encoding="utf-8") == text


def test_a_damaged_meta_record_is_never_replaced_and_says_why(tmp_path):
    path = importmeta.meta_path(tmp_path)
    path.write_text("{cut", encoding="utf-8")
    assert importmeta.read_meta(tmp_path) is None and importmeta.meta_note(tmp_path)
    with pytest.raises(carry.CProjectFileError):
        importmeta.write_meta(tmp_path, importmeta.SMeta(source="y"))
    assert path.read_text(encoding="utf-8") == "{cut"


def test_an_older_meta_record_is_kept_as_a_backup_when_written(tmp_path):
    path = importmeta.meta_path(tmp_path)
    old = json.dumps({"source": "x", "retired": 1})
    path.write_text(old, encoding="utf-8")
    importmeta.write_meta(tmp_path, importmeta.read_meta(tmp_path))
    assert "retired" not in json.loads(path.read_text(encoding="utf-8"))
    assert (tmp_path / f"{path.name}.v0.bak").read_text(encoding="utf-8") == old


def test_an_archive_record_follows_the_same_rules(tmp_path):
    record = archiverecord.SRecord("a.rda", {})
    archiverecord.write_record(tmp_path, record)
    assert archiverecord.read_record(tmp_path).archive == "a.rda" and archiverecord.record_note(tmp_path) == ""
    path = archiverecord.record_path(tmp_path)
    text = json.dumps({"format": 9, "archive": "a.rda", "layout": {}})
    path.write_text(text, encoding="utf-8")
    assert archiverecord.read_record(tmp_path) is None and "newer" in archiverecord.record_note(tmp_path)
    with pytest.raises(carry.CProjectFileError):
        archiverecord.write_record(tmp_path, record)
    assert path.read_text(encoding="utf-8") == text
    path.write_text("{cut", encoding="utf-8")
    with pytest.raises(carry.CProjectFileError):
        archiverecord.write_record(tmp_path, record)
    assert path.read_text(encoding="utf-8") == "{cut"
