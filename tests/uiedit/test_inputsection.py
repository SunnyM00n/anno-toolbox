"""The UI editor's "Visibility and input" (``uiedit.clickrules``, ``inputsection``, ``clickview``), offscreen on
synthetic files: the "Takes clicks?" verdict rule by rule with its mark, the flags that show a widget and their
preview-only toggle, the HitArea's shape as an edit, and the preview's two overlays."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
from tests.uiedit.uieditfakes import SCENE, image_node, open_scene, scene_instance, settle_window, title_element

from annotoolbox.formats import phoenixedit
from annotoolbox.suite import inspectorkit
from annotoolbox.uiedit import clickrules, inputsection, inspector
from annotoolbox.uiedit.clickrules import NO, OURS, PART, PROGRAM, YES, SFound
from annotoolbox.uiengine import elements, fields, playinput
from annotoolbox.uiengine.components import hitarea
from annotoolbox.uiengine.designpick import SSelection
from annotoolbox.uiengine.playstate import SHit

UNIT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
SECTION = "Visibility and input"
HIT_AREA = "1d2ea78a-ab3a-40e9-8a29-627d17e5953b"


def _element(name: str, kind: str = "image", parent=None, **values) -> elements.SElement:
    node = image_node(name) if kind == "image" else scene_instance("0f561333", name)
    for field_name, value in values.items():
        phoenixedit.set_field(node, field_name, value)
    return elements.SElement(node, kind, parent)


def _record(element, values=None, **more) -> SHit:
    trail = more.pop("trail", ((element.guid, None),))
    return SHit(more.pop("matrix", UNIT), more.pop("size", (100.0, 50.0)), trail, None, element, values or {}, **more)


def _verdict(element, above=(), record=None, records=None):
    found = SFound(element, tuple(above), record, records or {})
    verdict = clickrules.takes_clicks(found)
    return verdict.answer, verdict.why.removeprefix("ui.clicks_"), verdict.mark


def test_a_hidden_widget_or_one_under_a_hidden_parent_takes_no_click():
    parent = _element("Panel", "container", Visible=False)
    child = _element("Icon", parent=parent)
    assert _verdict(_element("Icon", Visible=False), record=None) == (NO, "no_hidden", PROGRAM)
    assert _verdict(child, [parent], None) == (NO, "no_parent_hidden", PROGRAM)  # nothing of it was laid out
    found = clickrules.takes_clicks(SFound(child, (parent,), None))
    assert found.fields == {"name": "Panel"}  # the parent is named


def test_a_widget_the_preview_did_not_lay_out_is_said_so_as_our_reading():
    shown = _element("Icon")
    assert _verdict(shown, record=None) == (NO, "not_placed", OURS)


def test_a_scale_of_zero_or_a_hit_area_of_none_takes_no_click_own_or_above():
    icon = _element("Icon")
    assert _verdict(icon, record=_record(icon, {(clickrules.SCALE,): (0.0, 1.0, 1.0)})) == (NO, "no_scale", PROGRAM)
    assert _verdict(icon, record=_record(icon, {(clickrules.SCALE,): (1e-8, 1.0, 1.0)})) == (NO, "no_scale", PROGRAM)
    small = _record(icon, {(clickrules.SCALE,): (1e-6, 1.0, 1.0)})
    assert _verdict(icon, record=small)[0] == YES  # past the game's 1e-7: reached
    panel = _element("Panel", "container")
    squeezed = _record(panel, {(clickrules.SCALE,): (1.0, 0.0, 1.0)})
    under = _record(icon, trail=(*squeezed.trail, (icon.guid, None)), is_cut=True)
    assert _verdict(icon, [panel], under, {squeezed.trail: squeezed}) == (NO, "no_parent_scale", PROGRAM)
    assert _verdict(icon, [panel], under, {}) == (
        NO,
        "no_parent_cut",
        PROGRAM,
    )  # no record of what cut it: said plainly


def test_a_hit_area_of_none_is_read_as_the_engine_reads_it(monkeypatch):
    icon = _element("Icon")
    monkeypatch.setattr(clickrules.arrange, "components", lambda _node: {hitarea.GUID: 7})
    assert _verdict(icon, record=_record(icon, {(7, hitarea.SHAPE): hitarea.NONE})) == (NO, "no_area", PROGRAM)
    assert _verdict(icon, record=_record(icon, {(7, hitarea.SHAPE): hitarea.CIRCLE}))[0] == YES
    panel = _element("Panel", "container")
    closed = _record(panel, {(7, hitarea.SHAPE): hitarea.NONE})
    under = _record(icon, trail=(*closed.trail, (icon.guid, None)), is_cut=True)
    monkeypatch.setattr(clickrules.arrange, "components", lambda node: {hitarea.GUID: 7} if node is panel.node else {})
    assert _verdict(icon, [panel], under, {closed.trail: closed}) == (NO, "no_parent_area", PROGRAM)


def test_a_widget_outside_a_parents_box_takes_no_click_and_inside_it_does():
    panel = _element("Panel", "container")
    icon = _element("Icon", parent=panel)
    box = ((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (200.0, 200.0))
    outside = _record(icon, matrix=(1.0, 0.0, 0.0, 1.0, 500.0, 0.0), reach=(box,))
    assert _verdict(icon, [panel], outside) == (NO, "no_outside_unnamed", PROGRAM)  # no record names the box
    partly = _record(icon, matrix=(1.0, 0.0, 0.0, 1.0, 150.0, 0.0), reach=(box,))
    assert _verdict(icon, [panel], partly) == (PART, "partly_unnamed", PROGRAM)  # only where it overlaps
    inside = _record(icon, matrix=(1.0, 0.0, 0.0, 1.0, 100.0, 150.0), reach=(box,))
    assert _verdict(icon, [panel], inside) == (YES, "yes", PROGRAM)  # its edge on the parent's: inside


def test_a_container_masks_and_alpha_give_their_own_answers_with_their_marks():
    panel = _element("Panel", "container")
    assert _verdict(panel, record=_record(panel)) == (PART, "container", OURS)  # the preview's rule for containers
    icon = _element("Icon")
    assert _verdict(icon, record=_record(icon, clips=(SimpleNamespace(),))) == (PART, "masked", OURS)
    assert _verdict(icon, record=_record(icon, {(clickrules.ALPHA,): 0.0})) == (YES, "yes_alpha", PROGRAM)
    faint = _element("Faint", AlphaTint=0.0)
    assert _verdict(faint, record=_record(faint)) == (YES, "yes_alpha", PROGRAM)  # its stored alpha
    assert _verdict(icon, record=_record(icon)) == (YES, "yes", PROGRAM)


def _end(kind="path", ids=(), instance=None, value=None):
    return SimpleNamespace(kind=kind, ids=list(ids), instance=instance, value=value)


def _binding(op_name: str, sources, targets):
    return SimpleNamespace(op_name=op_name, sources=list(sources), targets=list(targets))


def _graph(*found):
    return SimpleNamespace(touching=lambda guid: [b for b in found if any(end.instance == guid for end in b.targets)])


def test_the_flags_that_write_visible_or_scale_are_found_with_the_state_that_shows():
    flag, other = _end(ids=[0x10, 0x2CA75AEE]), _end(ids=[0x10, 0x99])
    true, false = _end("constant", value=(1, True)), _end("constant", value=(1, False))
    visible = _end(ids=[clickrules.VISIBLE], instance="icon")
    found = clickrules.flags_of(_graph(_binding("IfTrueAssign", [true, flag], [visible])), "icon")
    assert [(f.target, f.end, f.operator, f.shown_when) for f in found] == [("Visible", flag, "IfTrueAssign", True)]
    assert (
        clickrules.flags_of(_graph(_binding("IfFalseAssign", [true, flag], [visible])), "icon")[0].shown_when is False
    )
    assert (
        clickrules.flags_of(_graph(_binding("IfTrueAssign", [false, flag], [visible])), "icon")[0].shown_when is False
    )
    both = _binding("IfTrueFalseAssign", [false, true, flag], [visible])
    assert (
        clickrules.flags_of(_graph(both), "icon")[0].shown_when is False
        and clickrules.flags_of(_graph(both), "icon")[0].end is flag
    )
    follows = clickrules.flags_of(_graph(_binding("IfTrueAssign", [other, flag], [visible])), "icon")
    assert follows[0].shown_when is None  # what it writes is no constant: the line says "follows"
    scale = _end(ids=[clickrules.SCALE], instance="icon")
    assert clickrules.flags_of(_graph(_binding("IfTrueAssign", [true, flag], [scale])), "icon")[0].target == "Scale"
    plain = _binding("Assign", [flag], [visible])
    text = _binding("IfTrueAssign", [true, flag], [_end(ids=[0x1234], instance="icon")])
    short = _binding("IfTrueAssign", [true], [visible])  # a binding cut short: no flag to name
    assert clickrules.flags_of(_graph(plain, text, short), "icon") == []
    assert clickrules.flags_of(_graph(plain), None) == []


def test_a_flags_sample_is_the_read_value_whose_ids_end_its_path():
    flag = _end(ids=[0x10, 0x20, 0x2CA75AEE])
    seen = ["obj/00000020/2ca75aee", "obj/00000099", "other/2ca75aee"]
    assert clickrules.flag_key(seen, flag) == "obj/00000020/2ca75aee"  # the longest fit
    assert clickrules.flag_key(["a/2ca75aee", "b/2ca75aee"], flag) is None  # two fit as well: not guessed
    assert clickrules.flag_key(["obj/00000099"], flag) is None and clickrules.flag_key([], flag) is None
    assert clickrules.flag_key(lambda: ["a/2ca75aee"], flag) == "a/2ca75aee"
    assert clickrules.flag_key(seen, _end("own", ids=[0x2CA75AEE])) is None  # an own property reads no sample


def _row(panel, head: str, name: str):
    top = next(panel.topLevelItem(i) for i in range(panel.topLevelItemCount()) if panel.topLevelItem(i).text(0) == head)
    return next(top.child(i) for i in range(top.childCount()) if top.child(i).text(0) == name)


def _opened(window) -> None:
    open_scene(window, SCENE)
    settle_window(window)


def test_the_section_holds_the_four_fields_the_shape_and_the_verdict_with_marks(window):
    _opened(window)
    window._pick(title_element(window))
    panel = window.props
    heads = {panel.topLevelItem(i).text(0): panel.topLevelItem(i) for i in range(panel.topLevelItemCount())}
    section = heads[SECTION]
    names = [section.child(i).text(0) for i in range(section.childCount())]
    assert names == ["Visible", "IsHidden", "AlphaTint", "Scale", "HitArea shape", "Takes clicks?"]
    assert section.text(2) == "[I]" and "choice" in section.toolTip(2)  # the grouping is this tool's
    assert heads["Layout"].text(2) == "[I]" and "Scale" not in [
        heads["Layout"].child(i).text(0) for i in range(heads["Layout"].childCount())
    ]
    verdict = _row(panel, SECTION, "Takes clicks?")
    assert verdict.text(1).startswith("Yes") and verdict.text(2) == "[E]" and "program" in verdict.toolTip(2)
    assert "whole rectangle" in _row(panel, SECTION, "HitArea shape").text(1)  # no HitArea on a plain label
    assert _row(panel, SECTION, "Visible").text(2) == "bool"  # a field's value carries no mark: it is the file's


def test_hiding_the_widget_or_a_parent_changes_the_verdict_and_revert_brings_it_back(window):
    window.m_is_layout_synchronous = True
    _opened(window)
    window._pick(title_element(window))
    _row(window.props, SECTION, "Visible").setText(1, "false")  # as the list's editor writes it
    settle_window(window)
    assert fields.get(title_element(window).node, "Visible") is False
    assert _row(window.props, SECTION, "Takes clicks?").text(1) == "No: it is hidden (its Visible is off)"
    row = _row(window.props, SECTION, "Visible")
    assert row.font(0).bold() and row.text(inspector.REVERT_COLUMN) == "Revert"  # as every field
    window.props.itemClicked.emit(row, inspector.REVERT_COLUMN)
    settle_window(window)
    assert _row(window.props, SECTION, "Takes clicks?").text(1).startswith("Yes")
    outer = next(child for child in window.m_top.children if child.name == "Outer")
    window._edit(lambda doc: doc.set_field(outer.node, "Visible", False))
    settle_window(window)
    level = ((outer.guid, None),)
    inside = inputsection.found_of(window)
    assert inside is not None
    from annotoolbox.uiedit import designselect
    from annotoolbox.uiengine import designpick

    placed = designpick.resolve(window.game.m_files, window.doc.m_key, window.m_top, SSelection(level))
    child = next(element for element in placed[1].walk() if element.guid and element.kind != "template")
    designselect.apply(window, SSelection(level, (*level, (child.guid, None))))
    settle_window(window)
    text = _row(window.props, SECTION, "Takes clicks?").text(1)
    assert text == "No: a parent is hidden (Outer)"


def test_the_hit_areas_shape_is_an_edit_with_the_changed_mark(window):
    window.m_is_layout_synchronous = True
    _opened(window)
    window._pick(title_element(window))
    node = title_element(window).node
    window._edit(lambda doc: doc.add_component(node, HIT_AREA, "HitArea"))
    settle_window(window)
    window.m_namer.template = lambda _template: {
        hitarea.SHAPE: ("Shape", 17)
    }  # the library's declaration of the property
    window._pick(title_element(window))
    row = _row(window.props, SECTION, "HitArea shape")
    assert row.text(1) == "Rect" and row.data(1, inspectorkit.EDITOR_ROLE).choices == (
        "Rect",
        "RoundedRect",
        "Circle",
        "None",
    )
    assert window.props.why_not(row, "Triangle")  # no shape of the game's: refused with the reason
    row.setText(1, "None")
    settle_window(window)
    uid = clickrules.arrange.components(title_element(window).node)[hitarea.GUID]
    assert fields.property_values(title_element(window).node)[(uid, hitarea.SHAPE)] == hitarea.NONE
    row = _row(window.props, SECTION, "HitArea shape")
    assert row.text(1) == "None" and row.font(0).bold()  # not the game's: marked
    assert _row(window.props, SECTION, "Takes clicks?").text(1) == "No: its HitArea is None"
    window.undo()
    settle_window(window)
    assert _row(window.props, SECTION, "HitArea shape").text(1) == "Rect"


def test_a_flag_line_says_when_the_widget_shows_and_its_toggle_writes_a_sample_not_the_file(window, monkeypatch):
    _opened(window)
    window._pick(title_element(window))
    flag_end = SimpleNamespace(kind="path", ids=[0x10, 0x2CA75AEE], instance=None, value=None)
    flag = clickrules.SFlag("Visible", flag_end, "IfTrueAssign", True)
    monkeypatch.setattr(clickrules, "flags_of", lambda _graph, _guid: [flag])
    before = window.doc.to_bytes()
    lines = inputsection.lines_of(window, window.doc.m_root, lambda _end: "ConnectionIsVisible")
    assert lines[1].label == "Shown in game when" and lines[1].text.startswith("ConnectionIsVisible is on.")
    assert lines[1].run is None and "no value" in lines[1].text  # the last layout read none: no toggle
    window.m_samples.m_seen["obj/2ca75aee"] = False
    changed = []
    monkeypatch.setattr(window, "_sample_changed", lambda key, value: changed.append((key, value)))
    lines = inputsection.lines_of(window, window.doc.m_root, lambda _end: "ConnectionIsVisible")
    assert lines[1].action == "Toggle in preview" and "it is off" in lines[1].text and lines[1].mark == clickrules.FILE
    window.props.show_lines(SECTION, [lines[1]])
    row = _row(window.props, SECTION, "Shown in game when")
    window.props.itemClicked.emit(row, inspector.REVERT_COLUMN)
    assert changed == [("obj/2ca75aee", True)] and window.doc.to_bytes() == before and not window.doc.dirty
    follows = clickrules.SFlag("Scale", flag_end, "IfFalseAssign", None)
    monkeypatch.setattr(clickrules, "flags_of", lambda _graph, _guid: [follows])
    text = inputsection.lines_of(window, window.doc.m_root, lambda _end: "IsOpen")[1].text
    assert text.startswith("Scale follows IsOpen (IfFalseAssign).")
    monkeypatch.undo()  # the made-up flag goes before the window lays out again
    window._pick(None)


def _mouse(view, kind, at: QPointF) -> None:
    held = Qt.MouseButton.NoButton if kind != QEvent.Type.MouseButtonPress else Qt.MouseButton.LeftButton
    button = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseMove else Qt.MouseButton.LeftButton
    QApplication.sendEvent(view, QMouseEvent(kind, at, QPointF(view.mapToGlobal(at.toPoint())), button, held,
                                             Qt.KeyboardModifier.NoModifier))  # fmt: skip


def test_click_areas_outline_what_the_hit_test_reaches_under_the_pointer_first_met_first(window):
    _opened(window)
    window.resize(1400, 900)
    window.show()
    window.qt.processEvents()
    view, clicks = window.preview, window.preview.m_clicks
    assert not clicks.m_shows_clicks and clicks.reached() == []  # off until it is asked for
    window.click_areas_action.trigger()
    assert clicks.m_shows_clicks and window.settings.apps["ui"]["click_areas"] is True
    hits = window.m_frame.hits
    assert hits, "the composed scene places widget files: something takes input"
    target = hits[-1]
    x, y = (target.matrix[4] + target.size[0] / 2, target.matrix[5] + target.size[1] / 2)
    _mouse(
        view, QEvent.Type.MouseMove, QPointF(view.m_offset.x() + x * view.m_zoom, view.m_offset.y() + y * view.m_zoom)
    )
    reached = clicks.reached()
    assert reached == list(reversed(playinput.under(window.m_frame, *clicks.m_point, window.m_ctx)))  # the one test
    assert reached and not view.grab().toImage().isNull()  # painted with its numbers
    QApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    assert clicks.m_point is None and clicks.reached() == []
    window.click_areas_action.trigger()
    assert not clicks.m_shows_clicks


def test_hidden_widgets_are_outlined_on_demand_and_a_click_selects_one(window):
    window.m_is_layout_synchronous = True
    _opened(window)
    window.resize(1400, 900)
    window.show()
    window.qt.processEvents()
    title = title_element(window)
    window._edit(lambda doc: doc.set_field(title.node, "Visible", False))
    settle_window(window)
    view, clicks = window.preview, window.preview.m_clicks
    marker = next(found for found in clicks.m_markers if found.name == "Title")
    assert marker.why == "hidden" and min(marker.size) > 0  # the box the layout kept for it
    at_ref = QPointF(marker.matrix[4] + 5.0, marker.matrix[5] + 5.0)
    assert clicks.marker_at(at_ref) is None  # the switch is off: nothing to click
    window._pick(None)
    window.hidden_widgets_action.trigger()
    assert clicks.m_shows_hidden and clicks.marker_at(at_ref) is marker
    at = QPointF(view.m_offset.x() + at_ref.x() * view.m_zoom, view.m_offset.y() + at_ref.y() * view.m_zoom)
    _mouse(view, QEvent.Type.MouseButtonPress, at)
    _mouse(view, QEvent.Type.MouseButtonRelease, at)
    assert window.m_selected is not None and window.m_selected.name == "Title"  # to be shown again in the Inspector
    assert _row(window.props, SECTION, "Takes clicks?").text(1).startswith("No: it is hidden")
    assert not view.grab().toImage().isNull()


def test_a_widget_of_scale_zero_is_a_marker_with_a_size_to_click(window):
    _opened(window)
    icon = _element("Squeezed")
    cut = _record(icon, matrix=(0.0, 0.0, 0.0, 1.0, 40.0, 60.0), is_cut=True, trail=(("squeezed-guid", None),))
    object.__setattr__(cut, "values", {(clickrules.SCALE,): (0.0, 1.0, 1.0)})
    window.m_frame.picks.append(cut)
    found = [marker for marker in inputsection.markers_of(window) if marker.name == "Squeezed"]
    assert len(found) == 1 and found[0].why == "Scale 0" and found[0].matrix == (1.0, 0.0, 0.0, 1.0, 40.0, 60.0)
    assert found[0].size == (inputsection.MARKER_UNITS, inputsection.MARKER_UNITS)


def test_the_box_a_widget_lies_outside_of_is_named_by_its_record_not_by_its_place_in_a_list():
    outer, inner = _element("Outer", "container"), _element("Inner", "container")
    group = _element("Group", "group", parent=None)  # above the icon in its file, but it has no box in the reach
    icon = _element("Icon")
    outer_record = _record(outer, size=(900.0, 900.0), trail=(("o", None),))
    inner_record = _record(inner, size=(200.0, 200.0), trail=(("o", None), ("i", None)))
    records = {outer_record.trail: outer_record, inner_record.trail: inner_record}
    reach = ((outer_record.matrix, outer_record.size), (inner_record.matrix, inner_record.size))
    trail = (("o", None), ("i", None), (icon.guid, None))
    far = _record(icon, matrix=(1.0, 0.0, 0.0, 1.0, 500.0, 0.0), reach=reach, trail=trail)
    found = clickrules.takes_clicks(SFound(icon, (group, inner, outer), far, records))
    assert (found.answer, found.why, found.fields) == (NO, "ui.clicks_no_outside", {"name": "Inner"})
    edge = _record(icon, matrix=(1.0, 0.0, 0.0, 1.0, 850.0, 0.0), size=(100.0, 50.0), reach=reach[:1], trail=trail)
    found = clickrules.takes_clicks(SFound(icon, (group, inner, outer), edge, records))
    assert (found.answer, found.why, found.fields) == (PART, "ui.clicks_partly", {"name": "Outer"})


def test_a_widget_the_file_hides_and_a_binding_shows_is_judged_as_the_preview_lays_it_out():
    parent = _element("Panel", "container", Visible=False)
    icon = _element("Icon", parent=parent, Visible=False)
    shown = _record(icon, {(clickrules.VISIBLE,): True})  # laid out: a binding wrote its Visible in this sample
    assert _verdict(icon, [parent], shown) == (YES, "yes", PROGRAM)  # nor does the parent's stored bit decide
    assert _verdict(icon, [parent], _record(icon)) == (YES, "yes", PROGRAM)
    assert _verdict(icon, [parent], None) == (NO, "no_hidden", PROGRAM)  # nothing laid out: the file's bit
    visible = _element("Shown")
    assert _verdict(visible, [], _record(visible, {(clickrules.VISIBLE,): False})) == (NO, "no_hidden", PROGRAM)
