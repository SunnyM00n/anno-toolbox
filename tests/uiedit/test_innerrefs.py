"""The check of a widget file's or a scene's references to itself (uiengine/innerrefs): clean files give nothing, the
shape the owner's broken file had (a group removed with only the bindings on it, the animation tracks left on indices
that moved) is found, the editor's save refuses it and ``mod lint`` reports it as U07."""

from __future__ import annotations

import uuid

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import (
    GEN,
    PROP,
    UIEDIT_VERSIONS,
    WIDGET,
    animated_file,
    component_file,
    outer_file,
    route_through,
    scene_file,
    scene_instance,
    set_value,
    ui_file_bytes,
    widget_file,
)
from tests.uiengine.docfakes import add_group

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, phoenixwrite
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.mod import modlint
from annotoolbox.uiengine import bindings, elements, innerrefs, uidoc, uifiles

CODES = (innerrefs.ERROR, innerrefs.INFO)


def _codes(issues) -> list[str]:
    return sorted(issue.code for issue in issues)


def _doc(ui_tree, data: bytes | None = None) -> uidoc.CUiDoc:
    return uidoc.CUiDoc(uifiles.CUiFiles(ui_tree), WIDGET, data or animated_file())


def _remove_node_only(doc: uidoc.CUiDoc, name: str) -> None:
    """The editor's old removal: the instance goes, with nothing that names it."""
    holder = doc.m_root
    kept = [n for n in phoenixedit.objects(holder, "WidgetInstances") if phoenixedit.object_name(n) != name]
    phoenixedit.set_objects(holder, "WidgetInstances", kept)


def test_files_that_are_whole_give_no_finding_and_a_round_trip_keeps_it(ui_tree):
    for data in (widget_file(), scene_file(), outer_file(), animated_file()):
        assert innerrefs.check_bytes(data, SCHEMA) == []
    doc = _doc(ui_tree)
    assert doc.to_bytes() == doc.m_original and innerrefs.check(doc.m_root) == []
    again = phoenixread.load(phoenixwrite.save(phoenixread.load(doc.m_original, SCHEMA)), SCHEMA)
    assert innerrefs.check(again.m_root) == []


def test_other_files_are_not_checked_and_a_file_that_does_not_decode_is_an_error():
    assert innerrefs.check_bytes(b"PHXTS" + bytes(30), SCHEMA) == []  # a text style
    (issue,) = innerrefs.check_bytes(b"PHXWI" + bytes(3), SCHEMA)
    assert issue.level == innerrefs.ERROR and issue.code == "unreadable"


def test_a_group_removed_with_only_its_own_bindings_is_found(ui_tree):
    doc = _doc(ui_tree)
    route_through(doc, next(e for e in elements.tree(doc.m_root).walk() if e.name == "Panel").guid)
    _remove_node_only(doc, "Panel")
    issues = innerrefs.check(doc.m_root)
    assert {"binding_path", "data_object", "track_instance"} <= set(_codes(issues))
    assert all(issue.level == innerrefs.ERROR for issue in issues)
    assert all(issue.text() and issue.english() for issue in issues)  # both texts exist and fill their places


def test_the_editors_removal_leaves_nothing_to_find(ui_tree):
    doc = _doc(ui_tree)
    panel = next(e for e in elements.tree(doc.m_root).walk() if e.name == "Panel")
    route_through(doc, panel.guid)
    doc.remove(panel)
    assert innerrefs.check(doc.m_root) == []


def test_an_animation_track_on_the_wrong_end_is_found(ui_tree):
    doc = _doc(ui_tree)
    first, second = bindings.track_nodes(doc.m_root)
    index = int(fields.get(second, bindings.TRACK_INDEX))
    phoenixedit.set_field(first, bindings.TRACK_INDEX, index + 1)  # the end after: a binding's, a Text property
    codes = _codes(innerrefs.check(doc.m_root))
    assert "track_property" in codes or "use_count" in codes
    assert "use_count" in codes  # the use counts no longer add up either
    phoenixedit.set_field(first, bindings.TRACK_INDEX, 9999)
    assert "track_end" in _codes(innerrefs.check(doc.m_root))


def test_an_end_past_the_ends_and_a_container_past_the_data_objects_are_found(ui_tree):
    doc = _doc(ui_tree)
    binding = bindings.objects(doc.m_root, bindings.BINDINGS)[0]
    fields.set_value(binding, bindings.SOURCES, [500])
    pc = bindings.objects(doc.m_root, bindings.CONTAINERS)[0]
    phoenixedit.set_field(pc, bindings.DATA_INDEX, 77)
    assert {"binding_end", "container_data"} <= set(_codes(innerrefs.check(doc.m_root)))


