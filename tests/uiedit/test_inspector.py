"""The UI editor's Inspector (``uiedit.inspector`` with ``inspectorsections``), offscreen on synthetic files: the
sections and what stands in them, the editor each value gets, a wrong value refused with its reason, the filter, the
mark of a value that is not the game's with Revert, and the bindings of the selected element."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QStyleOptionViewItem
from tests.uiedit.uieditfakes import INNER, SCENE, open_scene, settle_window, title_element

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.suite.document.inspectormodel import CHOICE, NUMBER, TEXT, VECTOR, WHOLE
from annotoolbox.suite.widgets import inspectorkit
from annotoolbox.uiedit import inspector, panels
from annotoolbox.uiengine import inspectdata as sections


def _field(name: str, code: int, value, is_present: bool = True) -> fields.SField:
    return fields.SField("Rec", {"name": name, "hash": "00000000", "code": f"{code:x}"}, is_present, value)


def _heads(panel) -> list[str]:
    return [panel.topLevelItem(index).text(0) for index in range(panel.topLevelItemCount())]


def _row(panel, head: str, name: str):
    top = next(panel.topLevelItem(i) for i in range(panel.topLevelItemCount()) if panel.topLevelItem(i).text(0) == head)
    return next(top.child(i) for i in range(top.childCount()) if top.child(i).text(0) == name)


def test_a_field_stands_in_the_section_its_schema_name_gives_else_only_in_all_fields():
    assert (
        sections.section_of("Position") == sections.LAYOUT and sections.section_of("ColorTint") == sections.APPEARANCE
    )
    assert sections.section_of("LocalizationId") == sections.TEXT_SECTION
    assert sections.section_of("NameCrc") is None and sections.section_of("c7501213") is None
    assert sections.place_of("Position") < sections.place_of("Size") < sections.place_of("PivotPoint")
    assert {sections.section_of(name) for name in ("Visible", "IsHidden", "AlphaTint", "Scale")} == {
        sections.VISIBILITY
    }
    named = [name for names in sections.SECTIONS.values() for name in names]
    assert len(named) == len(set(named))  # one section each


def test_each_kind_of_value_gets_an_editor_of_its_type():
    anchors = fields.enum_names("AnchorPoint")
    assert sections.editor_of(_field("Visible", fields.BOOL, True), {}).choices == sections.FLAGS
    chosen = sections.editor_of(_field("AnchorPoint", fields.ENUM, 4), anchors)
    assert chosen.kind == CHOICE and sections.choice_text(4, anchors) in chosen.choices
    assert sections.editor_of(_field("AlphaTint", fields.FLOAT, 1.0), {}).kind == NUMBER
    whole = sections.editor_of(_field("ZIndex", fields.U32, 3), {})
    assert whole.kind == WHOLE and whole.low == 0
    assert sections.editor_of(_field("Position", fields.VEC3, (0, 0, 0)), {}) == inspectorkit.SEditor(VECTOR, count=3)
    assert sections.editor_of(_field("Image", fields.REFS[1], None), {}).has_chooser  # the editor lists pictures
    plain = sections.editor_of(_field("GameObjectTemplate", fields.REFS[0], None), {})
    assert plain.kind == TEXT and not plain.has_chooser
    assert sections.editor_of(_field("Text", fields.STRING, "x"), {}) == inspectorkit.SEditor(TEXT)
    assert sections.choice_text(99, anchors) == "99"  # a value the enum does not name: the number alone


def test_the_inspector_shows_sections_in_order_with_all_fields_closed_below(window):
    open_scene(window, SCENE)
    settle_window(window)
    window._pick(title_element(window))
    panel = window.props
    heads = _heads(panel)
    wanted = ["Name and kind", "Layout", "Appearance", "Text"]
    assert [head for head in heads if head in wanted] == wanted
    assert heads.index("Text") < heads.index("Fields") < heads.index("Built-in properties (binding ends)")
    fields_top = panel.topLevelItem(heads.index("Fields"))
    assert not fields_top.isExpanded() and panel.topLevelItem(heads.index("Layout")).isExpanded()
    layout_names = [panel.topLevelItem(heads.index("Layout")).child(i).text(0) for i in range(3)]
    assert layout_names[0] == "Position"  # the table's order, not the file's
    assert _row(panel, "Name and kind", "Name").text(1) == "Title"
    every = {fields_top.child(i).text(0) for i in range(fields_top.childCount())}
    assert {"Position", "Text", "NameCrc"} <= every  # the raw list still holds everything
    assert _row(panel, "Text", "Text").data(1, inspectorkit.EDITOR_ROLE).kind == TEXT
    assert _row(panel, "Layout", "Position").data(1, inspectorkit.EDITOR_ROLE).kind == VECTOR


def test_a_value_is_edited_by_its_typed_editor_and_written_as_one_undo_step(window):
    open_scene(window, SCENE)
    settle_window(window)
    window._pick(title_element(window))
    panel = window.props
    row = _row(panel, "Layout", "Position")
    index = panel.indexFromItem(row, 1)
    editor = panel.m_delegate.createEditor(panel.viewport(), QStyleOptionViewItem(), index)
    panel.m_delegate.setEditorData(editor, index)
    assert len(editor.m_boxes) == 3 and all(isinstance(box, QDoubleSpinBox) for box in editor.m_boxes)
    editor.m_boxes[0].setValue(321.5)
    panel.m_delegate.setModelData(editor, panel.model(), index)
    settle_window(window)
    assert fields.get(title_element(window).node, "Position")[0] == 321.5
    window.undo()
    settle_window(window)
    assert fields.get(title_element(window).node, "Position")[0] != 321.5
    row = _row(window.props, "Visibility and input", "Visible")
    index = window.props.indexFromItem(row, 1)
    editor = window.props.m_delegate.createEditor(window.props.viewport(), QStyleOptionViewItem(), index)
    window.props.m_delegate.setEditorData(editor, index)
    assert isinstance(editor, QComboBox) and editor.currentText() == "true"
    editor.setCurrentIndex(editor.findText("false"))
    window.props.m_delegate.setModelData(editor, window.props.model(), index)
    settle_window(window)
    assert fields.get(title_element(window).node, "Visible") is False


def test_renaming_in_the_inspector_renames_the_element(window):
    open_scene(window, SCENE)
    settle_window(window)
    window._pick(title_element(window))
    row = _row(window.props, "Name and kind", "Name")
    assert window.props.why_not(row, "   ")  # an empty name is refused, with the reason
    row.setText(1, "Headline")
    settle_window(window)
    assert window.m_selected.name == "Headline" and _row(window.props, "Name and kind", "Name").text(1) == "Headline"


def test_a_wrong_value_is_refused_with_its_reason_and_the_editor_opens_again(qt):
    panel = inspector.CPropertyPanel()
    panel._m_is_filling = True
    field = _field("ColorKey", fields.U32_LIST, [])
    row = panels._item(panel, ["ColorKey", "", "list"], ("field", {}, field), is_editable=True)
    panel._m_is_filling = False
    said, asked = [], []
    panel.said.connect(said.append)
    panel.edit_field.connect(lambda node, name, value: asked.append(value))
    index = panel.indexFromItem(row, 1)
    editor = panel.m_delegate.createEditor(panel.viewport(), QStyleOptionViewItem(), index)
    editor.setText("zz")  # no hexadecimal number
    panel.m_delegate.setModelData(editor, panel.model(), index)
    assert asked == [] and row.text(1) == "" and len(said) == 1 and "zz" in said[0]
    qt.processEvents()  # the editor is opened again on what was typed
    again = panel.m_delegate.m_editor
    assert again is not editor and again.text() == "zz"
    again.setText("1f")
    panel.m_delegate.setModelData(again, panel.model(), index)
    assert asked == [[0x1F]] and said[-1] == ""  # taken: the line goes
    row.setText(1, "nope")  # written past the editor (a paste, a test): marked and said, nothing asked
    assert len(asked) == 1 and "nope" in said[-1]


def test_the_filter_shows_the_rows_that_match_and_is_kept_for_the_next_element(window):
    open_scene(window, SCENE)
    settle_window(window)
    window._pick(title_element(window))
    panel = window.props
    window.props_filter.setText("position")
    shown = [
        panel.topLevelItem(i).text(0) for i in range(panel.topLevelItemCount()) if not panel.topLevelItem(i).isHidden()
    ]
    assert "Layout" in shown and "Appearance" not in shown and "Fields" in shown
    assert not _row(panel, "Layout", "Position").isHidden() and _row(panel, "Layout", "PivotPoint").isHidden()
    window._pick(next(iter(window.m_top.children)))
    assert window.props.m_filter == "position" and _row(window.props, "Layout", "PivotPoint").isHidden()
    window.props_filter.setText("")
    assert not _row(window.props, "Layout", "PivotPoint").isHidden()
    assert (
        panel.set_filter("layout") >= 1 and not _row(window.props, "Layout", "PivotPoint").isHidden()
    )  # a heading keeps its rows


def test_a_value_that_is_not_the_games_is_marked_and_revert_puts_the_games_back(window):
    window.m_is_layout_synchronous = True
    open_scene(window, SCENE)
    settle_window(window)
    window._pick(title_element(window))
    row = _row(window.props, "Layout", "Position")
    assert row.text(inspector.REVERT_COLUMN) == "" and not row.font(0).bold()  # the game's own value
    before = fields.get(title_element(window).node, "Position")
    window.props.edit_field.emit(title_element(window).node, "Position", (before[0] + 40.0, before[1], before[2]))
    settle_window(window)
    row = _row(window.props, "Layout", "Position")
    assert row.font(0).bold() and row.text(inspector.REVERT_COLUMN) == "Revert"
    assert sections.show(before) in row.toolTip(0)  # the game's value is named
    assert not _row(window.props, "Layout", "PivotPoint").font(0).bold()
    window.props.itemClicked.emit(row, inspector.REVERT_COLUMN)
    settle_window(window)
    assert fields.get(title_element(window).node, "Position") == before
    assert _row(window.props, "Layout", "Position").text(inspector.REVERT_COLUMN) == ""


def test_the_games_copy_is_the_games_file_not_the_projects(composed):
    copies = sections.CGameCopies(composed)
    top = copies.top(INNER)
    assert top is not None and copies.top(INNER) is top  # decoded once
    assert copies.node(INNER, None) is top.node
    assert copies.top("no-such-file") is None and copies.node("no-such-file", None) is None
    composed.lay_over({f"{composed.m_prefix}brand-new": composed.read(INNER)})  # a file only the project has
    assert copies.top("brand-new") is None
    stored = _field("AlphaTint", fields.FLOAT, 0.5)
    assert sections.differs(stored, None) == (False, None)
    assert sections.differs(_field("AlphaTint", fields.FLOAT, 0.5, is_present=False), top.node) == (False, None)


def test_the_bindings_that_name_the_element_are_listed_above_all_fields(qt):
    panel = inspector.CPropertyPanel()
    panel.show_node(None, "image", None)
    panel.show_bindings([])
    assert panel.topLevelItemCount() == 0  # none: no heading
    panel._m_is_filling = True
    panels._item(panel, ["Fields", "", ""])
    panel._m_is_filling = False
    panel.show_bindings([("Assign", "Player.Money", "Title.Text")])
    assert _heads(panel) == ["Bindings of this element", "Fields"]
    row = panel.topLevelItem(0).child(0)
    assert (row.text(0), row.text(1), row.text(2)) == ("Assign", "Player.Money", "Title.Text")
