"""The by-name pass without Qt: the texts, pictures and sounds a file writes by value, from the widgets' own fields and from
the values a container gives, and the filter to those the game holds."""

from __future__ import annotations

from tests.uiedit import uieditfakes as fakes

from annotoolbox.formats import phoenixedit, phoenixfields
from annotoolbox.uiengine import byname


def _root_with(*nodes: dict) -> dict:
    root = fakes.root_node(fakes.OUTER)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    for node in nodes:
        wf.add_instance(node)
    wf.finish("by name")
    return root


def test_a_picture_named_by_id_is_found_once_with_the_widget_that_holds_it():
    root = _root_with(fakes.picture_node("Face", DynamicImageId="img-1"), fakes.picture_node("Plain"))
    assert byname.found_in(root, "ref") == [byname.SByName(byname.PICTURE, "img-1", "ref", "Face")]


def test_values_a_container_gives_for_a_text_a_picture_and_a_sound_are_found():
    box = fakes.template_container("Box", fakes.INNER)
    fakes.set_value(box, [byname.LOCALIZATION_ID], (phoenixfields.STRING, "A010 D068 1398 4305"))
    fakes.set_value(box, [byname.IMAGE_ID], (phoenixfields.STRING, "img-2"))
    fakes.set_value(box, [0x1234, byname.SOUND_GUID], (phoenixfields.STRING, "77"))
    found = {(each.kind, each.value, each.where) for each in byname.found_in(_root_with(box), "ref")}
    assert found == {
        (byname.TEXT, "A010 D068 1398 4305", "Box"),
        (byname.PICTURE, "img-2", "Box"),
        (byname.SOUND, "77", "Box"),
    }


def test_only_the_names_the_game_holds_are_kept_and_counted_once_per_kind():
    names = [
        byname.SByName(byname.TEXT, "a", "r", "x"),
        byname.SByName(byname.TEXT, "a", "r", "y"),
        byname.SByName(byname.PICTURE, "p", "r"),
        byname.SByName(byname.PICTURE, "q", "r"),
    ]
    kept = byname.of_the_game(names, lambda name: name.value != "q")
    assert byname.counts(kept) == {byname.TEXT: 1, byname.PICTURE: 1, byname.SOUND: 0}
