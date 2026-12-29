"""What a UI file already holds that an edit must not repeat (``uiengine.docnames``, with the edits of ``uidoc`` that
use it): GUIDs, UniqueIds and names stay unique over a save and a reopen, a group's copy takes a template of its own,
a binding into a group takes the game's path, a file never places itself, and the older layouts' undo is whole."""

from __future__ import annotations

import zlib

import pytest
from tests.uiedit.uieditfakes import INNER, TAB_ELEMENT, WIDGET, scene_file, template_container
from tests.uiengine.docfakes import add_group, history_doc

from annotoolbox.formats import phoenixedit, phoenixread
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import bindings, docnames, elements, groupcopy, operators, uidoc, uifiles

SCENE = "testscene"  # the ``ui_tree`` fixture's scene


def _doc(ui_tree, key: str = WIDGET, data: bytes | None = None) -> uidoc.CUiDoc:
    files = uifiles.CUiFiles(ui_tree)
    return uidoc.CUiDoc(files, key, data or files.read(key))


def _reopened(doc: uidoc.CUiDoc) -> uidoc.CUiDoc:
    """The file as a session that saved it and opened it again meets it: the same bytes, a counter at 0."""
    return uidoc.CUiDoc(doc.m_files, doc.m_key, doc.to_bytes())


def _named(doc: uidoc.CUiDoc, name: str) -> elements.SElement:
    return next(e for e in elements.tree(doc.m_root).walk() if e.name == name)


def _guids(doc: uidoc.CUiDoc) -> list[bytes]:
    return [node["guid"] for node in phoenixedit.walk(doc.m_root) if node.get("guid")]


def test_a_copy_made_after_a_reopen_has_a_guid_the_file_does_not_hold(ui_tree):
    doc = _doc(ui_tree)
    doc.duplicate(_named(doc, "Picture"))
    again = _reopened(doc)
    again.duplicate(_named(again, "Picture"))  # the counter restarted: the same salt, the same GUID as the first copy
    guids = _guids(again)
    assert len(guids) == len(set(guids)) and len(guids) == len(_guids(doc)) + 1
    assert phoenixread.load(again.to_bytes(), again.m_files.m_schema).m_root  # the file still reads


def test_a_new_object_after_a_reopen_takes_a_guid_nobody_has(ui_tree):
    doc = _doc(ui_tree)
    first = doc.new_instance("image", "Extra")
    doc.add_instance(_named(doc, tr("ui.template")), first, "Extra")
    again = _reopened(doc)
    second = again.new_instance("image", "Extra")
    again.add_instance(_named(again, tr("ui.template")), second, "Extra")
    guids = _guids(again)
    assert len(guids) == len(set(guids)) and first["guid"] != second["guid"]


def test_a_component_and_an_effect_added_again_after_a_reopen_get_unique_ids(ui_tree):
    doc = _doc(ui_tree)
    caption = _named(doc, "Caption").node
    doc.add_component(caption, TAB_ELEMENT, "Tab")
    doc.add_effect(caption, TAB_ELEMENT, "Glow")
    again = _reopened(doc)
    caption = _named(again, "Caption").node
    again.add_component(caption, TAB_ELEMENT, "Tab")
    again.add_effect(caption, TAB_ELEMENT, "Glow")
    ids = [
        int(fields.get(item, "UniqueId"))
        for field in ("Components", "Effects")
        for item in phoenixedit.objects(caption, field)
    ]
    assert len(ids) == 4 and len(set(ids)) == 4


def test_a_free_id_is_the_stable_one_and_a_taken_one_is_salted_until_free():
    stable = phoenixedit.unique_id(0x70000000, "a", "b")
    assert docnames.unused_id(0x70000000, set(), "a", "b") == stable
    salted = docnames.unused_id(0x70000000, {stable}, "a", "b")
    assert salted not in {stable} and salted == docnames.unused_id(0x70000000, {stable}, "a", "b")
    assert docnames.unused_id(0x70000000, {stable, salted}, "a", "b") not in {stable, salted}


def test_names_stay_unique_over_paste_duplicate_add_and_rename(ui_tree):
    doc = _doc(ui_tree)
    top = _named(doc, tr("ui.template"))
    picture = _named(doc, "Picture")
    first, second = doc.duplicate(picture), doc.duplicate(picture)
    doc.add_instance(top, doc.new_instance("image", "Picture"), "Picture")  # an added one named like a present one
    doc.rename(_named(doc, "Caption").node, "Picture")
    names = [e.name for e in elements.tree(doc.m_root).walk() if e.kind != "template"]
    assert len(names) == len(set(names)) and "Picture" in names
    assert phoenixedit.object_name(first) == "Picture_copy" and phoenixedit.object_name(second) == "Picture_copy_2"
    assert {"Picture_2", "Picture_3"} <= set(names)
    for node in (first, second):
        assert int(fields.get(node, "NameCrc")) == zlib.crc32(phoenixedit.object_name(node).encode())
    doc.rename(first, "Picture_copy")  # its own name again: nothing to avoid
    assert phoenixedit.object_name(first) == "Picture_copy"


