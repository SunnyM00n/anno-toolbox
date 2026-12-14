"""The hit test of 117's UI [E], read from the program (docs/ui/117/input.md "The hit test"): alpha is never asked, a
hidden widget and a widget with a ``Scale`` axis of 0 take no input nor does what lies under them, a point must lie in
every box above a widget, a ``HitArea`` of none is never hit and cuts a container's children off, and a container
joins the result only after a child was hit."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, IMAGE, image_file, image_node, root_node, template_container, ui_file_bytes
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiengine.components.interactionfakes import child_of, frame_of, hit

from annotoolbox.formats import phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import arrange, layout, playinput, playstate, uifiles, viewmodels
from annotoolbox.uiengine.components import hitarea
from annotoolbox.uiengine.layouttypes import SPaint

TOP, PART = (str(uuid.uuid5(uuid.NAMESPACE_URL, n)) for n in ("hittest-top", "hittest-part"))


def _placed(tmp_path, change, bind=None):
    """A file that places ``PART`` (one picture) as ``Covered``; ``change(node)`` edits that instance and
    ``bind(wf, node)`` binds it. Its frame."""
    root = root_node(TOP)
    covered = template_container("Covered", PART)
    change(covered)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(covered)
    if bind is not None:
        bind(wf, covered)
    wf.finish("hittest-top")
    part = root_node(PART)
    inner = phoenixedit.CWidgetFile(SCHEMA, part, versions=VERSIONS)
    inner.add_instance(image_node("Face"))
    inner.finish("hittest-part")
    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    for key, data in ((TOP, ui_file_bytes("WI", root)), (PART, ui_file_bytes("WI", part)), (IMAGE, image_file())):
        (gen / key).write_bytes(data)
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    return layout.place(TOP, files.root(TOP), layout.CContext(files, viewmodels.CSamples()))


def _names(hits) -> list[str]:
    return [h.element.name for h in hits]


def _inside_covered(frame) -> tuple[float, float]:
    face = next(p for p in frame.picks if p.element.name == "Face")
    return layout.apply(face.matrix, face.size[0] / 2, face.size[1] / 2)


def test_alpha_is_never_asked(tmp_path):
    frame = _placed(tmp_path, lambda node: phoenixedit.set_field(node, "AlphaTint", 0.0))
    assert _names(playinput.under(frame, *_inside_covered(frame))) == ["Covered"]


def test_a_hidden_widget_and_what_it_holds_take_no_input(tmp_path):
    frame = _placed(tmp_path, lambda node: phoenixedit.set_field(node, "Visible", False))
    assert frame.hits == [] and frame.picks == []


@pytest.mark.parametrize("axes", [(0.0, 1.0, 1.0), (1.0, 0.0, 1.0), (5e-8, 1.0, 1.0)])
def test_a_scale_axis_of_zero_takes_no_input_nor_its_subtree(tmp_path, axes):
    frame = _placed(tmp_path, lambda node: phoenixedit.set_field(node, "Scale", axes))
    assert frame.hits == []
    assert frame.picks and all(p.is_cut for p in frame.picks)  # the design view still picks them


SCALE = phoenixedit.BUILTIN["Scale"]


def test_a_zero_the_design_view_drops_does_not_cut_the_input(tmp_path):
    """The layout draws a widget whose scale an input's 0 wrote (the game feeds it at run time): so does the input."""

    def bind(wf, node):
        wf.add_property("Width", "float", 0.0)
        wf.bind(wf.own("Width"), wf.end(node, [SCALE], 2))

    frame = _placed(tmp_path, lambda node: None, bind)
    assert _names(frame.hits) == ["Covered"]


def test_a_zero_a_flag_chose_cuts_the_input_in_the_design_view_too(tmp_path):
    def bind(wf, node):
        wf.add_property("IsShown", "bool", False)
        wf.bind([wf.constant("float", 0.0), wf.own("IsShown")], wf.end(node, [SCALE], 2), "e6623aa6")

    frame = _placed(tmp_path, lambda node: None, bind)
    assert frame.hits == [] and all(p.is_cut for p in frame.picks)


