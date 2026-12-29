"""The GUID registry file is written through the migration flow: never over a file that does not read or is a newer
Toolbox's, and an older one is kept as a backup."""

from __future__ import annotations

import json

import pytest

from annotoolbox.mod import guidrange

START, END = 2_100_000_000, 2_100_000_999


def _allocator(path):
    return guidrange.CRangeAllocator(START, END, registry=path)


def test_a_registry_is_written_with_its_format_and_an_older_one_is_kept_as_a_backup(tmp_path):
    path = tmp_path / "reg.json"
    old = json.dumps({"range": [START, END], "guids": {"a": START}})
    path.write_text(old, encoding="utf-8")
    allocator = _allocator(path)
    allocator.get("b")
    allocator.save()
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["format"] == 1 and written["guids"] == {"a": START, "b": START + 1}
    assert (tmp_path / "reg.json.v0.bak").read_text(encoding="utf-8") == old


def test_a_registry_a_newer_toolbox_wrote_is_not_replaced(tmp_path):
    path = tmp_path / "reg.json"
    allocator = _allocator(path)
    allocator.get("a")
    allocator.save()
    text = json.dumps({"format": 9, "range": [START, END], "guids": {"a": START}})
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="newer"):
        allocator.get("b")  # the change on disk is merged first: a newer file is not read as empty either
        allocator.save()
    assert path.read_text(encoding="utf-8") == text
