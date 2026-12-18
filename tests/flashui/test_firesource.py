"""``flashui/firesource`` and ``uimodel/transfer``: the Fire source's record, and an open document of any
source reads whole into the transfer model."""

from __future__ import annotations

import pytest
from tests.flashui.flashuifakes import animated_movie, movie_bytes

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from annotoolbox.flashui import fireplace, firesource
from annotoolbox.flashui.docfacade import CFlashDocument
from annotoolbox.flashui.uidoc import CMovieDoc
from annotoolbox.flashui.uiproject import CProject
from annotoolbox.formats import feuwrite
from annotoolbox.uimodel import sources, transfer
from annotoolbox.uimodel.edit import EEditOp, SEdit
from annotoolbox.uimodel.records import EMotionTrigger


def _document() -> CFlashDocument:
    QApplication.instance() or QApplication([])
    return CFlashDocument(CMovieDoc("test.feu", feuwrite.write(animated_movie()), CProject()))


def test_the_source_has_the_layers_parts_a_movie_gives_and_none_it_lacks():
    source = firesource.make_source(lambda shell: None)
    assert source.key == sources.FLASH and source.games == ("anno2205",) and not source.does_take_game
    assert source.drawing is not None and len(source.shapes) == 1 and source.checks is not None and source.hits is None


def test_a_document_reads_whole_into_the_transfer_model():
    found = transfer.read_document(_document())
    assert found.source == "flash" and len(found.scenes) == 1
    root = found.scenes[0].root
    stage = root.children[0]
    assert [state.name for state in found.states[stage.id]] == ["up", "down"]
    (motion,) = found.motions
    assert motion.trigger is EMotionTrigger.SHOW and motion.duration_s == pytest.approx(1 / 30)
    assert {track.property_key for track in motion.tracks} == {"depth 1 position", "depth 1 alpha"}
    assert root.id in found.properties or any(found.properties.values())


def test_the_transfer_model_is_a_copy_the_later_edit_does_not_change():
    document = _document()
    found = transfer.read_document(document)
    place = document.tree().children[0].children[0]
    before = {prop.key: prop.value for prop in found.properties[place.id]}
    document.apply(SEdit(EEditOp.MOVE, place.id, value=(5.0, 6.0)))
    assert {prop.key: prop.value for prop in found.properties[place.id]} == before
    again = {prop.key: prop.value for prop in transfer.read_document(document).properties[place.id]}
    assert (again["x"], again["y"]) == (5.0, 6.0) and (before["x"], before["y"]) != (5.0, 6.0)


def test_an_edit_made_through_the_view_comes_back_from_the_edit_file_and_places_in_the_frame(tmp_path):
    original = movie_bytes()
    project = CProject(tmp_path / "edits.json")
    document = CFlashDocument(CMovieDoc("test.feu", original, project))
    text = next(node for node in _walk(document.tree()) if node.source_class == "text")
    document.apply(SEdit(EEditOp.SET_PROPERTY, text.id, "text", "Neu"))
    again = CFlashDocument(CMovieDoc("test.feu", original, CProject.load(project.save())))
    assert [item.text for item in _text_items(again) if item.kind == "text"] == ["Neu"]
    assert again.history.undo() == "text" and again.m_doc.data() == original  # the loaded edit is undoable too
    assert [item.text for item in _text_items(document) if item.kind == "text"] == ["Neu"]
    document.history.undo()
    assert document.m_doc.data() == original
    assert [item.text for item in _text_items(document) if item.kind == "text"] == ["Hello"]


def _text_items(document: CFlashDocument) -> list:
    return fireplace.place(document.m_doc.m_movie).items


def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)
