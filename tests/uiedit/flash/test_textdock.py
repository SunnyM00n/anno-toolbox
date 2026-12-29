"""The Flash UI editor's game texts in its window, offscreen (``uiedit.flash.textdock``): read when a movie opens, drawn
on the stage, edited as a line of the project's text edits, and what a missing install, file or entry shows."""

from __future__ import annotations

import functools
import hashlib

import pytest
from tests.flashui.gametextfakes import CONTROLLER, SCREEN, game_files
from tests.othergames.othergamesfakes import MOVIE, make_game

from annotoolbox.infra.i18n import tr
from annotoolbox.suite import textlines
from annotoolbox.suite.link import links
from annotoolbox.suite.project.project import CProject

GAME = "anno2205"
PLAY = "Play [GUIDNAME 2000] & win [AMOUNT] credits"


@pytest.fixture
def answered(monkeypatch):
    """The text lines answered as the Toolbox's window does while the Texts page is not made."""
    from annotoolbox.textedit import linelink

    handlers = {
        links.TEXT_LINES: lambda *arguments: linelink.lines(None, *arguments),
        links.WRITE_TEXT_LINE: lambda *arguments: linelink.write(None, *arguments),
    }
    monkeypatch.setattr(links, "_g_providers", handlers)
    yield handlers
    textlines.reset()


@pytest.fixture
def make_window(tmp_path, monkeypatch, qt):
    """``make_window(files, has_host=True)``: the editor over an install of ``files`` with the movie ``SCREEN``
    open; with a host it has the project ``tmp_path / "project"`` and keeps its choices in ``kept``."""
    from PySide6.QtCore import QSettings

    from annotoolbox.flashui import gametexts
    from annotoolbox.uiedit.flash import textdock
    from annotoolbox.uiedit.flash.window import CEditorWindow

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "settings"))  # not the user's
    monkeypatch.setattr(CEditorWindow, "is_synchronous", True)
    store = functools.partial(gametexts.CGameTexts, m_controller=CONTROLLER)  # the fake's controller has no package
    monkeypatch.setattr(textdock.gametexts, "CGameTexts", store)
    made, kept, asked = [], {}, []

    def make(files=None, has_host: bool = True, movie: str = SCREEN, project_game: str | None = GAME):
        game = make_game(tmp_path, game_files() if files is None else files)
        if project_game is not None:  # None: the folder holds no project
            CProject(tmp_path / "project", mod_id="my-mod", name="My mod", game=project_game).save()
        host = textdock.SHost(
            lambda: tmp_path / "project", kept, lambda: kept.__setitem__("saved", True),
            lambda game: asked.append(f"new {game}"), lambda: asked.append("open"),
        ) if has_host else None  # fmt: skip
        window = CEditorWindow(str(game), None, is_last_game=False, host=host)
        window.open_movie(movie)
        made.append(window)
        return window

    make.kept, make.game, make.asked = kept, tmp_path / "Anno 2205", asked
    yield make
    for window in made:
        window.m_project.m_saved = window.m_project.to_json()  # closing asks about unsaved edits otherwise
        window.close()


def project_lines(tmp_path) -> dict:
    return textlines.lines(CProject.open(tmp_path / "project"), GAME)


def game_state(folder) -> dict[str, str]:
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in folder.rglob("*") if path.is_file()}


def editor_over(window):
    from annotoolbox.uiedit import textoverlay

    return window.m_preview.findChild(textoverlay.CTextEditor)


def rows(listing) -> list[list[str]]:
    items = [listing.topLevelItem(row) for row in range(listing.topLevelItemCount())]
    return [[item.text(column) for column in range(listing.columnCount())] for item in items]


def test_an_opened_movie_shows_its_game_texts_on_the_stage_and_lists_them_with_its_data_fields(make_window, answered):
    window = make_window()
    tools = window.m_game_texts
    assert sorted(area.line for area in window.m_texts) == ["", "1001"]  # the unnamed field keeps the movie's text
    assert tools.stage_lines(None).by_instance[(6, "btn")].text == "Play Arctic & win 12 credits"
    assert [row[:3] for row in rows(tools.m_line_list)] == [
        ["1001", "Text", "Screen.btn"],
        ["1002", "Default text", "Screen.btn"],
        ["1003", "Tooltip", "Screen.btn"],
    ]
    assert rows(tools.m_line_list)[0][3] == PLAY
    assert rows(tools.m_field_list) == [
        ["label", "the screen's own code", "", "", "Screen"],
        ["Title", "the game's data", "String", "'Title'", "ScreenFrameBase"],
    ]
    assert tools.m_store.m_table.m_entries_read == 4  # the three and the inserted one, of six