def test_a_path_into_a_placed_widget_is_not_followed_and_an_orphaned_group_is_only_info(ui_tree):
    doc = _doc(ui_tree, outer_file())  # places the inner file twice: a path may go on in the placed file
    assert innerrefs.check(doc.m_root) == []
    group = phoenixedit.new_object(SCHEMA, "2f208351", guid=uuid.uuid4().bytes_le, versions=UIEDIT_VERSIONS)
    phoenixedit.set_objects(doc.m_root, "Groups", [group])  # no instance shows it
    (issue,) = innerrefs.check(doc.m_root)
    assert issue.level == innerrefs.INFO and issue.code == "orphan_group"
    assert innerrefs.errors([issue]) == []


def test_the_save_refuses_a_file_with_an_error_and_says_what(qt, ui_tree, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")

    from annotoolbox.suite.settings import CSettings
    from annotoolbox.suite.widgets import dialogs
    from annotoolbox.uiedit import uiwindow

    window = uiwindow.CUiWindow(CSettings(workspace=str(tmp_path / "ws"), project=str(tmp_path / "proj")))
    window.m_is_layout_synchronous = True
    window._opened("anno117", "", uiwindow._CGame("anno117", ui_tree, None))
    shown: list[tuple] = []
    monkeypatch.setattr(dialogs, "show_error", lambda *args: shown.append(args))
    window.open_file(WIDGET)
    saved = tmp_path / "proj" / "ui-edits" / "anno117" / GEN / WIDGET
    doc = window.doc
    route_through(doc, next(e for e in elements.tree(doc.m_root).walk() if e.kind == "image").guid)
    _remove_node_only(doc, "Picture")  # the shape of the broken file
    assert window.save() is False and not saved.exists()
    assert len(shown) == 1
    details = shown[0][-1].lower()
    assert "data object" in details and "binding" in details
    assert all(shown[0][2:5])  # what it was, why, what to do
    doc.m_undo.mark_clean()
    window.close()
    qt.processEvents()


def test_mod_lint_reports_a_broken_file_as_u07_without_the_install_and_a_whole_one_not(tmp_path):
    root = phoenixedit.new_object(
        SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=uuid.UUID(WIDGET).bytes_le, is_root=True, versions=UIEDIT_VERSIONS
    )
    node = scene_instance("0f561333", "Lonely")
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=UIEDIT_VERSIONS)
    wf.add_instance(node)
    wf.add_property("Title", "string", "x")
    wf.bind(wf.own("Title"), wf.end(node, [phoenixedit.BUILTIN["Text"]]))
    wf.finish("lint")
    whole = ui_file_bytes("WI", root)
    folder = tmp_path / GEN
    folder.mkdir(parents=True)
    (folder / WIDGET).write_bytes(whole)
    assert "U07" not in {f.code for f in modlint.lint_mod(tmp_path).findings}
    phoenixedit.set_objects(root, "WidgetInstances", [])  # the instance goes, its binding stays
    (folder / WIDGET).write_bytes(ui_file_bytes("WI", root))
    found = [f for f in modlint.lint_mod(tmp_path).findings if f.code == "U07"]
    assert found and WIDGET in found[0].where


def _component_doc(ui_tree) -> tuple[uidoc.CUiDoc, dict[str, elements.SElement]]:
    doc = uidoc.CUiDoc(uifiles.CUiFiles(ui_tree), WIDGET, component_file())
    return doc, {element.name: element for element in elements.tree(doc.m_root).walk()}


def test_a_component_taken_off_without_what_is_on_it_is_found(ui_tree):
    doc, named = _component_doc(ui_tree)
    assert innerrefs.check(doc.m_root, doc.once_held) == []
    phoenixedit.set_objects(named["Panel"].node, "Components", [])  # the old removal: the component alone
    assert {"end_component", "value_component"} <= set(_codes(innerrefs.check(doc.m_root)))


def test_a_value_naming_an_instance_that_is_gone_is_found_by_its_path_or_by_what_the_file_held(ui_tree):
    doc, named = _component_doc(ui_tree)
    _remove_node_only(doc, "Button")
    assert "value_missing" in _codes(innerrefs.check(doc.m_root))  # a component's value naming no object of the file
    other = named["Info"].node
    phoenixedit.set_objects(other, "PropertyValues", [])
    gone = str(uuid.UUID(bytes_le=named["Button"].node["guid"]))
    set_value(other, [0x30000001], (fields.ID, gone))  # a custom property's value: its path says nothing
    assert "value_missing" not in _codes(innerrefs.check(doc.m_root))
    assert "value_missing" in _codes(innerrefs.check(doc.m_root, doc.once_held))  # the file held it when opened
    set_value(other, [0x30000002], (fields.ID, str(uuid.uuid4())))  # an asset's id was never an instance: fine
    assert _codes(innerrefs.check(doc.m_root, doc.once_held)).count("value_missing") == 1


