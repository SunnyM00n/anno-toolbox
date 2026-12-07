"""The ``IconTypeInfo`` component: a picture's type from its path."""

from __future__ import annotations

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine import placeholders
from annotoolbox.uiengine.components import icontypeinfo as i

PICTURE_ID = 0x8000002A


def test_the_type_is_read_from_the_picture_path():
    assert i.classify("data\\ui\\fhd\\base\\icon_content\\generic\\icon_2d_plus.png") == i.ICON_2D
    assert i.classify("data/ui/fhd/base/icon_content/building/icon_3d_base_warehouse.png") == i.ICON_3D
    assert i.classify("data/ui/fhd/base/icon_content/portraits/portrait_marcia.png") == i.PORTRAIT
    assert i.classify("data/ui/fhd/base/ds/bg/bg_circle_100.png") == i.NONE
    assert i.classify("") == i.NONE


def test_the_component_follows_the_picture_that_holds_it():
    view = view_of("637d668b", writes={PICTURE_ID: "a/icon_3d_x.png"})
    assert i.icon_type(view) == i.ICON_3D


def test_a_made_up_or_unknown_picture_has_no_type():
    assert i.icon_type(view_of("637d668b", writes={PICTURE_ID: placeholders.PICTURE + "Icon"})) is None
    assert i.icon_type(view_of("637d668b")) is None
