"""``uicore/picturedecode``: the stored level a drawn size asks for, and the files that cannot be read. Synthetic
trees and a stand-in DDS reader only."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")

import numpy as np

from annotoolbox.uicore import picturedecode


class FakeDds:
    """Three levels: 256, 128 and 64 pixels wide, each filled with its own level number."""

    def __init__(self, _data) -> None:
        self.m_info = SimpleNamespace(mips=3)

    def size_of(self, mip: int):
        return (256 >> mip, 256 >> mip)

    def level(self, mip: int):
        return np.full((256 >> mip, 256 >> mip, 4), mip, dtype=np.uint8)


TREE = SimpleNamespace(read=lambda _path: b"")


def test_sizes_of_one_power_of_two_step_share_a_level():
    assert picturedecode.size_level((0.0, 0.0)) == picturedecode.size_level((1.0, 1.0)) == 0
    assert picturedecode.size_level((65.0, 3.0)) == picturedecode.size_level((128.0, 100.0)) == 7
    assert picturedecode.size_level((129.0, 1.0)) == 8


@pytest.mark.parametrize(("level", "width"), [(0, 64), (7, 128), (8, 256), (11, 256)])
def test_a_dds_gives_the_stored_level_that_covers_the_step(monkeypatch, level, width):
    monkeypatch.setattr(picturedecode.ddsdecode, "CDdsFile", FakeDds)
    found = picturedecode.decode(TREE, "a", "data/ui/a_0.dds", level)
    assert (found.width, found.height, found.key) == (width, width, f"a@{level}")


@pytest.mark.parametrize("path", ["a_0.dds", "a.png"])
def test_a_file_that_is_no_picture_gives_none(path):
    assert picturedecode.decode(SimpleNamespace(read=lambda _path: b"no picture"), "a", path, 4) is None


def test_a_missing_pictures_tint_is_the_color_times_the_stand_in_grey():
    assert picturedecode.missing_tint((255, 255, 255)) == picturedecode.MISSING
    assert picturedecode.missing_tint((0, 255, 0)) == (0, picturedecode.MISSING[1], 0)
