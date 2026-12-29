"""The UI editor's field names and sample values go through the migration flow: a newer or damaged file is said and never
written over."""

from __future__ import annotations

import json

import pytest

from annotoolbox.uiengine.viewmodels import CFieldNames, CSamples


@pytest.mark.parametrize("cls", [CFieldNames, CSamples])
def test_a_newer_or_damaged_file_is_said_and_not_written_over(tmp_path, cls):
    for text in (json.dumps({"format": 9, "names": {}, "values": {}}), "{cut"):
        path = tmp_path / "kept.json"
        path.write_text(text, encoding="utf-8")
        kept = cls(path)
        assert kept.m_path is None and kept.m_error
        kept.save()
        assert path.read_text(encoding="utf-8") == text


def test_names_are_written_with_their_format_and_an_unnumbered_file_is_kept_as_a_backup(tmp_path):
    path = tmp_path / "names.json"
    old = json.dumps({"names": {"0000000a": "A.b"}})
    path.write_text(old, encoding="utf-8")
    names = CFieldNames(path)
    names.set(11, "C.d")
    names.save()
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "format": 1,
        "names": {"0000000a": "A.b", "0000000b": "C.d"},
    }
    assert (tmp_path / "names.json.v0.bak").read_text(encoding="utf-8") == old
    names.set(12, "E.f")
    names.save()  # a second save over its own first one does not trip on "changed since read"
    assert len(json.loads(path.read_text(encoding="utf-8"))["names"]) == 3
