"""The stateless placing rules: the cancel modes against the game's compensations, and a nine-slice that a scaled
ancestor turns off (docs/ui/117/layout.md)."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import image_node, picture_node, root_node, scene_pictures
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenixedit
from annotoolbox.uicore.drawlist import EMaskMode, SClip, SDrawItem
from annotoolbox.uiengine import layoutrules

LAYERS = str(uuid.uuid5(uuid.NAMESPACE_URL, "layoutrules-layers"))
VISIBLE = phoenixedit.BUILTIN["Visible"]
STRETCH = "630a2417-7ec8-47a3-bfc1-7265f2c859b5"
MODES = {"AnchorPoint": 0, "XRepositioning": 0, "YRepositioning": 0, "WidthResizing": 0, "HeightResizing": 0,
         "AspectRatio": 0}  # fmt: skip


@pytest.mark.parametrize(
    ("ancestors", "compensation"),
    [((1.333333, 1.333333), (1.0, 0.75)), ((3.433854, 1.297222), (1.0, 0.7709)), ((1.333333, 1.267593), (1.0, 0.7889))],
)
def test_height_resizing_fixed_divides_by_the_ancestors_on_its_own_axis(ancestors, compensation):
    """The letterbox's ``Bottom`` (the running game at 2560 x 1440, 6593 x 1401 and 2560 x 1369): the game's compensation is one
    over the ancestors' product on y, and x keeps its scale (1,269 of 1,269 placings with a resizing mode)."""
    _, scale = layoutrules.cancel({**MODES, "HeightResizing": 1}, (0.0, 0.0), (1.0, 1.0), ancestors)
    assert scale == pytest.approx(compensation, abs=1e-4)


def _ctx():
    return SimpleNamespace(root=lambda key: None, m_root_scale=(1.0, 1.0))


def _stretching(is_stretched: bool | None) -> tuple[dict, dict]:
    node = picture_node("Frame")
    phoenixedit.set_objects(node, "Components", [phoenixedit.component(SCHEMA, STRETCH, "Stretch", 21, VERSIONS)])
    return node, ({} if is_stretched is None else {(21, layoutrules.STRETCHED): is_stretched})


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


def _layers(tmp_path, bound: dict, mask: dict | None = None) -> list:
    """Two pictures at x 1 and 2 in a file, ``bound`` (picture name -> built-in, kind, value) written by its
    bindings; ``mask``: fields of the first picture. The x of what is drawn, in draw order."""
    root = root_node(LAYERS)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    nodes = {"First": image_node("First", (1.0, 0.0, 0.0)), "Second": image_node("Second", (2.0, 0.0, 0.0))}
    for name, value in (mask or {}).items():
        phoenixedit.set_field(nodes["First"], name, value)
    phoenixedit.set_field(nodes["Second"], "c90bf7fc", True)
    for node in nodes.values():
        wf.add_instance(node)
    for name, (builtin, kind, value) in bound.items():
        wf.add_property(name + "Value", kind, value)
        wf.bind(wf.own(name + "Value"), wf.end(nodes[name], [builtin]))
    wf.finish("layoutrules-layers")
    return [x for x, _y in scene_pictures(tmp_path, LAYERS, {LAYERS: _write("WI", root)})]


def test_a_zindex_a_binding_writes_sorts_the_draw_order(tmp_path):
    zindex = phoenixedit.BUILTIN["ZIndex"]
    assert _layers(tmp_path, {"First": (zindex, "int", 3)}) == [2.0, 1.0]


def test_an_undrawn_intersecting_mask_hides_what_it_covers(tmp_path):
    """The game hides the covered widgets (clipping-and-masks.md "Visibility rules"); it used to show them unclipped."""
    assert _layers(tmp_path, {"First": (VISIBLE, "bool", False)}, {"MaskMode": 1}) == []


def test_an_undrawn_additive_mask_has_no_effect(tmp_path):
    assert _layers(tmp_path, {"First": (VISIBLE, "bool", False)}, {"MaskMode": 3}) == [2.0]


def _piece(x: float, width: float, mode: EMaskMode) -> SClip:
    return SClip((1.0, 0.0, 0.0, 1.0, x, 10.0), (width, 20.0), mode=mode)


def test_a_files_mask_mode_numbers_map_to_the_draw_lists_modes():
    """1 is an alias of 7; a number no rule knows intersects, as it did before the modes were neutral."""
    modes = {1: EMaskMode.INTERSECTS, 7: EMaskMode.INTERSECTS, 5: EMaskMode.UNION_OPENS, 3: EMaskMode.UNION_CLOSES}
    for number, mode in modes.items():
        assert layoutrules.mask_mode_of(picture_node("Mask", MaskMode=number)) is mode
    assert layoutrules.mask_mode_of(picture_node("Mask", MaskMode=9)) is EMaskMode.INTERSECTS
    assert layoutrules.mask_mode_of(picture_node("Mask")) is EMaskMode.INTERSECTS


def test_the_pieces_between_a_mode_5_and_a_mode_3_mask_add_up():
    """The construction menu's panel mask: bottom (5), middle (7), top (3), side by side; intersected they cover
    nothing."""
    outer = _piece(0.0, 500.0, EMaskMode.INTERSECTS)
    chain = [
        outer,
        _piece(100.0, 24.0, EMaskMode.UNION_OPENS),
        _piece(124.0, 100.0, EMaskMode.INTERSECTS),
        _piece(224.0, 24.0, EMaskMode.UNION_CLOSES),
    ]
    joined = layoutrules.joined(chain)
    assert joined[0] is outer and len(joined) == 2
    assert (joined[1].matrix[4], joined[1].matrix[5], joined[1].size) == (100.0, 10.0, (148.0, 20.0))
    assert joined[1].pieces == tuple(chain[1:])  # the shapes themselves, not their bounds, are what cuts
    assert layoutrules.joined(chain[:3]) == chain[:3]  # not closed yet
    closing = layoutrules.joined([outer, _piece(0.0, 1.0, EMaskMode.UNION_CLOSES)])[1]
    assert closing.mode is EMaskMode.UNION_CLOSES  # nothing opened it: left as it is
