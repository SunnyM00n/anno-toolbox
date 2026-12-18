"""``guiold/docfacade``: an old-interface dialog through ``IUiDocument``: its tree, its properties with the edit's
changes on top, and the edits made through ``apply`` recorded in the ``SGuiEdit`` and taken back on the history."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("numpy")

from annotoolbox.guiold import files, guiedit2070
from annotoolbox.guiold.docfacade import COldDocument
from annotoolbox.sources import gametree
from annotoolbox.uimodel.edit import EEditOp, SEdit
from annotoolbox.uimodel.protocols import IUiDocument
from annotoolbox.uimodel.records import SNode
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind

PATH = "data/config/gui/menudefinitions/edit.dlg"
DIALOG = """<FRAME><PATHID>EDIT</PATHID><UNIQUEID>1</UNIQUEID><CAPTION>Title</CAPTION>
<PANEL><PATHID>BODY</PATHID><UNIQUEID>2</UNIQUEID><EXTENT><WIDTH>9</WIDTH><HEIGHT>9</HEIGHT></EXTENT>
<BUTTON><PATHID>OK</PATHID><UNIQUEID>3</UNIQUEID><VISIBLE>1</VISIBLE></BUTTON></PANEL>
<LABEL><PATHID>NOTE</PATHID></LABEL></FRAME>"""


def _document(tmp_path: Path) -> tuple[COldDocument, guiedit2070.SGuiEdit]:
    target = tmp_path / "game" / PATH
    target.parent.mkdir(parents=True)
    target.write_text(DIALOG, encoding="utf-8")
    edit = guiedit2070.SGuiEdit()
    return COldDocument(files.COldGui(gametree.loose_tree(tmp_path / "game")), PATH, edit), edit


def _walk(node: SNode):
    yield node
    for child in node.children:
        yield from _walk(child)


def _node(document: COldDocument, name: str) -> SNode:
    return next(node for node in _walk(document.tree()) if node.name == name)


def _values(document: COldDocument, name: str) -> dict:
    return {prop.key: prop.value for prop in document.properties(_node(document, name))}


def test_the_facade_is_a_document_of_the_old_source_that_sets_and_hides():
    document = COldDocument(files.COldGui(gametree.loose_tree(Path("."))), PATH)
    assert isinstance(document, IUiDocument) and document.source == "old"
    assert document.capabilities() == {EEditOp.SET_PROPERTY, EEditOp.REMOVE}


def test_the_tree_is_the_dialogs_widgets_named_by_uid_or_by_their_path(tmp_path):
    document, _edit = _document(tmp_path)
    root = document.tree()
    assert (root.id, root.role, root.name) == ("1", ERole.SCENE_ROOT, "EDIT")
    assert [(node.id, node.role) for node in _walk(root)][1:] == [
        ("2", ERole.FRAME_PANEL), ("3", ERole.BUTTON_CORE), ("EDIT/NOTE", ERole.OTHER)
    ]  # fmt: skip
    assert all(node.provenance is not None and node.provenance.file == PATH for node in _walk(root))


def test_the_properties_are_the_files_texts_and_the_edits_changes_show_on_top(tmp_path):
    document, edit = _document(tmp_path)
    found = {prop.key: prop for prop in document.properties(_node(document, "EDIT"))}
    assert (
        found["CAPTION"].value == "Title" and found["CAPTION"].kind is EValueKind.TEXT and found["CAPTION"].is_editable
    )
    body = {prop.key: prop for prop in document.properties(_node(document, "BODY"))}
    assert body["EXTENT"].kind is EValueKind.VECTOR and not body["EXTENT"].is_editable
    assert _values(document, "NOTE") == {} and not edit.changes


def test_a_property_change_is_recorded_and_undo_and_redo_follow_the_history(tmp_path):
    document, edit = _document(tmp_path)
    command = document.apply(SEdit(EEditOp.SET_PROPERTY, "2", "VISIBLE", 0))
    (change,) = edit.changes
    assert (change.file, change.uid, change.props, change.path) == (PATH, 2, {"VISIBLE": "0"}, "EDIT/BODY")
    assert command.label == "set VISIBLE" and _values(document, "BODY")["VISIBLE"] == "0"
    assert document.history.undo() == "set VISIBLE" and edit.is_empty() and "VISIBLE" not in _values(document, "BODY")
    assert document.history.redo() == "set VISIBLE" and edit.changes == [change]
    assert guiedit2070.read_edit(guiedit2070.render_edit(edit)).changes[0].props == {"VISIBLE": "0"}


def test_a_widget_is_hidden_in_the_edit_and_the_game_files_stay_as_they_are(tmp_path):
    document, edit = _document(tmp_path)
    document.apply(SEdit(EEditOp.REMOVE, "3"))
    (hiding,) = edit.hidden
    assert (hiding.file, hiding.uid, hiding.path) == (PATH, 3, "EDIT/BODY/OK")
    assert _values(document, "OK")["VISIBLE"] == "1"  # the dialog itself is never changed
    document.history.undo()
    assert edit.is_empty()
    assert (tmp_path / "game" / PATH).read_text(encoding="utf-8") == DIALOG


def test_an_edit_the_old_interface_refuses_leaves_the_edit_empty(tmp_path):
    document, edit = _document(tmp_path)
    refused = [
        (SEdit(EEditOp.MOVE, "2", value=(1, 1)), "not supported"),
        (SEdit(EEditOp.SET_PROPERTY, "99", "VISIBLE", 0), "no widget"),
        (SEdit(EEditOp.SET_PROPERTY, "EDIT/NOTE", "VISIBLE", 0), "UNIQUEID"),
        (SEdit(EEditOp.SET_PROPERTY, "2", "UNIQUEID", 7), "not a property"),
        (SEdit(EEditOp.SET_PROPERTY, "2", "visible", 0), "not a property"),
        (SEdit(EEditOp.SET_PROPERTY, "2", "EXTENT", 5), "text or a number"),
        (SEdit(EEditOp.SET_PROPERTY, "2", "VISIBLE", (1, 2)), "text or a number"),
    ]
    for edit_asked, why in refused:
        with pytest.raises(ValueError, match=why):
            document.apply(edit_asked)
    assert edit.is_empty() and document.history.m_commands == []


def test_an_undo_takes_back_the_change_it_made_not_an_equal_earlier_one(tmp_path):
    document, edit = _document(tmp_path)
    for value in (1, 2, 1):
        document.apply(SEdit(EEditOp.SET_PROPERTY, "2", "X", value))
    assert [change.props["X"] for change in edit.changes] == ["1", "2", "1"]
    document.history.undo()
    assert [change.props["X"] for change in edit.changes] == ["1", "2"] and _values(document, "BODY")["X"] == "2"
    with pytest.raises(ValueError, match="changed nothing"):
        document.apply(SEdit(EEditOp.SET_PROPERTY, "2", "X", 2))


def test_hiding_a_widget_twice_changes_nothing_the_second_time(tmp_path):
    document, edit = _document(tmp_path)
    document.apply(SEdit(EEditOp.REMOVE, "3"))
    with pytest.raises(ValueError, match="changed nothing"):
        document.apply(SEdit(EEditOp.REMOVE, "3"))
    assert len(edit.hidden) == 1 and len(document.history.m_commands) == 1


def test_a_plain_number_is_a_number_a_pair_a_vector():
    from annotoolbox.guiold import docfacade

    assert docfacade._kind_of(3) is EValueKind.NUMBER and docfacade._kind_of(0.5) is EValueKind.NUMBER
    assert docfacade._kind_of((1, 2)) is EValueKind.VECTOR and docfacade._kind_of("a") is EValueKind.TEXT
