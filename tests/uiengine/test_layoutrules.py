"""The stateless placing rules: the cancel modes against the game's compensations, and a nine-slice that a scaled
ancestor turns off (docs/ui/117/layout.md)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import picture_node

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine import layoutrules
from annotoolbox.uiengine.layouttypes import SDrawItem

STRETCH = "630a2417-7ec8-47a3-bfc1-7265f2c859b5"
MODES = {"AnchorPoint": 0, "XRepositioning": 0, "YRepositioning": 0, "WidthResizing": 0, "HeightResizing": 0,
         "AspectRatio": 0}  # fmt: skip


@pytest.mark.parametrize(
    ("ancestors", "compensation"),
    [((1.333333, 1.333333), (1.0, 0.75)), ((3.433854, 1.297222), (1.0, 0.7709)), ((1.333333, 1.267593), (1.0, 0.7889))],
)
def test_height_resizing_fixed_divides_by_the_ancestors_on_its_own_axis(ancestors, compensation):
    """The letterbox's ``Bottom`` (dumps at 2560 x 1440, 6593 x 1401 and 2560 x 1369): the game's compensation is one
    over the ancestors' product on y, and x keeps its scale (1,269 of 1,269 placings with a resizing mode)."""
    _, scale = layoutrules.cancel({**MODES, "HeightResizing": 1}, (0.0, 0.0), (1.0, 1.0), ancestors)
    assert scale == pytest.approx(compensation, abs=1e-4)


def _ctx():
    return SimpleNamespace(root=lambda key: None, m_root_scale=(1.0, 1.0))


def _stretching(value: bool | None) -> tuple[dict, dict]:
    node = picture_node("Frame")
    phoenixedit.set_objects(node, "Components", [phoenixedit.component(SCHEMA, STRETCH, "Stretch", 21, VERSIONS)])
    return node, ({} if value is None else {(21, layoutrules.STRETCHED): value})


def test_a_nine_slice_stretches_whole_under_a_scaled_ancestor():
    node, overrides = _stretching(True)
    assert layoutrules.is_stretched(_ctx(), node, overrides, (2.0, 1.0))
    assert not layoutrules.is_stretched(_ctx(), node, overrides, (1.0, 1.0))  # no ancestor scaled: corners kept
    assert not layoutrules.is_stretched(_ctx(), node, _stretching(False)[1], (2.0, 1.0))
    assert not layoutrules.is_stretched(_ctx(), picture_node("Plain"), {}, (2.0, 2.0))


def test_the_windows_stretch_is_not_an_ancestors_scale():
    node, overrides = _stretching(True)
    ctx = SimpleNamespace(root=lambda key: None, m_root_scale=(1.333333, 1.0))
    item = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (16.0, 16.0), nine=(0.25, 0.25, 0.25, 0.25))
    layoutrules.unslice(ctx, item, node, overrides, (1.333333, 1.0))
    assert item.nine == (0.25, 0.25, 0.25, 0.25)
    layoutrules.unslice(ctx, item, node, overrides, (2.666666, 1.0))
    assert item.nine is None
