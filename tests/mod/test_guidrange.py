"""The range allocator's shift (mod/guidrange.py): a file that keeps the mod form's numbers while the allocator hands
them out moved, as a build with the branch's GUIDs does (docs/branch-build.md 5.3)."""

import json

import pytest

from annotoolbox.mod.guidrange import ASSIGN, LOOKUP, CRangeAllocator

SHIFT = -1_000


def test_a_shifted_allocator_hands_out_moved_numbers_and_keeps_the_files(tmp_path):
    registry = tmp_path / "r.json"
    plain = CRangeAllocator(5_000, 5_009, registry=registry)
    assert [plain.get("a"), plain.get("b")] == [5_000, 5_001]
    plain.save()
    moved = CRangeAllocator(4_000, 4_009, registry=registry, mode=ASSIGN, shift=SHIFT)
    assert [moved.get("a"), moved.get("b"), moved.get("c")] == [4_000, 4_001, 4_002]
    moved.save()
    data = json.loads(registry.read_text(encoding="utf-8"))
    assert data["range"] == [5_000, 5_009] and data["guids"] == {"a": 5_000, "b": 5_001, "c": 5_002}
    assert CRangeAllocator(5_000, 5_009, registry=registry, mode=LOOKUP).get("c") == 5_002  # the mod form sees it


def test_a_shifted_allocator_refuses_a_file_outside_its_range(tmp_path):
    registry = tmp_path / "r.json"
    registry.write_text(json.dumps({"format": 1, "range": [5_000, 5_009], "guids": {"a": 5_000}}), encoding="utf-8")
    with pytest.raises(ValueError, match="outside"):
        CRangeAllocator(5_000, 5_009, registry=registry, shift=SHIFT)  # its numbers would land at 4,000