def test_a_name_that_only_its_crc_holds_is_taken_too(ui_tree):
    doc = _doc(ui_tree)
    node = _named(doc, "Picture").node
    phoenixedit.set_field(node, phoenixedit.NAME_FIELD, "")  # a layout that stores the crc only
    assert docnames.unique_name(doc.m_root, "Picture") == "Picture_2"
    assert docnames.unique_name(doc.m_root, "Free") == "Free"


def test_copying_a_group_copies_its_template_with_fresh_guids(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    group = add_group(doc)
    before = doc.to_bytes()
    copy = doc.duplicate(_named(doc, "Box"))
    templates = elements.groups_of(doc.m_root)
    assert len(templates) == 2 and fields.get(copy, "GroupTemplate") in templates  # a template of its own
    assert fields.get(copy, "GroupTemplate") != fields.get(group, "GroupTemplate")
    tree = elements.tree(doc.m_root)
    shown = [[child.name for child in e.children] for e in tree.children if e.kind == "group"]
    assert shown == [["InGroup"], ["InGroup"]]  # the editor shows the copy's picture, not an empty group
    guids = _guids(doc)
    assert len(guids) == len(set(guids))
    assert phoenixread.load(doc.to_bytes(), doc.m_files.m_schema).m_root
    doc.m_undo.undo()
    assert doc.to_bytes() == before


def test_a_pasted_group_carries_its_template_into_another_file(ui_tree):
    source = _doc(ui_tree, SCENE, scene_file())
    add_group(source)
    held = groupcopy.held(source.m_root, _named(source, "Box").node)
    target = _doc(ui_tree)
    node = target.clone_fresh(_named(source, "Box").node, "paste")
    templates = groupcopy.renew(target, node, held)
    phoenixedit.adopt(target.m_decoder, source.m_decoder, node)
    for template in templates:
        phoenixedit.adopt(target.m_decoder, source.m_decoder, template)
    target.add_instance(_named(target, tr("ui.template")), node, "Box", templates)
    inside = _named(target, "Box")
    assert [child.name for child in inside.children] == ["InGroup"]
    assert len(elements.groups_of(target.m_root)) == 1 and fields.get(node, "GroupTemplate") in elements.groups_of(
        target.m_root
    )
    assert phoenixread.load(target.to_bytes(), target.m_files.m_schema).m_root


def test_a_group_whose_template_the_clip_lacks_keeps_its_reference(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    group = add_group(doc)
    node = doc.clone_fresh(group, "paste")
    assert groupcopy.renew(doc, node, {}) == []
    assert fields.get(node, "GroupTemplate") == fields.get(group, "GroupTemplate")


def test_a_binding_into_a_group_takes_the_path_the_game_takes(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    add_group(doc)
    box, inner = _named(doc, "Box"), _named(doc, "InGroup")
    assert inner.groups_above == (box.guid,) and box.groups_above == ()
    doc.add_property("Shown", 0, 0x100, False)
    visible = phoenixedit.BUILTIN["Visible"]
    spec = bindings.SEndSpec("path", inner.guid, (visible,), via=inner.groups_above)
    doc.add_binding([bindings.SEndSpec("own", name="Shown")], [spec], operators.ASSIGN)
    doc.add_binding([bindings.SEndSpec("own", name="Shown")], [bindings.SEndSpec("path", inner.guid, (phoenixedit.BUILTIN["AlphaTint"],), via=inner.groups_above)], operators.ASSIGN)  # fmt: skip
    graph = bindings.read(doc.m_root)
    ends = [end for binding in graph.bindings for end in binding.targets]
    assert [end.steps for end in ends] == [[(bindings.GROUP, box.guid), (bindings.CHILD, inner.guid)]] * 2
    assert len(bindings.objects(doc.m_root, bindings.DATA_OBJECTS)) == 1  # the second reuses the path
    assert graph.reaching({box.guid}) == graph.bindings  # removing the group takes both
    plain = bindings.SEndSpec("path", inner.guid, (visible,))  # without the groups: the child's own path
    assert bindings.CEditor(doc.m_root, doc.new).data_object(plain.instance) == 1


def test_a_container_cannot_place_the_file_that_holds_it_or_one_that_places_that_file(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    panel = _named(doc, "Panel").node
    before = doc.to_bytes()
    with pytest.raises(ValueError):
        doc.set_field(panel, "Template", SCENE)  # itself
    doc.m_files.m_users = {SCENE: [(WIDGET, "Host")]}  # WIDGET places SCENE
    with pytest.raises(ValueError):
        doc.set_field(panel, "Template", WIDGET)
    assert doc.to_bytes() == before and not doc.dirty
    doc.set_field(panel, "Template", INNER)  # a file nobody cycles through
    assert fields.get(panel, "Template") == INNER


def test_a_dropped_or_pasted_container_that_would_cycle_is_refused_before_it_is_added(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    doc.m_files.m_users = {SCENE: [(WIDGET, "Host")]}
    node = doc.new_instance("container", "Placed")
    fields.set_value(node, "Template", WIDGET)
    before = doc.to_bytes()
    with pytest.raises(ValueError):
        doc.add_instance(_named(doc, tr("ui.template")), node, "Placed")
    with pytest.raises(ValueError):
        doc.refuse_cycles(node)
    assert doc.to_bytes() == before and "Placed" not in [e.name for e in elements.tree(doc.m_root).walk()]


def test_another_template_drops_the_values_given_to_the_old_ones_properties_and_undo_brings_them_back(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    panel = _named(doc, "Panel").node
    value = doc.new("2df5f3e4")
    phoenixedit.set_field(value, "PropertyIdPath", [0x10000001])
    doc.change("give a value", [panel], lambda: phoenixedit.set_objects(panel, "PropertyValues", [value]))
    before = doc.to_bytes()
    doc.set_field(panel, "Template", INNER)
    assert phoenixedit.objects(panel, "PropertyValues") == [] and fields.get(panel, "Template") == INNER
    doc.m_undo.undo()
    assert doc.to_bytes() == before and phoenixedit.objects(panel, "PropertyValues") == [value]
    doc.set_field(panel, "Template", WIDGET)  # the same file again: the values stay
    assert phoenixedit.objects(panel, "PropertyValues") == [value]


def test_a_plain_container_places_nothing_and_carries_no_component_of_the_one_it_was_copied_from(ui_tree):
    doc = _doc(ui_tree, SCENE, scene_file())
    shipped = template_container("Shipped", INNER)
    for name in ("Tab", "Other"):
        component = phoenixedit.component(doc.m_schema, TAB_ELEMENT, name, docnames.unused_id(0x70000000, set(), name))
        doc.register(component)
        phoenixedit.set_objects(shipped, "Components", [*phoenixedit.objects(shipped, "Components"), component])
    doc.register(shipped)
    doc.change("add a shipped one", [doc.m_root], lambda: phoenixedit.set_objects(doc.m_root, "WidgetInstances",
               [shipped, *phoenixedit.objects(doc.m_root, "WidgetInstances")]))  # fmt: skip
    plain = doc.new_instance("container", "Plain")
    assert doc.m_copied_from == SCENE  # a copy of the first container this file has
    assert phoenixedit.get_ref(plain, "Template") is None and phoenixedit.objects(plain, "Components") == []
    assert phoenixedit.objects(plain, "PropertyValues") == []
    assert phoenixedit.objects(shipped, "Components") != []  # the original stays as it was


def test_a_custom_property_of_a_name_the_file_has_is_refused_and_ids_stay_unique_after_a_reopen(ui_tree):
    doc = _doc(ui_tree)
    with pytest.raises(ValueError, match="Title"):
        doc.add_property("Title", 4, fields.STRING, "again")  # the file's Title
    assert not doc.dirty
    first = doc.add_property("Extra", 4, fields.STRING, "")
    again = _reopened(doc)
    with pytest.raises(ValueError):
        again.add_property("Extra", 4, fields.STRING, "")
    second = again.add_property("Other", 4, fields.STRING, "")
    ids = [bindings.property_info(p)["uid"] for p in bindings.custom_properties(again.m_root)]
    assert len(ids) == len(set(ids)) == 3 and first in ids and second in ids


def test_undoing_a_binding_edit_in_the_history_editions_layout_restores_the_file_byte_for_byte(tmp_path):
    doc = history_doc(tmp_path)
    caption = _named(doc, "Caption")
    doc.add_property("Title", 4, 0x1700, "Hello")
    title = bindings.property_info(bindings.custom_properties(doc.m_root)[0])["uid"]
    own = bindings.SEndSpec("path", None, (title,))  # these games read an own property as a path on the widget itself
    text, shown = phoenixedit.BUILTIN["Text"], phoenixedit.BUILTIN["Visible"]
    doc.add_binding([own], [bindings.SEndSpec("path", caption.guid, (text,))], operators.ASSIGN)
    doc.add_binding([own], [bindings.SEndSpec("path", caption.guid, (shown,))], operators.ASSIGN)
    made = doc.to_bytes()
    nodes = doc.binding_nodes()
    for name in (bindings.CONTAINERS, bindings.DATA_OBJECTS):  # the layout keeps these under names of its own
        listed = bindings.objects(doc.m_root, name)
        assert listed and all(any(node is other for other in nodes) for node in listed)
    doc.remove_binding(bindings.read(doc.m_root).bindings[0].node)
    assert doc.to_bytes() != made
    doc.m_undo.undo()
    assert doc.to_bytes() == made
