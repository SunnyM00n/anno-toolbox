"""``uiedit/doctree``: the tree and the property rows of any UI source, drawn from its document's records."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QFormLayout, QLabel, QTreeWidget

from annotoolbox.uiedit import doctree
from annotoolbox.uimodel.records import SNode, SProperty
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind


def _tree() -> SNode:
    leaf = SNode("0/0/0", ERole.PLAIN_IMAGE, "image", "Leaf")
    middle = SNode("0/0", ERole.LAYOUT_GROUP, "group", "Middle", (leaf, SNode("0/0/1", ERole.OTHER, "x", "Other")))
    return SNode("0", ERole.SCENE_ROOT, "movie", "Root", (middle, SNode("0/1", ERole.OTHER, "x", "Second")))


@pytest.fixture
def widget():
    QApplication.instance() or QApplication([])
    return QTreeWidget()


def test_the_tree_shows_every_node_with_the_first_row_open_and_selected(widget):
    doctree.fill_tree(widget, _tree())
    top = widget.topLevelItem(0)
    assert top.text(0) == "Root" and top.isExpanded() and widget.currentItem() is top
    assert [top.child(i).text(0) for i in range(top.childCount())] == ["Middle", "Second"]
    assert doctree.node_of(top.child(0).child(0)).id == "0/0/0"
    assert doctree.node_of(None) is None


def test_no_root_clears_the_tree(widget):
    doctree.fill_tree(widget, _tree())
    doctree.fill_tree(widget, None)
    assert widget.topLevelItemCount() == 0 and doctree.tree_path(widget) == []


def test_the_selected_row_is_found_again_after_a_refill_and_as_far_as_the_tree_goes(widget):
    doctree.fill_tree(widget, _tree())
    doctree.restore_path(widget, [0, 0, 1])
    assert doctree.tree_path(widget) == [0, 0, 1] and doctree.node_of(widget.currentItem()).name == "Other"
    path = doctree.tree_path(widget)
    doctree.fill_tree(widget, _tree())
    doctree.restore_path(widget, path)
    assert doctree.node_of(widget.currentItem()).name == "Other"
    doctree.restore_path(widget, [0, 1, 5, 5])  # "Second" has no children: the walk stops there
    assert doctree.node_of(widget.currentItem()).name == "Second"


def test_the_property_rows_read_out_label_and_value():
    QApplication.instance() or QApplication([])
    form = QFormLayout()
    found = (SProperty("x", EValueKind.NUMBER, 10.0), SProperty("name", EValueKind.TEXT, "Hi"))
    doctree.add_rows(form, found, lambda key: key.upper())
    rows = [
        (
            form.itemAt(i, QFormLayout.ItemRole.LabelRole).widget().text(),
            form.itemAt(i, QFormLayout.ItemRole.FieldRole).widget(),
        )
        for i in range(2)
    ]
    assert [(label, field.text()) for label, field in rows] == [("X", "10.0"), ("NAME", "Hi")]
    assert all(isinstance(field, QLabel) for _label, field in rows)