def test_a_stored_scale_of_zero_with_a_written_size_takes_input(tmp_path):
    size = phoenixedit.BUILTIN["Size"]

    def bind(wf, node):
        wf.add_property("Box", "vec2", (40.0, 20.0))
        wf.bind(wf.own("Box"), wf.end(node, [size]))

    frame = _placed(tmp_path, lambda node: phoenixedit.set_field(node, "Scale", (0.0, 0.0, 1.0)), bind)
    assert _names(frame.hits) == ["Covered"]


def test_a_small_scale_still_takes_input(tmp_path):
    frame = _placed(tmp_path, lambda node: phoenixedit.set_field(node, "Scale", (1e-3, 1.0, 1.0)))
    assert _names(frame.hits) == ["Covered"]


def test_a_child_is_reached_only_inside_every_box_above_it():
    child = hit("Child", at=(0.0, 0.0), size=(100.0, 100.0))

    def under_boxes(*boxes):
        return playstate.SHit(child.matrix, child.size, child.trail, None, child.element, {}, (), boxes)

    elsewhere = ((1.0, 0.0, 0.0, 1.0, 500.0, 500.0), (10.0, 10.0))
    covering = ((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (200.0, 200.0))
    assert not playinput.is_reached(under_boxes(elsewhere), 50.0, 50.0)  # in its own box, outside the one above
    assert not playinput.is_reached(under_boxes(covering, elsewhere), 50.0, 50.0)  # every box above counts
    assert playinput.is_reached(under_boxes(covering), 50.0, 50.0)


def _record(kid_values, paint=None, kind="container"):
    element = SimpleNamespace(kind=kind, template="t", node={"fields": []}, name="Area", guid="g")
    kid = SimpleNamespace(element=element, overrides=kid_values, slot=SimpleNamespace(size=(10.0, 10.0)))
    placer = SimpleNamespace(m_frame=layout.SFrame((100.0, 100.0)), m_trail=())
    scope = SimpleNamespace(m_slot=None)
    cuts = playstate.record(placer, kid, scope, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (), paint)
    return placer.m_frame, cuts


def test_a_hit_area_of_none_is_never_hit_and_cuts_off_the_children(monkeypatch):
    monkeypatch.setattr(arrange, "components", lambda node: {hitarea.GUID: 7})
    frame, cuts = _record({(7, hitarea.SHAPE): hitarea.NONE})
    assert cuts and frame.hits == [] and [p.is_cut for p in frame.picks] == [True]
    below = SPaint(is_cut=cuts)  # what its children are placed with
    frame, cuts = _record({}, below)
    assert frame.hits == []  # a child of the area is no hit either
    frame, cuts = _record({(7, hitarea.SHAPE): hitarea.RECT})
    assert not cuts and len(frame.hits) == 1


def test_a_container_joins_the_result_only_after_a_child_was_hit():
    parent = hit("Parent")
    elsewhere = child_of(hit("Parent", at=(500.0, 500.0)))
    elsewhere = playstate.SHit(elsewhere.matrix, elsewhere.size, (*parent.trail, ("Other", None)), None,
                               elsewhere.element, {}, ())  # fmt: skip
    assert playinput.under(layout.SFrame((1920.0, 1080.0), hits=[parent]), 50.0, 50.0) == []
    assert playinput.under(layout.SFrame((1920.0, 1080.0), hits=[parent], picks=[elsewhere]), 50.0, 50.0) == []
    assert playinput.under(frame_of(parent), 50.0, 50.0) == [parent]


def test_children_come_after_their_container_and_the_last_drawn_is_asked_first():
    parent = hit("Parent")
    first, second = hit("First", parent=parent.trail), hit("Second", parent=parent.trail)
    found = playinput.under(frame_of(parent, first, second), 50.0, 50.0)
    assert found == [parent, first, second]  # draw order: the container first, its children after
    assert list(reversed(found)) == [second, first, parent]  # asked last to first: the container after its children
