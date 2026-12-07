"""The ``ImageSizeInfo`` component: the size of the picture it is told."""

from __future__ import annotations

from types import SimpleNamespace

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import IMAGE
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiengine.components.componentfakes import view_of

from annotoolbox.formats import phoenixedit, phoenixread, phoenixwrite
from annotoolbox.uiengine.components import imagesizeinfo as s

PATH = "data/ui/fhd/base/ds/bg/bg_circle_100.png"


class _Images:
    """A game with one image file naming ``PATH`` at 100 x 100 (and one that does not decode)."""

    def __init__(self) -> None:
        asset = phoenixedit.image_asset(SCHEMA, IMAGE, PATH, (100.0, 100.0), VERSIONS)
        self.m_root = phoenixread.load(phoenixwrite.write_file(SCHEMA, "IM", asset, VERSIONS), SCHEMA).m_root

    def of_kind(self, kind: str):
        return [SimpleNamespace(key=IMAGE), SimpleNamespace(key="broken")]

    def root(self, key: str):
        return self.m_root if key == IMAGE else None


def test_the_size_is_the_one_the_image_file_of_the_picture_gives():
    view = view_of("55991642", writes={0x8000002A: PATH.replace("/", "\\")}, files=_Images())
    assert s.image_size(view) == (100.0, 100.0)


def test_a_picture_no_image_file_names_has_no_size():
    view = view_of("55991642", writes={0x8000002A: "data/ui/other.png"}, files=_Images())
    assert s.image_size(view) is None
    assert s.image_size(view_of("55991642", files=_Images())) is None
