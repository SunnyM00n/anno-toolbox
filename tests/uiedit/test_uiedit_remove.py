"""Removing an instance in the UI editor: the bindings that reach through it, the animation tracks on it and the end
indices every other binding and track keeps (a group's children are reached by a path through the group)."""

from __future__ import annotations

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import (
    COMPONENT,
    OTHER_COMPONENT,
    PROP,
    WIDGET,
    animated_file,
    component_file,
    route_through,
    set_value,
    widget_file,
)

from annotoolbox.formats import phoenixedit, phoenixread
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uiengine import bindings, elements, innerrefs, uidoc, uifiles


def _animated_instances(root: dict) -> list[str | None]:
    """The instance each animation track animates, by following its end to the data object's last GUID."""
    graph_ends = bindings.read(root).ends
    return [graph_ends[int(fields.get(t, bindings.TRACK_INDEX))].instance for t in bindings.track_nodes(root)]


def test_removing_an_instance_removes_what_reaches_through_it_and_keeps_the_rest_whole(ui_tree):
    files = uifiles.CUiFiles(ui_tree)
    doc = uidoc.CUiDoc(files, WIDGET, animated_file())
    top = elements.tree(doc.m_root)
    panel = next(e for e in top.walk() if e.name == "Panel")
    other = next(e for e in top.walk() if e.name == "Other")
    route_through(doc, panel.guid)
    before = doc.to_bytes()

    assert doc.remove(panel) == 1  # Child's binding: its end passes Panel, though its last step is Child
    out = phoenixread.load(doc.to_bytes(), SCHEMA)
    graph = bindings.read(out.m_root)
    assert [[e.instance for e in b.targets] for b in graph.bindings] == [[other.guid]]
    assert _animated_instances(out.m_root) == [other.guid]  # Panel's track went; Other's follows its end's new place
    assert all(panel.guid not in (g for _m, g in end.steps) for end in graph.ends)
    objs = bindings.objects(out.m_root, bindings.DATA_OBJECTS)
    assert all(
        int(fields.get(pc, bindings.DATA_INDEX)) < len(objs)
        for pc in bindings.objects(out.m_root, "PropertyContainers")
    )
    assert all(panel.guid not in (g for _m, g in bindings._steps(obj)) for obj in objs)
    used = [int(fields.get(pc, "UseCount")) for pc in bindings.objects(out.m_root, "PropertyContainers")]
    assert used == [1, 1]  # Other's binding end and Other's track end, each used once
    assert innerrefs.errors(innerrefs.check(out.m_root)) == []  # what the save would let through
    while doc.m_undo.undo() is not None:
        pass
    assert doc.to_bytes() == before  # the tracks, the animation and the data objects come back too


def _component_doc(ui_tree) -> tuple[uidoc.CUiDoc, dict[str, elements.SElement]]:
    doc = uidoc.CUiDoc(uifiles.CUiFiles(ui_tree), WIDGET, component_file())
    return doc, {element.name: element for element in elements.tree(doc.m_root).walk()}


def test_a_file_with_components_values_and_tracks_is_whole(ui_tree):
    doc, _named = _component_doc(ui_tree)
    assert doc.to_bytes() == doc.m_original and innerrefs.check(doc.m_root, doc.once_held) == []


def test_removing_a_component_takes_the_bindings_tracks_and_values_on_its_properties(ui_tree):
    doc, named = _component_doc(ui_tree)
    panel, button = named["Panel"], named["Button"]
    before = doc.to_bytes()
    (component,) = phoenixedit.objects(panel.node, "Components")
    doc.remove_object(panel.node, "Components", component)

    assert (
        phoenixedit.objects(panel.node, "Components") == [] and phoenixedit.objects(panel.node, "PropertyValues") == []
    )
    graph = bindings.read(doc.m_root)
    assert [[e.instance for e in b.targets] for b in graph.bindings] == [[button.guid]]  # Button's stays
    assert _animated_instances(doc.m_root) == [button.guid]  # the track on the component's property went
    assert innerrefs.errors(innerrefs.check(doc.m_root, doc.once_held)) == []
    while doc.m_undo.undo() is not None:
        pass
    assert doc.to_bytes() == before  # the component, its binding, track, end and value are back


def test_removing_an_effect_does_the_same_as_a_component(ui_tree):
    doc, named = _component_doc(ui_tree)
    panel = named["Panel"]
    effect = doc.new("15a03701")
    phoenixedit.set_field(effect, "UniqueId", COMPONENT)  # an effect named by the id the path starts with
    phoenixedit.set_objects(panel.node, "Components", [])
    phoenixedit.set_objects(panel.node, "Effects", [effect])
    doc.remove_object(panel.node, "Effects", effect)
    assert phoenixedit.objects(panel.node, "PropertyValues") == [] and len(bindings.read(doc.m_root).bindings) == 1


def test_removing_an_instance_takes_the_values_other_instances_hold_on_it(ui_tree):
    doc, named = _component_doc(ui_tree)
    button, info = named["Button"], named["Info"]
    before = doc.to_bytes()
    assert doc.remove(button) == 1  # its binding; the track on it goes too
    assert phoenixedit.objects(info.node, "PropertyValues") == []  # the infotip's value naming its button
    assert innerrefs.errors(innerrefs.check(doc.m_root, doc.once_held)) == []
    while doc.m_undo.undo() is not None:
        pass
    assert doc.to_bytes() == before  # the value is back with the button


def test_a_value_naming_an_instance_of_the_removed_group_itself_stays_with_it(ui_tree):
    doc, named = _component_doc(ui_tree)
    panel, info = named["Panel"], named["Info"]
    guid = fields.get(phoenixedit.objects(info.node, "PropertyValues")[0], "Value")[1]
    set_value(
        panel.node, [OTHER_COMPONENT, PROP], (fields.ID, guid)
    )  # on the instance that goes: nothing to undo for it
    doc.remove(panel)
    assert len(phoenixedit.objects(info.node, "PropertyValues")) == 1  # the button is still there


def test_a_paste_into_another_file_drops_the_values_that_name_the_source_files_instances(ui_tree):
    source, named = _component_doc(ui_tree)
    target = uidoc.CUiDoc(uifiles.CUiFiles(ui_tree), WIDGET, widget_file())
    copy = source.clone_fresh(named["Info"].node, "paste")
    assert target.drop_foreign_refs([copy], source.m_root) == 1  # the infotip's button is not in the other file
    assert phoenixedit.objects(copy, "PropertyValues") == []
    again = source.clone_fresh(named["Info"].node, "paste")
    assert source.drop_foreign_refs([again], source.m_root) == 0  # in its own file the button is still there
    assert len(phoenixedit.objects(again, "PropertyValues")) == 1
