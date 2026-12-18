"""``uiengine/docfacade``: a Phoenix file through ``IUiDocument``: its tree, properties and tracks, and every edit
made through ``apply`` taken back and made again on the document's history."""

from __future__ import annotations

import uuid

import pytest
from tests.uiedit.uieditfakes import GEN, KEYED, WIDGET, keyed_file
from tests.uiengine.docfakes import add_group

from annotoolbox.sources import gametree
from annotoolbox.uiengine import docfacade, uidoc, uifiles
from annotoolbox.uimodel.edit import EEditOp, SEdit
from annotoolbox.uimodel.protocols import IUiDocument
from annotoolbox.uimodel.records import SNode
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind


def _document(ui_tree, key: str = WIDGET) -> docfacade.CPhoenixDocument:
    files = uifiles.CUiFiles(ui_tree)
    return docfacade.CPhoenixDocument(uidoc.CUiDoc(files, key, files.read(key)))


def _walk(node: SNode):
    yield node
    for child in node.children:
        yield from _walk(child)


def _first(document, role: ERole) -> SNode:
    return next(node for node in _walk(document.tree()) if node.role is role)


def test_the_facade_is_a_document_and_names_the_phoenix_source(ui_tree):
    document = _document(ui_tree)
    assert isinstance(document, IUiDocument) and document.source == "phoenix"
    assert document.capabilities() >= {EEditOp.SET_PROPERTY, EEditOp.MOVE, EEditOp.RENAME, EEditOp.REMOVE}


def test_the_tree_is_the_files_elements_with_roles_and_provenance(ui_tree):
    root = _document(ui_tree).tree()
    kinds = [node.source_class for node in _walk(root)]
    assert root.role is ERole.SCENE_ROOT and kinds[0] == "template" and "image" in kinds and "label" in kinds
    assert all(node.provenance is not None and node.provenance.file == WIDGET for node in _walk(root))
    assert len({node.id for node in _walk(root)}) == len(kinds)


def test_the_properties_are_typed_fields_the_file_stores(ui_tree):
    document = _document(ui_tree)
    image = _first(document, ERole.PLAIN_IMAGE)
    found = {prop.key: prop for prop in document.properties(image)}
    assert found["Position"].kind is EValueKind.VECTOR and found["Position"].is_editable
    assert all(prop.evidence is not None and prop.evidence.is_proof for prop in found.values())


def test_a_property_edit_is_made_and_taken_back_on_the_history(ui_tree):
    document = _document(ui_tree)
    image = _first(document, ERole.PLAIN_IMAGE)
    command = document.apply(SEdit(EEditOp.SET_PROPERTY, image.id, "Position", (7.0, 8.0, 0.0)))
    assert command is document.history.m_commands[0] and command.label == "set Position"
    assert {prop.key: prop.value for prop in document.properties(image)}["Position"] == (7.0, 8.0, 0.0)
    document.history.undo()
    assert {prop.key: prop.value for prop in document.properties(image)}["Position"] != (7.0, 8.0, 0.0)
    assert document.m_doc.to_bytes() == document.m_doc.m_original
    document.history.redo()
    assert {prop.key: prop.value for prop in document.properties(image)}["Position"] == (7.0, 8.0, 0.0)


def test_move_rename_and_remove_each_undo_to_the_original_bytes(ui_tree):
    document = _document(ui_tree)
    image, label = (
        _first(document, ERole.PLAIN_IMAGE),
        next(node for node in _walk(document.tree()) if node.source_class == "label"),
    )
    commands = [
        document.apply(SEdit(EEditOp.MOVE, image.id, value=(50.0, 60.0, 0.0))),
        document.apply(SEdit(EEditOp.RENAME, image.id, value="Renamed")),
        document.apply(SEdit(EEditOp.REMOVE, label.id)),
    ]
    names = [node.name for node in _walk(document.tree())]
    assert "Renamed" in names and label.name not in names
    for _command in reversed(commands):
        document.history.undo()
    assert document.m_doc.to_bytes() == document.m_doc.m_original
    assert label.id in [node.id for node in _walk(document.tree())]


