"""The UI file rules run before a save, without Qt: a scene that waits on an answer it never gives."""

from __future__ import annotations

import uuid

import pytest
from tests.uiedit import uieditfakes as fakes

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import constructor, saverules
from annotoolbox.uiengine.components import dragdrop

SHOW_IN, SHOW_DONE, HIDE_OUT, OTHER, PARENT = 0x3A000001, 0x3A000002, 0x3A000003, 0x3A000004, 0x3A000005
NAMES = {SHOW_IN: "ShowIn", SHOW_DONE: "ShowIn_Completed", HIDE_OUT: "HideOut", OTHER: "Title", PARENT: "Page"}


def name_of(uid: int) -> str:
    return NAMES.get(uid, "")


class _Files:
    m_schema, m_versions = fakes.SCHEMA, fakes.UIEDIT_VERSIONS

    @staticmethod
    def root(_guid):
        return None  # no widget type file: a type chain is its own GUID only


def _file(*reads: list[int], writes: tuple[list[int], ...] = ()) -> dict:
    """A widget file whose bindings read the data paths ``reads`` and write ``writes`` (each from an own property)."""
    root = fakes.root_node(fakes.OUTER)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    wf.add_property("Flag", "bool")
    for path in reads:
        wf.bind(wf.end(None, path), wf.own("Flag"), phoenixedit.ASSIGN)
    for path in writes:
        wf.bind(wf.own("Flag"), wf.end(None, path), phoenixedit.ASSIGN)
    wf.finish("saverules")
    return root


def test_a_scene_that_reads_show_in_and_never_answers_refuses_the_save():
    found = saverules.findings(_file([SHOW_IN]), name_of)
    assert [(item.rule, item.is_refusal) for item in found] == [("handshake", True)]
    assert found[0].text == tr("ui.save_rule_answer_missing", call="ShowIn", answer="ShowIn_Completed")
    assert saverules.refusals(found) == found


def test_the_answer_in_the_same_data_object_satisfies_it():
    assert saverules.findings(_file([SHOW_IN], writes=([SHOW_DONE],)), name_of) == []


def test_an_answer_under_another_parent_does_not_count():
    root = _file([PARENT, SHOW_IN], writes=([SHOW_DONE],))
    assert len(saverules.findings(root, name_of)) == 1
    assert saverules.findings(_file([PARENT, SHOW_IN], writes=([PARENT, SHOW_DONE],)), name_of) == []


def test_two_reads_of_one_call_are_told_once_and_each_call_has_its_own_answer():
    found = saverules.findings(_file([SHOW_IN], [SHOW_IN], [HIDE_OUT], writes=([SHOW_DONE],)), name_of)
    assert [item.text for item in found] == [
        tr("ui.save_rule_answer_missing", call="HideOut", answer="HideOut_Completed")
    ]


def test_other_reads_and_unknown_names_are_not_handshakes():
    assert saverules.findings(_file([OTHER], [0x3A0000FF]), name_of) == []
    assert saverules.findings(_file([SHOW_IN]), lambda _uid: "") == []  # no field table: nothing is named


LIST_TYPE = "dbcf9d78-ce36-4fd1-aaa9-acba02520297"


def _list_file(items: int, widget_type: str | None = LIST_TYPE) -> dict:
    root = fakes.root_node(fakes.OUTER)
    if widget_type:
        phoenixedit.set_raw(root, "WidgetType", phoenix.ref_bytes("ab6b1e33", widget_type))
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    for number in range(items):
        wf.add_instance(fakes.image_node(f"Item{number}"))
    wf.finish("list")
    return root


@pytest.mark.parametrize("items", [0, 2, 3])
def test_a_list_file_that_places_other_than_one_item_is_warned(items):
    found = saverules.list_item_findings(_Files, _list_file(items))
    assert [(item.rule, item.is_refusal) for item in found] == [("list items", False)]
    assert found[0].text == tr("ui.save_rule_list_items", n=items)


def test_a_list_file_with_one_item_and_a_file_that_is_no_list_pass():
    assert saverules.list_item_findings(_Files, _list_file(1)) == []
    assert saverules.list_item_findings(_Files, _list_file(2, widget_type=None)) == []


