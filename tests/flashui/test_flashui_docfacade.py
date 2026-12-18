"""``flashui/docfacade``: a movie through ``IUiDocument``: its tree, properties, and the edits made through ``apply``,
each taken back and made again on the movie's history, the edit file following."""

from __future__ import annotations

import pytest
from tests.fakes import FakeFiles
from tests.othergames.othergamesfakes import MOVIE, ui_files

from annotoolbox.flashui.docfacade import CFlashDocument
from annotoolbox.flashui.uidoc import CMovieDoc
from annotoolbox.flashui.uiproject import CProject
from annotoolbox.formats import feuedit
from annotoolbox.othergames import ui2205
from annotoolbox.uimodel.edit import EEditOp, SEdit
from annotoolbox.uimodel.protocols import IUiDocument
from annotoolbox.uimodel.records import SNode
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind


def _document() -> tuple[CFlashDocument, CProject]:
    project = CProject()
    doc = CMovieDoc(MOVIE, ui_files()[MOVIE], project, ui2205.CUiFiles(FakeFiles(ui_files())))
    return CFlashDocument(doc), project


def _walk(node: SNode):
    yield node
    for child in node.children:
        yield from _walk(child)


def _find(document: CFlashDocument, kind: str, label_start: str = "") -> SNode:
    return next(n for n in _walk(document.tree()) if n.source_class == kind and n.name.startswith(label_start))


def _values(document: CFlashDocument, node: SNode) -> dict:
    return {prop.key: prop.value for prop in document.properties(node)}


def test_the_facade_is_a_document_of_the_flash_source_that_takes_text_and_moves():
    document, _project = _document()
    assert isinstance(document, IUiDocument) and document.source == "flash"
    assert document.capabilities() == {EEditOp.SET_PROPERTY, EEditOp.MOVE}
    assert (document.states(document.tree()), document.tracks(document.tree()), document.slots()) == ((), (), ())


def test_the_tree_has_the_rows_of_the_movie_with_roles_and_ids_by_position():
    root = _document()[0].tree()
    assert root.role is ERole.SCENE_ROOT and root.id == "0"
    assert [child.source_class for child in root.children] == ["timeline", "group", "group", "group", "group", "group"]
    assert [n.role for n in _walk(root) if n.source_class == "icon"] == [ERole.PLAIN_IMAGE]
    ids = [node.id for node in _walk(root)]
    assert len(set(ids)) == len(ids) and root.children[0].children[0].id == "0/0/0"
    assert all(node.provenance is not None and node.provenance.file == MOVIE for node in _walk(root))


def test_the_properties_are_typed_and_only_what_the_edit_file_changes_is_editable():
    document, _project = _document()
    text = _find(document, "text")
    found = {prop.key: prop for prop in document.properties(text)}
    assert found["text"].value == "Hello" and found["text"].kind is EValueKind.TEXT and found["text"].is_editable
    assert found["id"].kind is EValueKind.NUMBER and not found["id"].is_editable
    place = _find(document, "place", '"mcRoot"')
    placed = {prop.key: prop for prop in document.properties(place)}
    assert placed["x"].value == 10.0 and placed["x"].is_editable and not placed["depth"].is_editable


def test_a_text_edit_reaches_the_edit_file_and_undo_and_redo_follow_the_history():
    document, project = _document()
    text = _find(document, "text")
    command = document.apply(SEdit(EEditOp.SET_PROPERTY, text.id, "text", "Neu"))
    assert command.label == "text" and _values(document, text)["text"] == "Neu" and len(project.m_edits[MOVIE]) == 1
    assert document.history.undo() == "text"
    assert _values(document, text)["text"] == "Hello" and not project.m_edits.get(MOVIE)
    assert document.m_doc.data() == ui_files()[MOVIE]
    assert document.history.redo() == "text" and _values(document, text)["text"] == "Neu"


def test_a_placement_moves_in_pixels_and_undoes():
    document, project = _document()
    place = _find(document, "place", '"mcRoot"')
    document.apply(SEdit(EEditOp.MOVE, place.id, value=(30.0, 12.5)))
    values = _values(document, place)
    assert (values["x"], values["y"]) == (30.0, 12.5) and project.m_edits[MOVIE][0].op == "move"
    document.history.undo()
    assert _values(document, place)["x"] == 10.0 and document.m_doc.data() == ui_files()[MOVIE]


def test_an_edit_that_is_not_supported_or_not_possible_is_refused_and_leaves_no_trace():
    document, project = _document()
    text, stage = _find(document, "text"), document.tree().children[0]
    with pytest.raises(ValueError, match="not supported"):
        document.apply(SEdit(EEditOp.REMOVE, text.id))
    with pytest.raises(ValueError, match="no element"):
        document.apply(SEdit(EEditOp.SET_PROPERTY, "9/9", "text", "x"))
    with pytest.raises(ValueError, match="not changed"):
        document.apply(SEdit(EEditOp.SET_PROPERTY, text.id, "variable", "x"))
    with pytest.raises(ValueError, match="only a placement"):
        document.apply(SEdit(EEditOp.MOVE, stage.id, value=(1.0, 1.0)))
    with pytest.raises(ValueError, match="2 numbers"):
        document.apply(SEdit(EEditOp.MOVE, _find(document, "place", '"mcRoot"').id, value=(1.0,)))
    with pytest.raises(feuedit.CEditError):
        document.m_doc.edit(feuedit.SEdit("text", 77, {"text": "x"}))
    assert project.m_edits.get(MOVIE, []) == [] and not document.history.dirty


def test_setting_a_placements_x_or_y_is_a_move_that_keeps_the_other_coordinate():
    document, project = _document()
    place = _find(document, "place", '"mcRoot"')
    before = _values(document, place)
    document.apply(SEdit(EEditOp.SET_PROPERTY, place.id, "x", 33.0))
    assert (_values(document, place)["x"], _values(document, place)["y"]) == (33.0, before["y"])
    assert project.m_edits[MOVIE][0].op == "move"
    document.apply(SEdit(EEditOp.SET_PROPERTY, place.id, "y", 4.5))
    assert (_values(document, place)["x"], _values(document, place)["y"]) == (33.0, 4.5)
    document.history.undo()
    document.history.undo()
    assert document.m_doc.data() == ui_files()[MOVIE]


def test_an_edit_to_the_value_a_row_has_pushes_nothing():
    document, project = _document()
    place = _find(document, "place", '"mcRoot"')
    with pytest.raises(ValueError, match="changed nothing"):
        document.apply(SEdit(EEditOp.SET_PROPERTY, place.id, "x", _values(document, place)["x"]))
    assert document.history.top() is None and not project.m_edits.get(MOVIE)
