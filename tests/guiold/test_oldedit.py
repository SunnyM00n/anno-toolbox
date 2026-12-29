"""The old interface page's edit in the project: read when 2070 opens, written after every edit and undo, never over a
file that does not read."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("PySide6")

from tests.guiold.test_stagetext2070 import DIALOG, PATH, editor_over, node_of, stage_point

from annotoolbox.guiold import oldedit, stagetext2070
from annotoolbox.guiold.files import COldGui
from annotoolbox.guiold.guiedit2070 import CGuiEditError, SChange, SGuiEdit, render_edit
from annotoolbox.guiold.guifolder2070 import EDIT_FILE
from annotoolbox.infra.i18n import tr
from annotoolbox.sources import gametree
from annotoolbox.suite.project.project import CProject
from annotoolbox.suite.settings import CSettings
from annotoolbox.uiedit.oldpage import COldWindow


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "game"
    path = root / PATH
    path.parent.mkdir(parents=True)
    path.write_text(DIALOG, encoding="utf-8")
    texts = root / "data/loca/eng/txt/gui.txt"
    texts.parent.mkdir(parents=True)
    texts.write_bytes("# texts\n5=Start\n".encode("utf-16"))
    return gametree.loose_tree(root)


def opened(qt, tmp_path, tree, key: str = "anno2070") -> COldWindow:
    settings = CSettings()
    settings.project = str(tmp_path / "project")
    window = COldWindow(settings)
    window._opened(key, tree)
    window.m_page.m_is_synchronous = True
    window.m_page.resize(1200, 700)
    window.m_page.open(PATH)
    return window


def edit_file(tmp_path):
    return tmp_path / "project" / EDIT_FILE


def type_into(page, text: str) -> None:
    assert stagetext2070.begin(page, *stage_point(page, "STORED"))
    typing = editor_over(page)
    typing.m_box.setPlainText(text)
    typing.commit()


def test_a_commit_is_written_to_the_projects_edit_file_and_read_back_when_the_game_opens_again(qt, tmp_path, tree):
    window = opened(qt, tmp_path, tree)
    type_into(window.m_page, "Goodbye")
    data = json.loads(edit_file(tmp_path).read_text(encoding="utf-8"))
    assert data["changes"][0]["set"] == {"TEXT": "Goodbye"} and data["changes"][0]["uid"] == 2
    again = opened(qt, tmp_path, tree)  # a new window: the edit comes from the file
    assert node_of(again.m_page, "STORED").text == "Goodbye"
    assert len(again.m_page.m_edit.changes) == 1


def test_undo_writes_the_file_again_and_an_empty_edit_stays_a_file(qt, tmp_path, tree):
    window = opened(qt, tmp_path, tree)
    type_into(window.m_page, "Goodbye")
    window.m_page.undo()
    assert "changes" not in json.loads(edit_file(tmp_path).read_text(encoding="utf-8"))  # an empty list is left out
    assert node_of(opened(qt, tmp_path, tree).m_page, "STORED").text == "Hello"


def test_an_edit_that_changes_nothing_writes_no_file(qt, tmp_path, tree):
    opened(qt, tmp_path, tree)
    oldedit.save(edit_file(tmp_path), SGuiEdit())
    assert not edit_file(tmp_path).exists()


def test_a_file_that_does_not_read_is_left_alone_and_the_page_does_not_edit(qt, tmp_path, tree):
    edit_file(tmp_path).parent.mkdir(parents=True)
    edit_file(tmp_path).write_text("{not json", encoding="utf-8")
    window = opened(qt, tmp_path, tree)
    assert (
        not window.m_page.m_is_editable
        and tr("ui.old_edit_file_unreadable", error="\0").split("\0")[0] in window.statusBar().currentMessage()
    )
    assert not stagetext2070.begin(window.m_page, *stage_point(window.m_page, "STORED"))
    assert edit_file(tmp_path).read_text(encoding="utf-8") == "{not json"


def test_the_other_games_pages_are_not_edited_and_write_nothing(qt, tmp_path, tree):
    window = opened(qt, tmp_path, tree, "anno1404")
    assert not window.m_page.m_is_editable
    assert not stagetext2070.begin(window.m_page, *stage_point(window.m_page, "STORED"))
    assert not edit_file(tmp_path).exists()


def test_a_failing_write_is_said_and_the_edit_stays_in_the_page(qt, tmp_path, tree, monkeypatch):
    window = opened(qt, tmp_path, tree)

    def refuse(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(oldedit.carry, "save", refuse)
    type_into(window.m_page, "Goodbye")
    assert "disk full" in window.statusBar().currentMessage() and len(window.m_page.m_edit.changes) == 1


def test_a_stale_edit_is_skipped_with_a_status_line_and_the_rest_of_the_dialog_still_shows(qt, tmp_path, tree):
    oldedit.save(
        edit_file(tmp_path),
        SGuiEdit([SChange(PATH, 2, {"TEXT": "Kept"}, ""), SChange(PATH, 99, {"TEXT": "Gone"}, "")]),
    )
    window = opened(qt, tmp_path, tree)
    assert node_of(window.m_page, "STORED").text == "Kept"
    assert "no longer has" in window.statusBar().currentMessage() and "widget 99" in window.statusBar().currentMessage()


def project_of(tmp_path, game: str = "anno2070") -> CProject:
    return CProject(tmp_path / "project", game=game)


def test_the_build_part_writes_the_dialog_with_the_edit_and_logs_what_it_skipped(tmp_path, tree, monkeypatch):
    oldedit.save(
        edit_file(tmp_path),
        SGuiEdit([SChange(PATH, 2, {"TEXT": "Kept"}, ""), SChange(PATH, 99, {"TEXT": "Gone"}, "")]),
    )
    monkeypatch.setattr(oldedit, "old_files", lambda _settings: COldGui(tree))
    log: list[str] = []
    files = oldedit.PART.render(project_of(tmp_path), None, log.append)
    assert list(files) == [PATH] and b"<TEXT>Kept</TEXT>" in files[PATH] and b"Gone" not in files[PATH]
    assert any("skipped" in line and "widget 99" in line for line in log)


def test_the_projects_ui_part_holds_the_dialog_edit_as_work_for_2070_only(tmp_path):
    from annotoolbox.suite.project import buildparts

    oldedit.save(edit_file(tmp_path), SGuiEdit([SChange(PATH, 2, {"TEXT": "Kept"}, "")]))
    assert buildparts.ui_part().has_work(project_of(tmp_path))
    assert not buildparts.ui_part().has_work(project_of(tmp_path, "anno1404"))
    assert not oldedit.has_work(project_of(tmp_path / "other"))  # no file


def test_an_edit_that_changes_nothing_is_no_work_and_a_file_that_does_not_read_is(tmp_path):
    oldedit.save(edit_file(tmp_path), SGuiEdit([SChange(PATH, 2, {"TEXT": "A"}, "")]))
    edit_file(tmp_path).write_text(render_edit(SGuiEdit()), encoding="utf-8")
    assert not oldedit.has_work(project_of(tmp_path))
    edit_file(tmp_path).write_text("{not json", encoding="utf-8")
    assert oldedit.has_work(project_of(tmp_path))


def test_the_build_part_stops_with_the_reason_for_a_file_that_does_not_read_or_a_refused_edit(
    tmp_path, tree, monkeypatch
):
    monkeypatch.setattr(oldedit, "old_files", lambda _settings: COldGui(tree))
    edit_file(tmp_path).parent.mkdir(parents=True)
    edit_file(tmp_path).write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="does not read"):
        oldedit.PART.render(project_of(tmp_path), None, print)
    with pytest.raises(CGuiEditError):  # and the damaged file is never written over
        oldedit.save(edit_file(tmp_path), SGuiEdit([SChange(PATH, 2, {"TEXT": "A"}, "")]))
    assert edit_file(tmp_path).read_text(encoding="utf-8") == "{not json"
    edit_file(tmp_path).unlink()
    oldedit.save(
        edit_file(tmp_path), SGuiEdit([SChange(PATH, 2, {"BACKGROUND": "no/such.bkg"}, "")])
    )  # a file the game lacks
    with pytest.raises(ValueError, match="refused"):
        oldedit.PART.render(project_of(tmp_path), None, print)


def test_an_edit_file_read_gives_the_changes_it_holds(tmp_path):
    path = edit_file(tmp_path)
    oldedit.save(path, SGuiEdit([SChange(PATH, 2, {"TEXT": "Hi"}, "TEST/STORED")]))
    assert oldedit.load(path).changes[0].props == {"TEXT": "Hi"}
    assert render_edit(oldedit.load(path)) == path.read_text(encoding="utf-8")
    assert oldedit.load(tmp_path / "none.json").is_empty()