def test_a_copy_that_keeps_the_inner_guids_of_its_source_is_warned_once_with_the_count():
    source = _list_file(2)
    copy = _list_file(2)
    shared = saverules.inner_guids(source)
    assert len(shared) == 2 and saverules.inner_guids(copy) == shared  # the same fakes: the same inner GUIDs
    found = saverules.shared_guid_findings(copy, shared)
    assert [(item.rule, item.is_refusal) for item in found] == [("shared guid", False)]
    assert found[0].text == tr("ui.save_rule_shared_guid", n=2, guid=min(shared))


def test_a_file_with_guids_of_its_own_or_only_its_own_file_guid_in_common_is_clean():
    copy = _list_file(2)
    assert saverules.shared_guid_findings(copy, {"00000000-0000-0000-0000-000000000001"}) == []
    own = str(uuid.UUID(bytes_le=copy["guid"]))
    assert own not in saverules.inner_guids(copy)  # a file's own GUID is not an inner one
    assert saverules.shared_guid_findings(copy, {own}) == []


def test_findings_runs_the_rules_whose_inputs_are_given():
    root = _list_file(2)
    assert saverules.findings(root, name_of) == []
    assert [item.rule for item in saverules.findings(root, name_of, _Files)] == ["list items"]
    held = saverules.inner_guids(root)
    assert [item.rule for item in saverules.findings(root, name_of, _Files, held)] == ["list items", "shared guid"]


ITEM_SOCKET, CARGO = 0x5436AD22, 0x57391B56  # halo.DragType values
DRAG_COMPONENT, ZONE_COMPONENT = 0x70000001, 0x70000002


def _drag_file(*, drags: tuple[int, ...] = (), zones: tuple[int, ...] = ()) -> dict:
    """A widget file whose instances store a drag type per source and an allowed type per drop zone."""
    root = fakes.root_node(fakes.OUTER)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    for number, (property_id, component, value) in enumerate(
        [(dragdrop.D_TYPE, DRAG_COMPONENT, v) for v in drags] + [(dragdrop.Z_ALLOWED, ZONE_COMPONENT, v) for v in zones]
    ):
        node = wf.add_instance(fakes.image_node(f"Piece{number}"))
        stored = phoenixedit.property_value(fakes.SCHEMA, [component, property_id], "u32", value, fakes.UIEDIT_VERSIONS)
        phoenixedit.set_objects(node, "PropertyValues", [stored])
    wf.finish("drag")
    return root


def test_a_drop_zone_whose_type_no_source_offers_is_warned_and_never_refused():
    root = _drag_file(drags=(ITEM_SOCKET,), zones=(CARGO,))
    found = saverules.drop_zone_findings(root, saverules.drag_types(root))
    assert [(item.rule, item.is_refusal) for item in found] == [("drop zone", False)]
    assert found[0].text == tr("ui.save_rule_drop_type", type="0x57391B56")


def test_a_zone_the_project_offers_a_source_for_passes_whether_the_source_is_here_or_in_another_file():
    root = _drag_file(drags=(ITEM_SOCKET,), zones=(ITEM_SOCKET,))
    assert saverules.drop_zone_findings(root, saverules.drag_types(root)) == []
    zones_only = _drag_file(zones=(CARGO,))
    elsewhere = saverules.drag_types(_drag_file(drags=(CARGO,)))
    assert saverules.drop_zone_findings(zones_only, elsewhere) == []
    assert len(saverules.drop_zone_findings(zones_only, [])) == 1


def test_the_invalid_type_is_nobodys_to_offer_or_to_take():
    root = _drag_file(drags=(dragdrop.INVALID,), zones=(dragdrop.INVALID,))
    assert saverules.drag_types(root) == []
    assert saverules.drop_zone_findings(root, []) == []


def test_findings_asks_about_drop_zones_only_given_what_the_project_offers():
    root = _drag_file(zones=(CARGO,))
    assert saverules.findings(root, name_of) == []
    assert [item.rule for item in saverules.findings(root, name_of, offered_drags=[])] == ["drop zone"]


@pytest.mark.parametrize("names", [None, name_of])
def test_the_constructor_runs_the_baseline_rules_only_when_it_is_given_the_names(names):
    data = constructor.written(fakes.SCHEMA, _file([SHOW_IN]), fakes.UIEDIT_VERSIONS)
    extension = [lambda _files, _data: ["from an extension"]]
    found = constructor.saved_problems(extension, _Files, data, names)
    assert found[0] == "from an extension"
    assert (len(found) == 2) is (names is not None)
