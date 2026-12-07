"""``uiengine/pictures``: a picture is decoded at the stored level its drawn size asks for, and kept per level. Synthetic
trees and a stand-in DDS reader only."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")

import numpy as np

from annotoolbox.uicore import picturedecode
from annotoolbox.uicore.drawlist import SPictureRef
from annotoolbox.uiengine import pictures
from annotoolbox.uiengine.pictures import CPictures


class FakeGameTree:
    def exists(self, path: str) -> bool:
        return path == "data/ui/x_0.dds"

    def read(self, path: str) -> bytes:
        return b""


class FakeDds:
    """Three levels: 256, 128 and 64 pixels wide, each filled with its own level number."""

    def __init__(self, _data) -> None:
        self.m_info = SimpleNamespace(mips=3)

    def size_of(self, mip: int):
        return (256 >> mip, 256 >> mip)

    def level(self, mip: int):
        return np.full((256 >> mip, 256 >> mip, 4), mip, dtype=np.uint8)


@pytest.fixture
def pics(monkeypatch) -> CPictures:
    monkeypatch.setattr(picturedecode.ddsdecode, "CDdsFile", FakeDds)
    return CPictures(SimpleNamespace(m_tree=FakeGameTree(), root=lambda _a: None))


def test_a_picture_first_drawn_small_is_decoded_again_when_drawn_larger(pics):
    small = pics.get(SPictureRef("data/ui/x"), (60.0, 60.0))
    assert small is not None and small.width == 64
    large = pics.get(SPictureRef("data/ui/x"), (200.0, 200.0))
    assert large is not None and large.width == 256  # not the 64-pixel level kept from the first draw
    assert large.key != small.key  # a drawing backend's own copies are told apart too
    assert pics.get(SPictureRef("data/ui/x"), (250.0, 100.0)) is large  # the same level: kept
    assert pics.get(SPictureRef("data/ui/x"), (60.0, 60.0)) is small


def test_a_name_the_game_lacks_is_listed_once_per_name(pics):
    assert pics.get(SPictureRef("data/ui/none"), (10.0, 10.0)) is None
    assert pics.get(SPictureRef("data/ui/none"), (500.0, 500.0)) is None
    assert pics.m_missing == {"data/ui/none"}


def test_the_level_kept_for_a_step_serves_every_size_of_the_step(pics):
    """The first size asked for was just above a stored level: the larger sizes of its step must not stretch it."""
    first = pics.get(SPictureRef("data/ui/x"), (65.0, 65.0))
    later = pics.get(SPictureRef("data/ui/x"), (128.0, 128.0))
    assert first is later and later.width == 128


def test_the_4k_copy_comes_before_the_2k_one():
    assert pictures.candidates("data/ui/2kimages/a/b.png")[0] == "data/ui/4kimages/a/b_0.dds"
    assert pictures.candidates("data\\ui\\fhd\\a.png")[0] == "data/ui/4k/a_0.dds"
