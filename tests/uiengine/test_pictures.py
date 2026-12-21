"""``uiengine/pictures``: a picture is decoded at the stored level its drawn size asks for, and kept per level. Synthetic
trees and a stand-in DDS reader only."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from tests.uicore.uicorefakes import FakeDds

pytest.importorskip("numpy")


from annotoolbox.uicore import picturedecode
from annotoolbox.uicore.drawlist import SPictureRef
from annotoolbox.uiengine import pictures
from annotoolbox.uiengine.pictures import CPictures


class FakeGameTree:
    def exists(self, path: str) -> bool:
        return path == "data/ui/x_0.dds"

    def read(self, path: str) -> bytes:
        return b""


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


def _icons(*folders: str) -> CPictures:
    paths = [f"data/ui/fhd/base/icon_content/{folder}/{folder}_one_0.dds" for folder in folders]
    return CPictures(SimpleNamespace(m_tree=SimpleNamespace(m_paths=paths), root=lambda _a: None))


def test_a_2dholder_slot_takes_the_generic_icons_first_as_the_running_game_drew_them():
    """Anno 117 3.0.2: 88 of 249 `2DHolder` pictures were generic icons, 11 buildings."""
    found = _icons("building", "generic")._sample_path("2DHolder_AspectRatio")
    assert found is not None and "/generic/" in found


def test_a_2dholder_slot_named_after_a_good_takes_that_good_from_a_later_folder():
    paths = [
        "data/ui/fhd/base/icon_content/generic/generic_one_0.dds",
        "data/ui/fhd/base/icon_content/production_goods/icon_fish_0.dds",
    ]
    pics = CPictures(SimpleNamespace(m_tree=SimpleNamespace(m_paths=paths), root=lambda _a: None))
    assert "/production_goods/icon_fish" in (pics._sample_path("2DHolder_Fish") or "")
    assert "/generic/" in (pics._sample_path("2DHolder_AspectRatio") or "")


def test_a_cover_or_profile_slot_takes_a_portrait_and_other_2dholders_do_not():
    pics = _icons("portraits", "generic")
    assert "/portraits/" in (pics._sample_path("2DHolder_Cover") or "")
    assert "/portraits/" in (pics._sample_path("Profile") or "")
    assert "/portraits/" not in (_icons("portraits", "generic")._sample_path("2DHolder_AspectRatio") or "")


def test_the_4k_copy_comes_before_the_2k_one():
    assert pictures.candidates("data/ui/2kimages/a/b.png")[0] == "data/ui/4kimages/a/b_0.dds"
    assert pictures.candidates("data\\ui\\fhd\\a.png")[0] == "data/ui/4k/a_0.dds"
