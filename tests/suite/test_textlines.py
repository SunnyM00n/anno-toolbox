"""The project's text lines for every app (``suite.textlines``) as the Texts app answers them (``textedit.linelink``):
read, written into the project's file at once, the listeners told; and the undo stack's step that changes nothing a
document saves."""

from __future__ import annotations

import pytest

from annotoolbox.gamedata.texts.editfile import CEditFile, SEdit
from annotoolbox.suite import textlines
from annotoolbox.suite.document.undo import CUndoStack, SCommand
from annotoolbox.suite.link import links
from annotoolbox.suite.project.project import CProject
from annotoolbox.textedit import linelink, projectpart

GAME = "anno117"


@pytest.fixture
def project(tmp_path):
    return CProject(tmp_path / "project", game=GAME)


@pytest.fixture
def answered(monkeypatch):
    """The two links answered as the Toolbox's window does while the Texts page is not made (no page); whatever
    answered before the test answers again after it."""
    handlers = {
        links.TEXT_LINES: lambda *arguments: linelink.lines(None, *arguments),
        links.WRITE_TEXT_LINE: lambda *arguments: linelink.write(None, *arguments),
    }
    monkeypatch.setattr(links, "_g_providers", handlers)
    yield
    textlines.reset()


def test_without_an_app_that_answers_nothing_is_read_or_written(project, monkeypatch):
    monkeypatch.setattr(links, "_g_providers", {})  # no window of the Toolbox answers
    assert not textlines.available() and textlines.lines(project, GAME) == {}
    with pytest.raises(textlines.CTextLineError):
        textlines.write(project, GAME, "english", "-13", "Timber")
    assert not projectpart.edits_path(project, GAME).exists()


def test_a_line_is_written_into_the_projects_file_at_once_and_read_back(project, answered):
    heard = []
    textlines.listen(lambda game, language, key: heard.append((game, language, key)))
    assert textlines.available() and textlines.lines(project, GAME) == {}  # no file yet: no lines
    assert textlines.write(project, GAME, "german", "-13", "Holzstamm") is None  # the project had none before
    assert textlines.write(project, GAME, "german", "-13", "Stamm\r\nHolz") == "Holzstamm"
    assert textlines.lines(project, GAME) == {"german": {"-13": "Stamm\nHolz"}}  # the files break lines their way
    kept = CEditFile.load(projectpart.edits_path(project, GAME), GAME)
    assert kept.get("german", "-13") == SEdit("Stamm\nHolz")  # the Texts app's own file, its format
    assert heard == [(GAME, "german", "-13")] * 2
    assert textlines.write(project, GAME, "german", "-13", None) == "Stamm\nHolz"  # the game's own shows again
    assert textlines.lines(project, GAME) == {} and len(heard) == 3


def test_the_other_lines_of_the_file_stay(project, answered):
    path = projectpart.edits_path(project, GAME)
    CEditFile(GAME, "english", {"german": {"1": SEdit("eins", "one")}}, {"german": {"wood": "Holz"}}).save(path)
    textlines.write(project, GAME, "english", "2", "two")
    kept = CEditFile.load(path, GAME)
    assert kept.get("german", "1") == SEdit("eins", "one") and kept.m_glossary == {"german": {"wood": "Holz"}}
    assert kept.get("english", "2") == SEdit("two")


def test_a_file_that_is_no_text_edit_file_is_refused_and_left_as_it_is(project, answered):
    path = projectpart.edits_path(project, GAME)
    path.parent.mkdir(parents=True)
    for content in ("[1, 2]", '{"format": 99}', "{not json", ""):
        path.write_text(content, encoding="utf-8", newline="\n")
        with pytest.raises(textlines.CTextLineError):
            textlines.lines(project, GAME)
        with pytest.raises(textlines.CTextLineError):
            textlines.write(project, GAME, "english", "1", "x")
        assert path.read_text(encoding="utf-8") == content


def test_a_listener_is_told_once_and_no_more_after_it_left(project, answered):
    heard = []
    listener = lambda game, language, key: heard.append(key)  # noqa: E731 (one listener, by identity)
    textlines.listen(listener)
    textlines.listen(listener)
    textlines.write(project, GAME, "english", "1", "a")
    textlines.unlisten(listener)
    textlines.write(project, GAME, "english", "2", "b")
    assert heard == ["1"]


class Doc:
    """What the open Texts window gives the link: its document's edits, its game, and the row it shows again."""

    def __init__(self, edits: CEditFile) -> None:
        import threading

        self.m_key, self.shown = GAME, []
        self.doc = type("FakeTextDoc", (), {"m_edits": edits, "m_busy": threading.RLock()})()

    def show_line(self, key: str) -> None:
        self.shown.append(key)


def test_the_open_texts_window_takes_the_line_and_shows_its_row(project):
    page = Doc(CEditFile(GAME, "english", {"german": {"5": SEdit("not kept yet")}}))
    assert linelink.lines(page, project, GAME) == {"german": {"5": "not kept yet"}}  # what it holds, kept or not
    assert linelink.write(page, project, GAME, "german", "-13", "Holzstamm") is None
    assert page.doc.m_edits.get("german", "-13") == SEdit("Holzstamm") and page.shown == ["-13"]
    kept = CEditFile.load(projectpart.edits_path(project, GAME), GAME)
    assert kept.get("german", "-13") == SEdit("Holzstamm") and kept.get("german", "5") is None  # only that line
    page.m_key = "anno1800"  # another game open there: the file alone
    linelink.write(page, project, GAME, "german", "-13", "Stamm")
    assert page.doc.m_edits.get("german", "-13") == SEdit("Holzstamm") and page.shown == ["-13"]


def test_a_neutral_step_is_undone_and_redone_without_making_the_document_unsaved():
    stack, done = CUndoStack(), []
    line = SCommand("text 5", lambda: done.append("undo"), lambda: done.append("redo"), is_neutral=True)
    stack.push(line)
    assert not stack.dirty and stack.undo() == "text 5" and not stack.dirty
    assert stack.redo() == "text 5" and not stack.dirty and done == ["undo", "redo"]
    stack.push(SCommand("move", lambda: None, lambda: None))
    assert stack.dirty  # a change of the file itself
    stack.mark_clean()
    stack.push(line)
    assert not stack.dirty
    stack.undo()
    stack.undo()
    assert stack.dirty  # the move is taken back: no longer what was saved
    stack.redo()
    stack.redo()
    assert not stack.dirty


def test_a_neutral_step_does_not_hide_an_unsaved_change():
    stack = CUndoStack()
    stack.push(SCommand("move", lambda: None, lambda: None))
    stack.push(SCommand("text 5", lambda: None, lambda: None, is_neutral=True))
    assert stack.dirty
    stack.undo()
    assert stack.dirty
    stack.undo()
    assert not stack.dirty