def test_an_edit_the_source_does_not_take_or_on_nothing_is_refused(ui_tree):
    document = _document(ui_tree)
    with pytest.raises(ValueError, match="not supported"):
        document.apply(SEdit(EEditOp.ADD, "x"))
    with pytest.raises(ValueError, match="3 numbers"):
        document.apply(SEdit(EEditOp.MOVE, _first(document, ERole.PLAIN_IMAGE).id, value=(1.0, 2.0)))
    with pytest.raises(ValueError, match="no element"):
        document.apply(SEdit(EEditOp.REMOVE, "no-such-guid"))


def test_the_tracks_are_the_animations_keys_and_a_key_edit_undoes(ui_tree, tmp_path):
    (tmp_path / "game" / GEN / KEYED).write_bytes(keyed_file())
    document = _document(gametree.loose_tree(tmp_path / "game"), KEYED)
    (track,) = document.tracks(document.tree())
    assert [(key.time_s, key.value, key.ease) for key in track.keys] == [(0.0, 0.0, "Linear"), (1.0, 1.0, "Linear")]
    assert document.tracks(_first(document, ERole.PLAIN_IMAGE)) == ()  # the tracks are the file's, on its root
    document.apply(SEdit(EEditOp.SET_KEY, track.node_id, track.property_key, 0.5, index=1.0))
    (changed,) = document.tracks(document.tree())
    assert [key.value for key in changed.keys] == [0.0, 0.5]
    document.history.undo()
    assert [key.value for key in document.tracks(document.tree())[0].keys] == [0.0, 1.0]
    document.apply(SEdit(EEditOp.SET_KEY, track.node_id, track.property_key, 0.25, index=0.5))
    assert [key.time_s for key in document.tracks(document.tree())[0].keys] == [0.0, 0.5, 1.0]
    document.history.undo()
    assert document.m_doc.to_bytes() == document.m_doc.m_original
    with pytest.raises(ValueError, match="no track"):
        document.apply(SEdit(EEditOp.SET_KEY, track.node_id, "99", 0.5, index=0.0))


def test_an_edit_that_changed_nothing_is_refused_even_on_a_full_undo_stack(ui_tree):
    document = _document(ui_tree)
    image = _first(document, ERole.PLAIN_IMAGE)
    for step in range(document.history.m_limit + 5):  # past the limit the index no longer moves
        command = document.apply(SEdit(EEditOp.SET_PROPERTY, image.id, "Position", (float(step + 1), 0.0, 0.0)))
        assert command is document.history.top()
    assert document.history.m_index == document.history.m_limit
    with pytest.raises(ValueError, match="changed nothing"):
        document.apply(SEdit(EEditOp.SET_PROPERTY, image.id, "Position", (float(step + 1), 0.0, 0.0)))
    assert len(document.history.m_commands) == document.history.m_limit  # nothing was pushed by the refused edit


def test_ids_are_unique_and_a_groups_children_are_named_by_the_group(ui_tree):
    document = _document(ui_tree)
    group = add_group(document.m_doc)
    ids = [node.id for node in _walk(document.tree())]
    assert len(ids) == len(set(ids))
    (inside,) = (node for node in _walk(document.tree()) if node.name == "InGroup")
    assert inside.id.count("/") == 1 and inside.id.split("/")[0] == str(uuid.UUID(bytes_le=group["guid"]))
    document.apply(SEdit(EEditOp.RENAME, inside.id, value="Inner"))
    assert "Inner" in [node.name for node in _walk(document.tree())]


def test_reading_a_document_builds_the_element_index_once_and_again_after_an_edit(ui_tree, monkeypatch):
    from annotoolbox.uiengine import elements
    from annotoolbox.uimodel import transfer

    document = _document(ui_tree)
    made = []
    real = elements.tree
    monkeypatch.setattr(elements, "tree", lambda *args: made.append(1) or real(*args))
    transfer.read_document(document)
    assert len(made) == 1  # not once for each node
    image = _first(document, ERole.PLAIN_IMAGE)
    document.apply(SEdit(EEditOp.MOVE, image.id, value=(9.0, 9.0, 0.0)))
    transfer.read_document(document)
    assert len(made) == 2
