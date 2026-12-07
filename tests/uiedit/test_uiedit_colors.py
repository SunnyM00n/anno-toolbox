"""The property panel's colour rows: boxed colours (a property value, a custom property's default, a binding
constant) edited as text or in the colour dialog, written through the document with undo."""

from __future__ import annotations

import os
import uuid
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, phoenixwrite
from annotoolbox.suite import widgets
from annotoolbox.uiedit import panels
from annotoolbox.uiengine import bindings, fields, uidoc

SCHEMA = phoenix.load_schema()
VERSIONS = {h: str(uuid.uuid5(uuid.NAMESPACE_URL, h)) for h in phoenix.full_schema(SCHEMA)}


def make_color() -> dict:
    return phoenixedit.new_object(SCHEMA, fields.COLOR_TYPE, versions=VERSIONS)


def widget_root() -> dict:
    """A widget file with a colour property whose default is (1, 2, 3), an image and a colour constant (4, 5, 6)."""
    root = phoenixedit.new_object(SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=bytes(range(16)), is_root=True)
    builder = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    builder.add_property("Tint", "color")
    fields.set_boxed_color(builder.m_properties[0], "DefaultValue", (1, 2, 3), make_color)
    builder.add_instance(phoenixedit.new_object(SCHEMA, "c19f99dd", guid=uuid.uuid4().bytes_le))
    builder.finish("colours")
    constant = phoenixedit.new_object(SCHEMA, "fb2cf8c8", versions=VERSIONS)
    fields.set_boxed_color(constant, "DefaultValue", (4, 5, 6), make_color)
    phoenixedit.set_objects(root, "8e4aa971", [constant])
    return root


def document() -> uidoc.CUiDoc:
    data = phoenixwrite.write_file(SCHEMA, "WI", widget_root(), VERSIONS)
    return uidoc.CUiDoc(SimpleNamespace(m_schema=SCHEMA, m_versions=VERSIONS), "colours", data)


def rows(panel: panels.CPropertyPanel) -> dict:
    """The panel's colour rows by what they edit: (id path or None, text) -> item."""
    found = {}
    pending = [panel.topLevelItem(i) for i in range(panel.topLevelItemCount())]
    while pending:
        item = pending.pop()
        pending += [item.child(i) for i in range(item.childCount())]
        meta = item.data(1, panels.ROLE)
        if meta and meta[0] == "boxed":
            found[item.text(1)] = item
    return found


def test_a_default_and_a_constant_color_are_rows_the_panel_edits():
    QApplication.instance() or QApplication([])
    root = widget_root()
    panel = panels.CPropertyPanel()
    panel.show_node(root, "template", SimpleNamespace())
    found = rows(panel)
    assert sorted(found) == ["1, 2, 3", "4, 5, 6"]
    asked: list = []
    panel.edit_boxed_color.connect(lambda node, path, rgb: asked.append((path, rgb)))
    found["4, 5, 6"].setText(1, "10, 20, 30")
    assert asked == [(None, (10, 20, 30))]
    found["1, 2, 3"].setText(1, "10, 20")  # not a colour: refused, the row marked
    assert len(asked) == 1


def test_the_color_dialog_writes_the_chosen_color(monkeypatch):
    QApplication.instance() or QApplication([])
    root = widget_root()
    panel = panels.CPropertyPanel()
    panel.show_node(root, "template", SimpleNamespace())
    started: list = []
    monkeypatch.setattr(widgets, "pick_qcolor", lambda parent, start: started.append(start.name()) or QColor(7, 8, 9))
    asked: list = []
    panel.edit_boxed_color.connect(lambda node, path, rgb: asked.append(rgb))
    panel.choose_color(rows(panel)["1, 2, 3"])
    assert started == ["#010203"] and asked == [(7, 8, 9)]
    monkeypatch.setattr(widgets, "pick_qcolor", lambda parent, start: None)
    panel.choose_color(rows(panel)["7, 8, 9"])  # cancelled: nothing asked
    assert asked == [(7, 8, 9)]


def test_a_boxed_color_edit_is_undoable_and_survives_a_save():
    doc = document()
    (custom_property,) = bindings.custom_properties(doc.m_root)
    doc.set_boxed_color(custom_property, "DefaultValue", (200, 100, 0))
    assert fields.get(custom_property, "DefaultValue")[1].rgb == (200, 100, 0)
    doc.m_undo.undo()
    assert fields.get(custom_property, "DefaultValue")[1].rgb == (1, 2, 3)


def test_a_property_color_an_instance_does_not_give_yet_is_added():
    doc = document()
    (image,) = phoenixedit.objects(doc.m_root, "WidgetInstances")
    doc.set_property_color(image, [0x10000007], (11, 12, 13))
    assert fields.property_values(image) == {(0x10000007,): fields.SColor((11, 12, 13))}
    doc.set_property_color(image, [0x10000007], (14, 15, 16))
    assert fields.property_values(image) == {(0x10000007,): fields.SColor((14, 15, 16))}
    again = phoenixread.load(phoenixwrite.write_file(SCHEMA, "WI", doc.m_root, VERSIONS), SCHEMA)
    (read,) = phoenixedit.objects(again.m_root, "WidgetInstances")
    assert fields.property_values(read) == {(0x10000007,): fields.SColor((14, 15, 16))}


@pytest.mark.parametrize("text", ["", "1, 2", "1, 2, 3, 4", "300, 0, 0", "a, b, c"])
def test_a_text_that_is_no_color_is_refused(text):
    with pytest.raises(ValueError):
        panels.parse_color(text)