def test_a_group_instance_without_its_template_and_two_sharing_one_are_found(ui_tree):
    doc = _doc(ui_tree)
    first, second = add_group(doc, "One"), add_group(doc, "Two")
    picture = next(e for e in elements.tree(doc.m_root).walk() if e.name == "InGroup" and e.parent.name == "Two")
    phoenixedit.set_name(picture.node, "InGroupToo")  # the helper names both pictures alike; a file's names are unique
    assert innerrefs.check(doc.m_root) == []
    template = fields.get(first, "GroupTemplate")
    phoenixedit.set_raw(second, "GroupTemplate", phoenix.ref_bytes("2f208351", template))
    assert "group_shared" in _codes(innerrefs.check(doc.m_root))
    phoenixedit.set_objects(doc.m_root, "Groups", [])
    assert "group_template" in _codes(innerrefs.check(doc.m_root))


def test_repeated_names_guids_and_unique_ids_are_found(ui_tree):
    doc, named = _component_doc(ui_tree)
    panel, button = named["Panel"].node, named["Button"].node
    phoenixedit.set_name(button, "Panel")
    assert "name_repeated" in _codes(innerrefs.check(doc.m_root))
    button["guid"] = panel["guid"]
    assert "guid_repeated" in _codes(innerrefs.check(doc.m_root))
    (component,) = phoenixedit.objects(panel, "Components")
    phoenixedit.set_objects(panel, "Components", [component, component])
    assert "uid_repeated" in _codes(innerrefs.check(doc.m_root))


def test_a_placing_instances_values_are_not_read_against_its_own_components(ui_tree):
    doc = _doc(ui_tree, outer_file())  # First and Second place the inner file: their ids belong to it
    placing = next(e for e in elements.tree(doc.m_root).walk() if e.name == "First").node
    set_value(placing, [0x7ABCDEF0, PROP], (fields.FLOAT, 1.0))
    assert innerrefs.check(doc.m_root) == []


def test_every_text_exists_in_both_languages_and_fills_its_places():
    from annotoolbox.infra import i18n

    for code in innerrefs.TEXTS:
        issue = innerrefs.SIssue(
            innerrefs.ERROR,
            code,
            tuple(
                (k, "x")
                for k in (
                    "n",
                    "index",
                    "count",
                    "guid",
                    "uid",
                    "owner",
                    "name",
                    "animation",
                    "wanted",
                    "found",
                    "stored",
                    "error",
                    "used",
                    "kind",
                    "source",
                    "target",
                )
            ),
        )
        assert "{" not in issue.english() and issue.english() != innerrefs.TEXTS[code]
        for language in ("en", "de"):
            assert innerrefs.TEXTS[code] in i18n.load_catalog(language)


def _track_file(property_id: int, track_type: str) -> bytes:
    """A widget file with a picture and a track of ``track_type`` on its built-in property ``property_id``."""
    root = phoenixedit.new_object(
        SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=uuid.UUID(WIDGET).bytes_le, is_root=True, versions=UIEDIT_VERSIONS
    )
    image = scene_instance("c19f99dd", "Picture")
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=UIEDIT_VERSIONS)
    wf.add_instance(image)
    end = wf.end(image, [property_id])
    wf.finish("track")
    track = phoenixedit.new_object(SCHEMA, track_type, versions=UIEDIT_VERSIONS)
    phoenixedit.set_field(track, bindings.TRACK_INDEX, end[1])
    phoenixedit.set_field(wf.m_containers[end[1]], "UseCount", 1)
    animation = phoenixedit.new_object(SCHEMA, "b03e911f", guid=bytes(range(16)), versions=UIEDIT_VERSIONS)
    phoenixedit.set_objects(animation, "Tracks", [track])
    phoenixedit.set_objects(root, "AnimationInstances", [animation])
    return ui_file_bytes("WI", root)


def test_a_track_is_read_against_the_property_only_where_the_editor_knows_its_type():
    shipped = 0x80000050  # UVApplyRotationAfterScale: Anno 1800's own files animate it with a bool track
    assert innerrefs.check_bytes(_track_file(shipped, "7ab8a12e"), SCHEMA) == []
    visible = phoenixedit.BUILTIN["Visible"]  # a known bool: a float track on it is wrong
    assert _codes(innerrefs.check_bytes(_track_file(visible, "e613cfd0"), SCHEMA)) == ["track_property"]
    assert innerrefs.check_bytes(_track_file(visible, "7ab8a12e"), SCHEMA) == []


def _broken_bytes(ui_tree) -> bytes:
    """The file as an older Toolbox wrote it: a binding and a track on a removed instance."""
    doc = _doc(ui_tree)
    _remove_node_only(doc, "Panel")
    return phoenixwrite.save(doc.m_decoder)  # the tree as it is: no tracked edit, which ``to_bytes`` would skip


