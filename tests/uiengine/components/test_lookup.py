"""The components in the engine's bindings: a computed value between what is written and what is stored."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import image_node, root_node, scene_pictures
from tests.uiedit.uieditfakes import ui_file_bytes as _write
from tests.uiengine.components.componentfakes import with_components

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine.components import mathcomponent

SCENE = str(uuid.uuid5(uuid.NAMESPACE_URL, "componentlookup-scene"))
MATH = 0x71000040
POSITION = phoenixedit.BUILTIN["Position"]


def _file(is_on_root: bool) -> bytes:
    """A picture whose x is the square of an own value, through a ``Math`` component on the picture (or the file)."""
    root = root_node(SCENE)
    source, picture = image_node("Source"), image_node("Picture")
    holder = root if is_on_root else source
    with_components(holder, ("243b4a0e", MATH))
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(source)
    wf.add_instance(picture)
    wf.add_property("Value", "float", 7.0)
    end = None if is_on_root else source
    wf.bind(wf.own("Value"), wf.end(end, [MATH, mathcomponent.VALUE]))
    wf.bind(wf.end(end, [MATH, mathcomponent.SQUARE]), wf.end(picture, [POSITION], 2))
    wf.finish("componentlookup")
    return _write("WI", root)


def test_a_binding_reads_what_a_component_of_a_widget_computes(tmp_path):
    assert (49.0, 0.0) in scene_pictures(tmp_path, SCENE, {SCENE: _file(False)})


def test_a_binding_reads_what_a_component_of_the_file_itself_computes(tmp_path):
    assert (49.0, 0.0) in scene_pictures(tmp_path, SCENE, {SCENE: _file(True)})
