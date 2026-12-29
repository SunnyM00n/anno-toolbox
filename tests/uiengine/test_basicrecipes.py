"""The label, list item and text field recipes and the focus checks, on the real schema of the tests: the recipes are well
formed, build files the reader loads again and carry the tags of the read; the checks find a field the pad cannot reach and a
focus asked of a field that is not shown."""

from __future__ import annotations

import pytest
from tests.uiedit import uieditfakes as fakes

from annotoolbox.formats import phoenixedit, phoenixfields, phoenixread
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import basicrecipes, bindings, focuschecks, recipes

PICTURE = fakes.IMAGE


def _build(name: str) -> dict:
    recipe = basicrecipes.catalogue()[name]
    params = {"picture": PICTURE} if recipe.params else {}
    data = recipes.build(recipe, fakes.SCHEMA, fakes.UIEDIT_VERSIONS, params, lambda key: fakes.OUTER)
    return phoenixread.load(data, fakes.SCHEMA).m_root


@pytest.mark.parametrize("name", basicrecipes.NAMES)
def test_a_basic_recipe_is_well_formed_and_every_step_says_why(name):
    recipe = basicrecipes.catalogue()[name]
    assert recipes.problems(recipe) == []
    assert all(step.reason for step in recipe.steps)


@pytest.mark.parametrize("name", ["label", "listitem"])
def test_the_label_and_the_list_item_are_inferred_throughout(name):
    assert {step.tag for step in basicrecipes.catalogue()[name].steps} == {recipes.INFERRED}


def test_a_label_has_a_label_and_a_line_property_bound_to_its_text():
    root = _build("label")
    kinds = [node.get("schema_type") for node in phoenixedit.walk(root)]
    assert "41a404e5" in kinds
    assert len(bindings.read(root).bindings) == 1


def test_a_list_item_has_a_background_picture_and_a_text_line():
    root = _build("listitem")
    kinds = [node.get("schema_type") for node in phoenixedit.walk(root)]
    assert "c19f99dd" in kinds and "41a404e5" in kinds


def _root(*, event: bool, focus: bool) -> dict:
    root = fakes.root_node(fakes.OUTER)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    if event:
        wf.add_property("Go", "event")
    wf.finish("focus")
    if focus:
        made = phoenixedit.component(fakes.SCHEMA, focuschecks.FOCUS_TEMPLATE, "Focus", 1, fakes.UIEDIT_VERSIONS)
        phoenixedit.set_objects(root, "Components", [made])
    return root


def test_a_file_that_takes_input_and_has_no_focus_component_is_told_so():
    root = _root(event=True, focus=False)
    assert focuschecks.takes_input(root) and not focuschecks.has_focus(root)
    assert focuschecks.problems(root) == [tr("ui.focus_missing")]


def test_a_file_with_the_focus_component_or_no_input_passes():
    assert focuschecks.problems(_root(event=True, focus=True)) == []
    assert focuschecks.problems(_root(event=False, focus=False)) == []


TEXT_FIELD_TYPE = "9e09a49e-9a9d-4ce5-a9ac-fa0ae0ab67de"
FOCUS_ID, SCALING_ID = 0x7FAE13AE, 0x7BCB967B


def test_the_text_field_is_the_engines_text_field_type_with_the_three_children_it_looks_up_by_name():
    root = _build("textfield")
    assert phoenixfields.get(root, "WidgetType") == TEXT_FIELD_TYPE
    names = [
        phoenixedit.object_name(node)
        for node in phoenixedit.walk(root)
        if node.get("schema_type") in ("c19f99dd", "41a404e5")
    ]
    assert names == ["ui_selection", "ui_caret", "ui_textInput"]  # 117's layer order; the label on top
    assert sorted(phoenixfields.get(each, "UniqueId") for each in phoenixedit.objects(root, "Components")) == sorted(
        [FOCUS_ID, SCALING_ID]
    )


def test_the_text_field_binds_the_displayed_text_both_ways_and_the_plane_to_the_label():
    root = _build("textfield")
    found = bindings.read(root).bindings
    assert sorted(binding.op_name for binding in found) == ["Assign", "TwoWayAssign"]
    two_way = next(binding for binding in found if binding.op_name == "TwoWayAssign")
    assert two_way.sources[0].ids == [0x320336B3] and two_way.targets[0].ids == [phoenixedit.BUILTIN["Text"]]


def test_an_install_without_the_two_way_operator_leaves_that_binding_out():
    versions = {key: value for key, value in fakes.UIEDIT_VERSIONS.items() if key != "bba41a31"}
    recipe = basicrecipes.catalogue()["textfield"]
    data = recipes.build(recipe, fakes.SCHEMA, versions, {"picture": PICTURE}, lambda key: fakes.OUTER)
    assert [b.op_name for b in bindings.read(phoenixread.load(data, fakes.SCHEMA).m_root).bindings] == ["Assign"]


def test_the_text_fields_tags_say_what_was_read_and_what_only_the_files_agree_on():
    steps = basicrecipes.catalogue()["textfield"].steps
    tags = {(step.op, step.what.get("name")): step.tag for step in steps}
    assert tags[("root", None)] == "read" and tags[("instance", "ui_caret")] == "read"
    assert tags[("component", "Focus")] == recipes.CARRIED and tags[("component", "UIScaling")] == recipes.CARRIED
    assert "5 of 6" in next(step.reason for step in steps if step.what.get("name") == "Focus")
    assert "4 of 6" in next(step.reason for step in steps if step.what.get("name") == "UIScaling")


def _request_file(*, own_visible: bool = False, shared: bool = False, other_id: bool = False) -> dict:
    root = fakes.root_node(fakes.OUTER)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    field = wf.add_instance(fakes.image_node("Field"))
    wf.add_property("Show", "bool")
    target = wf.end(field, [0x71C8510E if other_id else focuschecks.REQUEST_FOCUS])
    visible = wf.end(field, [focuschecks.VISIBLE])
    if own_visible:
        wf.bind(visible, target, phoenixedit.ASSIGN)
    else:
        wf.bind(wf.own("Show"), target, phoenixedit.ASSIGN)
    if shared:
        wf.bind(wf.own("Show"), wf.end(field, [focuschecks.VISIBLE]), phoenixedit.ASSIGN)
    wf.finish("request")
    return root


def test_a_focus_asked_of_a_field_with_nothing_tying_it_to_being_shown_is_told_so():
    root = _request_file()
    assert focuschecks.unshown_requests(root) == 1 and focuschecks.problems(root) == [tr("ui.focus_not_shown")]


def test_a_focus_that_follows_the_fields_own_visible_or_the_source_that_shows_it_passes():
    assert focuschecks.unshown_requests(_request_file(own_visible=True)) == 0
    assert focuschecks.unshown_requests(_request_file(shared=True)) == 0


def test_the_components_and_game_objects_request_focus_are_not_the_one_checked():
    assert focuschecks.unshown_requests(_request_file(other_id=True)) == 0