def test_an_edit_is_refused_only_for_the_errors_it_made(ui_tree, monkeypatch):
    pytest.importorskip("PySide6")
    from annotoolbox.suite.widgets import dialogs
    from annotoolbox.uiedit import problems

    shown: list[tuple] = []
    monkeypatch.setattr(dialogs, "show_error", lambda *args: shown.append(args))
    doc = _doc(ui_tree, _broken_bytes(ui_tree))
    assert innerrefs.errors(doc.opened_issues)  # it comes broken
    assert problems.refuse_save(None, doc) is False  # not refused: kept as it is, said once
    assert len(shown) == 1 and shown[0][2].startswith(doc.m_key)
    problems.refuse_save(None, doc)
    assert len(shown) == 1  # not said again for the same file
    doc.move(next(e for e in elements.tree(doc.m_root).walk() if e.name == "Other").node, (1.0, 2.0, 0.0))
    assert problems.refuse_save(None, doc) is False  # the old problems are not made new by an edit elsewhere
    # an edit that breaks one more thing is refused
    _remove_node_only(doc, "Other")
    assert problems.refuse_save(None, doc) is True
    assert len(shown) == 2 and shown[1][2].startswith(doc.m_key)


def test_the_save_refuses_a_self_path_into_a_component_the_root_lacks(ui_tree, monkeypatch):
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.suite.widgets import dialogs
    from annotoolbox.uiedit import problems

    shown: list[tuple] = []
    monkeypatch.setattr(dialogs, "show_error", lambda *args: shown.append(args))
    window = SimpleNamespace(game=SimpleNamespace(m_files=SimpleNamespace(root=lambda key: None)))
    doc = _doc(ui_tree)
    assert problems.refuse_save(window, doc) is False and problems.cross_issues(window, doc.m_root) == []
    one = bindings.SEndSpec("constant", value=(fields.FLOAT, 1.0), ptype=3)
    self_path = bindings.SEndSpec("path", None, (0x70000099, 0x20000001))  # the root's own, no such component
    doc.add_binding([one], [self_path], bindings.operators.ASSIGN)
    assert problems.refuse_save(window, doc) is True
    assert "self_component" in [issue.code for issue in problems.cross_issues(window, doc.m_root)]
    assert shown and "whole scene" in shown[-1][-1]


def test_the_phoenix_source_checks_list_what_the_open_file_leads_to_as_reference_findings(ui_tree, monkeypatch):
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.uiengine import framecheck, phoenixsource

    for name in ("frame_findings", "overlap_findings", "recorded_findings"):
        monkeypatch.setattr(framecheck, name, lambda *args: [])  # the layout's checks are not under test
    doc = _doc(ui_tree)
    files = SimpleNamespace(root=lambda key: None)
    assert phoenixsource.frame_checks(None, files, doc.m_key, None, doc.m_root) == []
    one = bindings.SEndSpec("constant", value=(fields.FLOAT, 1.0), ptype=3)
    self_path = bindings.SEndSpec("path", None, (0x70000099, 0x20000001))  # the root's own, no such component
    doc.add_binding([one], [self_path], bindings.operators.ASSIGN)
    found = phoenixsource.frame_checks(None, files, doc.m_key, None, doc.m_root)
    assert [row.check for row in found] == ["reference"] and found[0].message
    assert phoenixsource.frame_checks(None, files, doc.m_key, None) == []  # without the root there is nothing to follow


def test_introduced_counts_each_old_error_once_and_ignores_where_it_moved():
    old = innerrefs.SIssue(innerrefs.ERROR, "use_count", (("index", 3), ("stored", 2), ("n", 0)))
    moved = innerrefs.SIssue(innerrefs.ERROR, "use_count", (("index", 2), ("stored", 2), ("n", 0)))
    other = innerrefs.SIssue(innerrefs.ERROR, "data_object", (("n", 1), ("guid", "g"), ("used", True)))
    assert innerrefs.introduced([moved], [old]) == []
    assert innerrefs.introduced([moved, moved, other], [old]) == [moved, other]
    assert innerrefs.introduced([], [old]) == []


def test_a_use_count_finding_names_its_count_in_the_singular_or_the_plural():
    one = innerrefs.SIssue(innerrefs.ERROR, "use_count", (("index", 3), ("stored", 2), ("n", 1)))
    many = innerrefs.SIssue(innerrefs.ERROR, "use_count", (("index", 3), ("stored", 2), ("n", 4)))
    assert one.english().endswith("use it 1 time") and many.english().endswith("use it 4 times")
    assert one.text().endswith("use it 1 time") and many.text().endswith("use it 4 times")