def test_the_switch_shows_the_texts_as_written_with_their_placeholders_marked(make_window, answered):
    window = make_window()
    tools = window.m_game_texts
    filled = window.m_preview.pixmap().toImage()
    tools.m_raw_action.setChecked(True)
    line = tools.stage_lines(None).by_instance[(6, "btn")]
    assert line.text == PLAY and line.marks == ((5, 20), (27, 35))
    assert window.m_preview.pixmap().toImage() != filled  # the stage was drawn again, with the tokens


def test_a_text_edited_on_the_stage_is_a_line_of_the_projects_text_edits_and_one_undo_step(
    make_window, answered, tmp_path
):
    from annotoolbox.gamedata.texts.editfile import CEditFile
    from annotoolbox.textedit import projectpart
    from annotoolbox.uiedit.flash import stagetext

    window = make_window()
    before = game_state(make_window.game)
    area = next(area for area in window.m_texts if area.line == "1001")
    assert stagetext.begin(window, area.left + 2, area.top + 2)
    typing = editor_over(window)
    assert typing.text() == PLAY  # the text as written, whatever the stage shows
    chip = typing.m_chip.text()
    assert "1001" in chip and "other.feu" in chip and "ui_release.feu" in chip  # it says what is edited, and where else
    typing.m_box.setPlainText("Start [GUIDNAME 2000] for [AMOUNT]")
    typing.commit()
    assert project_lines(tmp_path) == {"english": {"1001": "Start [GUIDNAME 2000] for [AMOUNT]"}}
    kept = CEditFile.load(projectpart.edits_path(CProject.open(tmp_path / "project"), GAME), GAME)
    assert kept.get("english", "1001").text.startswith("Start")  # the Texts app's own file holds it
    assert window.m_game_texts.stage_lines(None).by_instance[(6, "btn")].text == "Start Arctic for 12"
    assert rows(window.m_game_texts.m_line_list)[0][3].startswith("Start")
    assert not window.m_project.unsaved  # the movie's edit file did not change
    window.undo()
    assert project_lines(tmp_path) == {}
    assert window.m_game_texts.stage_lines(None).by_instance[(6, "btn")].text == "Play Arctic & win 12 credits"
    window.redo()
    assert project_lines(tmp_path)["english"]["1001"].startswith("Start")
    assert game_state(make_window.game) == before  # the game's files are never written


def test_a_dropped_placeholder_is_written_and_warned_about(make_window, answered, tmp_path):
    window = make_window()
    assert window.m_game_texts.write("1001", "Start [GUIDNAME 2000]")
    assert project_lines(tmp_path) == {"english": {"1001": "Start [GUIDNAME 2000]"}}  # a warning does not block
    assert "[AMOUNT]" in window.statusBar().currentMessage()
    assert window.m_game_texts.write("1001", PLAY)  # the game's own text again: the project's line goes
    assert project_lines(tmp_path) == {}


def test_a_line_written_by_the_texts_app_shows_on_the_stage(make_window, answered, tmp_path):
    window = make_window()
    textlines.write(CProject.open(tmp_path / "project"), GAME, "english", "2000", "Tundra")
    assert window.m_game_texts.stage_lines(None).by_instance[(6, "btn")].text == "Play Tundra & win 12 credits"


