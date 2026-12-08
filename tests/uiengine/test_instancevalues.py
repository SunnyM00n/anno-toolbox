"""The values an instance is placed with: what its own widget file writes into it, its position and visibility
(layout.md "A file places itself")."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import IMAGE, image_file, image_node, root_node, scene_pictures, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import baseline, layout, uifiles, viewmodels

INNER, OUTER = (str(uuid.uuid5(uuid.NAMESPACE_URL, f"instancevalues-{n}")) for n in ("inner", "outer"))
POSITION, VISIBLE = phoenixedit.BUILTIN["Position"], phoenixedit.BUILTIN["Visible"]


def _inner(writes: dict) -> bytes:
    """A file holding one picture, whose own properties (name -> (type, value)) are written into itself (name ->
    (built-in, part))."""
    root = root_node(INNER)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(image_node("Picture"))
    for name, (kind, value, builtin, part) in writes.items():
        wf.add_property(name, kind, value)
        wf.bind(wf.own(name), wf.end(None, [builtin], part))
    wf.finish("instancevalues-inner")
    return _write("WI", root)


def _outer() -> bytes:
    root = root_node(OUTER)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(template_container("Placed", INNER, pos=(5.0, 7.0, 0.0)))
    wf.finish("instancevalues-outer")
    return _write("WI", root)


def _pictures(tmp_path, writes: dict) -> list:
    return scene_pictures(tmp_path, OUTER, {INNER: _inner(writes), OUTER: _outer()})


def test_a_file_that_writes_one_axis_of_its_position_keeps_the_other_the_instance_stores(tmp_path):
    """The object menu's header, footer and portrait are placed at 0 and move themselves to half the menu's width."""
    assert _pictures(tmp_path, {"Half": ("float", 150.0, POSITION, 2)}) == [(150.0, 7.0)]


def test_a_file_can_hide_itself(tmp_path):
    assert _pictures(tmp_path, {"Shown": ("bool", False, VISIBLE, 1)}) == []


def _alpha(tmp_path, value: float) -> float:
    """The alpha the picture is drawn with when its file writes ``value`` as its own."""
    gen = tmp_path / "game" / phoenix.GENERATED
    gen.mkdir(parents=True)
    (gen / INNER).write_bytes(_inner({"Faded": ("float", value, phoenixedit.BUILTIN["AlphaTint"], 1)}))
    (gen / OUTER).write_bytes(_outer())
    (gen / IMAGE).write_bytes(image_file())
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    frame = layout.place(OUTER, files.root(OUTER), layout.CContext(files, viewmodels.CSamples()))
    (item,) = [i for i in frame.items if i.kind == "image"]
    return item.alpha


def test_a_file_can_fade_itself(tmp_path):
    assert _alpha(tmp_path, 0.5) == 0.5


def test_an_alpha_of_zero_a_file_writes_is_an_animations_start_in_the_design_view(tmp_path):
    assert _alpha(tmp_path, 0.0) == 1.0


def test_a_computed_visibility_stays_over_the_recorded_one_and_is_reported(tmp_path):
    """The picture copies its ``Visible`` into ``ConsiderSize``: the game held it hidden in most recordings, the
    bindings compute it shown. The computed value stays, in both, and the disagreement is noted."""
    root = root_node(INNER)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    picture = image_node("Deco")
    phoenixedit.set_field(picture, "NameCrc", 77)
    wf.add_instance(picture)
    wf.add_property("Shown", "bool", True)
    consider_size = phoenixedit.BUILTIN["ConsiderSize"]
    wf.bind(wf.own("Shown"), wf.end(picture, [VISIBLE]))
    wf.bind(wf.end(picture, [VISIBLE]), wf.end(picture, [consider_size]))
    wf.finish("instancevalues-counted")
    gen = tmp_path / "game" / phoenix.GENERATED
    gen.mkdir(parents=True)
    (gen / INNER).write_bytes(_write("WI", root))
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    ctx = layout.CContext(files, viewmodels.CSamples())
    ctx.m_baseline = baseline.CBaseline({"format": 1, "files": {INNER: {"0000004d": {"v": [False, 100]}}}})
    frame = layout.place(INNER, files.root(INNER), ctx)
    (box,) = frame.boxes.values()
    assert box.is_visible and box.is_counted
    (found,) = ctx.m_conflicts.values()
    assert (found.field, found.computed, found.recorded) == ("visible", True, False)
