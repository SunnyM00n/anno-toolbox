"""What a file's ends and defaults lead to around it (uiengine/crossrefs): a Self path into a component the root lacks is
an error, the rest warnings, and a file in order has no finding."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import picture_node, root_node, template_container

from annotoolbox.formats import phoenixedit
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uiengine import crossrefs, innerrefs

PARENT = str(uuid.uuid5(uuid.NAMESPACE_URL, "cross-parent"))
CHILD = str(uuid.uuid5(uuid.NAMESPACE_URL, "cross-child"))
TEMPLATE = "01e5a43d-a90d-4d06-b7a9-f42b90d658ab"
COMPONENT = 0x70000001
POSITION = phoenixedit.BUILTIN["Position"]
TEXT = phoenixedit.BUILTIN["Text"]


def _file(key: str = PARENT) -> tuple[dict, phoenixedit.CWidgetFile]:
    root = root_node(key)
    return root, phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)


def _codes(issues) -> list[tuple[str, str]]:
    return [(issue.level, issue.code) for issue in issues]


def _nothing(_key: str):
    return None


def test_a_self_path_into_a_component_the_root_lacks_is_an_error_and_with_it_is_not():
    root, wf = _file()
    wf.add_property("Flag", "float", 0.0)
    wf.bind(wf.end(None, [COMPONENT, 0x20000001]), wf.own("Flag"))
    wf.finish("cross-self")
    assert _codes(crossrefs.check(root, _nothing)) == [(innerrefs.ERROR, "self_component")]
    phoenixedit.set_objects(root, "Components", [phoenixedit.component(SCHEMA, TEMPLATE, "Own", COMPONENT, VERSIONS)])
    assert crossrefs.check(root, _nothing) == []


def test_a_default_of_another_type_than_the_property_declares_is_a_warning():
    root, wf = _file()
    wf.add_property("Count", "float", 0.0)
    wf.finish("cross-default")
    assert crossrefs.check(root, _nothing) == []
    prop = phoenixedit.objects(root, "18b0dff0")[0]
    fields.set_value(prop, "DefaultValue", (fields.STRING, "x"))
    assert _codes(crossrefs.check(root, _nothing)) == [(innerrefs.WARNING, "default_type")]


def test_an_assignment_between_kinds_of_value_is_a_warning_and_a_number_into_a_float_is_not():
    root, wf = _file()
    picture = picture_node("Pic")
    wf.add_instance(picture)
    wf.add_property("Flag", "bool", False)
    wf.add_property("Width", "int", 0)
    wf.bind(wf.own("Flag"), wf.end(picture, [POSITION]))  # a flag into a vector
    wf.bind(wf.own("Width"), wf.end(picture, [POSITION], 2))  # a whole number into a float axis
    wf.finish("cross-types")
    issues = crossrefs.check(root, _nothing)
    assert _codes(issues) == [(innerrefs.WARNING, "end_types")] and dict(issues[0].params)["n"] == 0


def test_a_built_in_the_instance_does_not_have_and_a_property_the_placed_file_lacks_are_warnings():
    child, inner = _file(CHILD)
    inner.add_property("Left", "float", 0.0)
    inner.finish("cross-child")
    root, wf = _file()
    held = template_container("Held", CHILD, (0.0, 0.0, 0.0))
    wf.add_instance(held)
    picture = picture_node("Pic")
    wf.add_instance(picture)
    wf.add_property("Mine", "float", 0.0)
    wf.add_property("Words", "string", "")
    wf.bind(wf.end(held, [inner.m_unique_ids["Left"]]), wf.own("Mine"))  # declared: fine
    wf.bind(wf.end(held, [0x10000999]), wf.own("Mine"))  # not declared by the placed file
    wf.bind(wf.end(picture, [TEXT]), wf.own("Words"))  # a picture has no Text
    wf.finish("cross-parent")
    codes = _codes(crossrefs.check(root, {CHILD: child}.get))
    assert codes == [(innerrefs.WARNING, "end_property"), (innerrefs.WARNING, "end_builtin")]
    assert [issue.text() for issue in crossrefs.check(root, {CHILD: child}.get)]  # every code has its text
    assert _codes(crossrefs.check(root, _nothing)) == [(innerrefs.WARNING, "end_builtin")]  # the file is not known