def test_the_properties_show_the_game_text_of_the_selected_instance_and_check_it_live(make_window, answered):
    from annotoolbox.uiedit.flash import linepanel

    window = make_window()
    tools = window.m_game_texts
    tools.m_line_list.setCurrentItem(tools.m_line_list.topLevelItem(0))  # the text 1001, picked in the dock
    panel = window.m_props.findChild(linepanel.CLinePanel)
    assert panel is tools.m_panel and panel.m_box.toPlainText() == PLAY and not panel.m_apply.isEnabled()
    assert "other.feu" in panel.m_note.text() and "1 other texts insert it" in panel.m_note.text()
    assert not panel.m_open.isVisibleTo(panel)  # no Texts page answers in this test
    panel.m_box.setPlainText("Play [GUIDNAME 2000] [AMOUNTT] [GUI_COLOR Rde] [AMOUNT")
    said = panel.m_problems.text().splitlines()
    assert said == [
        "The placeholder [AMOUNT] is gone",
        "[AMOUNT is not a whole placeholder",
        "The game knows no placeholder [AMOUNTT]",
        "The game knows no placeholder [GUI_COLOR Rde]",
    ]  # English is the source: a placeholder it gains is not held against another text
    assert panel.m_apply.isEnabled()
    panel.m_box.setPlainText("Play [AMOUNT] of [GUIDNAME 2000]")  # the same set, another order
    assert panel.m_problems.text() == ""
    panel.m_apply.click()
    assert tools.shown("1001") == "Play [AMOUNT] of [GUIDNAME 2000]"
    assert window.m_props.findChild(linepanel.CLinePanel).m_revert.isEnabled()


def test_a_translation_is_held_against_the_english_text(make_window, answered, tmp_path):
    window = make_window()
    tools = window.m_game_texts
    tools.m_language.setCurrentIndex(tools.m_language.findData("german"))
    assert (
        make_window.kept["text_language"] == "german" and make_window.kept["saved"] is True
    )  # kept through the Toolbox's settings
    assert tools.stage_lines(None).by_instance[(6, "btn")].text == "Spiele Arktis & gewinne 12 Credits"
    assert rows(tools.m_line_list)[2][3] == "(the language has no entry)"  # 1003 is missing in German
    assert tools.m_texts.missing == ("1003",)
    view = tools._view("1001")
    assert view.is_translation and view.reference == PLAY
    from annotoolbox.uiedit.flash import linepanel

    found = linepanel.issue_lines(linepanel.line_issues(view, "Spiele [GUIDNAME 2000] [TIME_LEFT]"))
    assert found[:2] == ["The placeholder [AMOUNT] is gone", tr("ui.placeholder_not_in_english", token="[TIME_LEFT]")]
    assert tools.write("1001", "Spiele [GUIDNAME 2000] um [AMOUNT]")
    assert project_lines(tmp_path) == {"german": {"1001": "Spiele [GUIDNAME 2000] um [AMOUNT]"}}


def test_the_language_is_remembered_by_the_window_itself_where_it_runs_alone(make_window):
    window = make_window(has_host=False)
    tools = window.m_game_texts
    tools.m_language.setCurrentIndex(tools.m_language.findData("german"))
    assert window.settings.value("text_language") == "german" and tools.m_texts.language == "german"


def test_alone_the_texts_are_shown_and_an_edit_says_what_it_needs(make_window):
    from annotoolbox.uiedit.flash import stagetext

    window = make_window(has_host=False)
    tools = window.m_game_texts
    area = next(area for area in window.m_texts if area.line == "1001")  # shown all the same
    assert not stagetext.begin(window, area.left + 2, area.top + 2) and editor_over(window) is None
    assert window.statusBar().currentMessage() == tr("ui.game_text_needs_texts_app")
    assert not tools.write("1001", "x") and tools._view("1001").why_not


def test_without_an_app_that_keeps_lines_nothing_is_written(make_window, monkeypatch, tmp_path):
    monkeypatch.setattr(links, "_g_providers", {})
    window = make_window()
    assert not window.m_game_texts.write("1001", "x") and not (tmp_path / "project" / "text-edits").exists()


def test_an_install_without_text_files_shows_the_movie_as_before(make_window, answered):
    files = {path: data for path, data in game_files().items() if "texts_" not in path}
    window = make_window(files)
    tools = window.m_game_texts
    assert tools.m_texts is None and tools.stage_lines(None) is None and tools.m_language.count() == 0
    assert [area.line for area in window.m_texts] == ["", ""]  # the fields' own texts
    assert tr("ui.game_texts_not_read", error="\0").split("\0")[0] in window.statusBar().currentMessage()
    assert rows(tools.m_line_list) == [] and tools.line_of(window.m_node) == ""


