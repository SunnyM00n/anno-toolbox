"""The object loader's rules the editor warns about (uiengine/loaders): a child with no game object class is never
built, of two children of one class only one is."""

from __future__ import annotations

from tests.uiedit.uieditfakes import scene_instance

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.uiengine import elements, loaders

CLASS_A = "27f16e62-1ff8-4c02-aa1d-5d60fc751f36"
CLASS_B = "37f16e62-1ff8-4c02-aa1d-5d60fc751f36"


def _child(name: str, template: str | None = None) -> elements.SElement:
    node = scene_instance("0f561333", name)
    if template:
        phoenixedit.set_raw(node, "GameObjectTemplate", phoenix.ref_bytes("ab6b1e33", template))
    return elements.SElement(node, "container")


def test_children_of_different_classes_are_no_problem():
    assert loaders.object_loader_problems([_child("a", CLASS_A), _child("b", CLASS_B)]) == []
    assert loaders.object_loader_problems([]) == []


def test_a_child_with_no_class_is_one_the_game_never_builds():
    (found,) = loaders.object_loader_problems([_child("a", CLASS_A), _child("mask")])
    assert (found.child, found.is_unclassed, found.template) == ("mask", True, None)


def test_a_second_child_of_one_class_is_named_and_the_first_is_not():
    found = loaders.object_loader_problems([_child("first", CLASS_A), _child("second", CLASS_A), _child("b", CLASS_B)])
    assert [(each.child, each.is_unclassed, each.template) for each in found] == [("second", False, CLASS_A)]


def test_an_object_loader_file_gets_a_row_for_each_unclassed_and_doubled_child():
    from tests.uiedit.uieditfakes import root_node

    from annotoolbox.uiengine import phoenixsource

    root = root_node("11111111-1111-1111-1111-111111111111")
    phoenixedit.set_raw(root, "WidgetType", phoenix.ref_bytes("ab6b1e33", "f521d20f-0000-0000-0000-000000000000"))
    kids = [_child("mask").node, _child("first", CLASS_A).node, _child("second", CLASS_A).node]
    phoenixedit.set_objects(root, "WidgetInstances", kids)
    files = type("Files", (), {"root": lambda self, key: None})()
    rows = phoenixsource.loader_findings(files, root)
    assert [row.signature for row in rows] == [("loader", "mask"), ("loader", "second")]
    assert phoenixsource.loader_findings(files, root_node("22222222-2222-2222-2222-222222222222")) == []
