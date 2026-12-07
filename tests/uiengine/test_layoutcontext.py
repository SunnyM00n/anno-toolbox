"""What placing takes from its context besides the file: the window's height for the Fixed cancel modes and the
UI scale option for ``UIScaling`` (docs/ui/117/layout.md)."""

from __future__ import annotations

import uuid

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import arrange_files, picture_node, root_node, template_container

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.uiengine import elements, layout, layoutcontext, loaders

UI_SCALING = "b94942af-232e-4c8a-b0a6-32d8db10afe8"
FILE = str(uuid.uuid5(uuid.NAMESPACE_URL, "fixed"))


def _value(path: list[int], code: int, value) -> dict:
    node = phoenixedit.new_object(SCHEMA, "2df5f3e4", versions=VERSIONS)
    phoenixedit.set_field(node, "PropertyIdPath", path)
    phoenixedit.set_raw(node, "Value", phoenix.boxed(code, value))
    return node


def _placed_width(tmp_path, height_px: float) -> float:
    root = root_node(FILE)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(picture_node("Bar", WidthResizing=1))
    wf.finish("fixed")
    files = arrange_files(tmp_path, **{FILE: root})
    ctx = layout.CContext(files)
    ctx.m_window_height_px = height_px
    frame = layout.place(FILE, files.root(FILE), ctx)
    (bar,) = [e for e in elements.tree(files.root(FILE)).walk() if e.name == "Bar"]
    box = frame.boxes[id(bar.node)]
    return layout.bounds(box.matrix, *box.size)[2]


def test_a_fixed_width_is_in_the_windows_pixels(tmp_path):
    """``WidthResizing`` 1 divides by the ancestors' product with the window's stretch: the letterbox's bars are 0.75
    as wide in the reference at 2560 x 1440 (layout.md "Position, anchor and pivot")."""
    assert _placed_width(tmp_path / "a", 0.0) == 64.0
    assert _placed_width(tmp_path / "b", 1440.0) == 48.0


def test_a_placing_gives_its_stored_current_enum_value(tmp_path):
    """An enum loader's placing that no binding feeds shows the child of the value it stores, not the first."""
    ctx = layout.CContext(arrange_files(tmp_path))
    node = template_container("Loader", FILE)
    phoenixedit.set_field(node, "CurrentEnumValue", 1424078888)
    assert ctx.values(node)[(loaders.CURRENT_ENUM_VALUE,)] == 1424078888
    bare = template_container("Bare", FILE)
    assert (loaders.CURRENT_ENUM_VALUE,) not in ctx.values(bare)


def test_ui_scaling_gives_the_option_within_its_range(tmp_path):
    files = arrange_files(tmp_path)
    node = picture_node("Scaled")
    phoenixedit.set_objects(node, "Components", [phoenixedit.component(SCHEMA, UI_SCALING, "Scale", 51, VERSIONS)])
    ctx = layout.CContext(files)
    assert ctx.values(node)[(51, layoutcontext.SCALING_FACTOR)] == 1.0  # the default option, as the dumps hold it
    ctx = layout.CContext(files, m_ui_scaling=1.5)
    phoenixedit.set_objects(node, "PropertyValues", [_value([51, layoutcontext.MAX_FACTOR], 0x1000, 1.15)])
    assert ctx.values(node)[(51, layoutcontext.SCALING_FACTOR)] == pytest.approx(1.15)
    phoenixedit.set_objects(node, "PropertyValues", [_value([51, layoutcontext.SCALING_FACTOR], 0x1000, 8.2)])
    ctx.forget()
    assert ctx.values(node)[(51, layoutcontext.SCALING_FACTOR)] == pytest.approx(
        8.2
    )  # a stored factor is the instance's own