def test_a_movie_that_names_no_text_has_empty_lists_and_edits_its_own_field(make_window, answered):
    from annotoolbox.formats import feuread
    from annotoolbox.uiedit.flash import stagetext

    window = make_window(movie=MOVIE)
    assert rows(window.m_game_texts.m_line_list) == [] and [area.line for area in window.m_texts] == [""]
    area = window.m_texts[0]
    assert stagetext.begin(window, area.left + 2, area.top + 2)
    editor_over(window).m_box.setPlainText("Own")
    editor_over(window).commit()
    assert feuread.read_edit_text(window.doc.m_defs[5]).text == "Own"  # the movie's edit file, as before


def test_open_in_texts_asks_the_texts_app_for_the_text(make_window, answered):
    from annotoolbox.uiedit.flash import linepanel

    asked = []
    answered[links.SHOW_TEXT_LINE] = lambda game, key: asked.append((game, key)) or True
    window = make_window()
    tools = window.m_game_texts
    tools.m_line_list.setCurrentItem(tools.m_line_list.topLevelItem(2))
    panel = window.m_props.findChild(linepanel.CLinePanel)
    assert panel.m_open.isVisibleTo(panel)
    panel.m_open.click()
    assert asked == [(GAME, "1003")]


@pytest.mark.parametrize("project_game", ["anno117", None])
def test_in_another_games_project_or_without_one_the_edit_is_refused_and_a_project_is_offered(
    make_window, answered, tmp_path, project_game
):
    from annotoolbox.uiedit.flash import linepanel, stagetext

    if project_game is not None:  # the 117 project holds a file of that name from before: it is not shown or changed
        stale = tmp_path / "project" / "text-edits" / "anno2205.json"
        stale.parent.mkdir(parents=True)
        stale.write_text('{"format": 1, "game": "anno2205", "texts": {"english": {"1001": {"text": "Old"}}}}', "utf-8")
    window = make_window(project_game=project_game)
    tools = window.m_game_texts
    before = game_state(tmp_path / "project") if project_game else {}
    assert tools.stage_lines(None).by_instance[(6, "btn")].text == "Play Arctic & win 12 credits"  # viewing works
    area = next(area for area in window.m_texts if area.line == "1001")
    assert not stagetext.begin(window, area.left + 2, area.top + 2) and editor_over(window) is None
    said = window.statusBar().currentMessage()
    assert "Anno 2205" in said and ("Anno 117" in said if project_game else "No project" in said)
    panel = window.m_props.findChild(linepanel.CLinePanel)  # the refused text, read-only, with the offer beside it
    assert panel.m_view.key == "1001" and panel.m_box.isReadOnly() and not panel.m_apply.isEnabled()
    assert said in panel.m_note.text()
    assert panel.m_new_project.isVisibleTo(panel) and panel.m_open_project.isVisibleTo(panel)
    assert not tools.write("1001", "Start [GUIDNAME 2000] for [AMOUNT]") and not window.doc.m_history.m_commands
    assert (game_state(tmp_path / "project") if project_game else {}) == before  # nothing written to text-edits/
    assert project_game or not (tmp_path / "project").exists()
    panel.m_new_project.click()
    window.m_props.findChild(linepanel.CLinePanel).m_open_project.click()
    assert make_window.asked == ["new anno2205", "open"]  # the Toolbox's own actions, a new one for this game


def test_a_2205_project_opened_after_the_refusal_takes_the_edit(make_window, answered, tmp_path):
    from annotoolbox.uiedit.flash import linepanel

    window = make_window(project_game="anno117")
    tools = window.m_game_texts
    assert not tools.write("1001", "x")
    CProject(tmp_path / "project", mod_id="my-mod", name="My mod", game=GAME).save()  # what the offer leads to
    tools.m_picked = "1001"
    tools.ask_project(False)
    panel = window.m_props.findChild(linepanel.CLinePanel)
    assert not panel.m_box.isReadOnly() and not panel.m_new_project.isVisibleTo(panel)
    assert tools.write("1001", "Start [GUIDNAME 2000] for [AMOUNT]")
    assert project_lines(tmp_path) == {"english": {"1001": "Start [GUIDNAME 2000] for [AMOUNT]"}}


def test_alone_no_project_is_offered(make_window):
    window = make_window(has_host=False)
    view = window.m_game_texts._view("1001")
    assert view.why_not and not view.has_project_offer
