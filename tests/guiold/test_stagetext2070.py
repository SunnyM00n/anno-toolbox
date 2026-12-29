"""A label of the old interface's stage edited in place: which texts a double click edits, what a commit records and
what the stage draws afterwards."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from tests.guiold import guioldfakes as fakes

from annotoolbox.guiold import stagetext2070
from annotoolbox.sources import gametree
from annotoolbox.uiedit import textoverlay
from annotoolbox.uiedit.oldstage import COldGuiPage

PATH = fakes.GUI + "menudefinitions/edit.dlg"
DIALOG = """<FRAME><PATHID>TEST</PATHID><UNIQUEID>1</UNIQUEID>
<EXTENT><LEFT>0</LEFT><TOP>0</TOP><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<LABEL><PATHID>STORED</PATHID><UNIQUEID>2</UNIQUEID><TEXT>Hello</TEXT>
<EXTENT><LEFT>10</LEFT><TOP>10</TOP><WIDTH>100</WIDTH><HEIGHT>20</HEIGHT></EXTENT></LABEL>
<LABEL><PATHID>LINE</PATHID><UNIQUEID>3</UNIQUEID><TEXTSETTING><TEXTGUID>5</TEXTGUID></TEXTSETTING>
<EXTENT><LEFT>10</LEFT><TOP>50</TOP><WIDTH>100</WIDTH><HEIGHT>20</HEIGHT></EXTENT></LABEL>
<LABEL><PATHID>NOID</PATHID><TEXT>Anonymous</TEXT>
<EXTENT><LEFT>10</LEFT><TOP>90</TOP><WIDTH>100</WIDTH><HEIGHT>20</HEIGHT></EXTENT></LABEL></FRAME>"""


@pytest.fixture
def page(qt, tmp_path):
    root = tmp_path / "game"
    path = root / PATH
    path.parent.mkdir(parents=True)
    path.write_text(DIALOG, encoding="utf-8")
    texts = root / "data/loca/eng/txt/gui.txt"
    texts.parent.mkdir(parents=True)
    texts.write_bytes("# texts\n5=Start\n".encode("utf-16"))
    opened = COldGuiPage(gametree.loose_tree(root))
    opened.m_is_synchronous = True
    opened.m_is_editable = True
    opened.resize(1200, 700)
    opened.open(PATH)
    messages: list[str] = []
    opened.message.connect(messages.append)
    opened.m_messages = messages
    return opened


def node_of(page, name: str):
    return next(node for node in page.m_root.walk() if node.name == name)


def stage_point(page, name: str) -> tuple[float, float]:
    """The middle of a widget in the stage's pixels."""
    x, y, width, height = node_of(page, name).rect
    zoom, left, top = page.m_stage._scale()
    return left + (x + width / 2) * zoom, top + (y + height / 2) * zoom


def editor_over(page):
    return page.m_stage.findChild(textoverlay.CTextEditor)


def test_the_decision_names_a_line_a_stored_text_and_a_widget_that_cannot_be_named(page):
    assert stagetext2070.target(node_of(page, "STORED")) == stagetext2070.STextTarget("stored")
    assert stagetext2070.target(node_of(page, "LINE")) == stagetext2070.STextTarget("line", "5")
    assert stagetext2070.target(node_of(page, "NOID")) == stagetext2070.STextTarget("none")


def test_a_double_click_on_a_stored_text_edits_it_and_the_stage_draws_the_new_text(page):
    assert node_of(page, "STORED").text == "Hello"
    assert stagetext2070.begin(page, *stage_point(page, "STORED"))
    typing = editor_over(page)
    assert typing is not None and typing.text() == "Hello"
    typing.m_box.setPlainText("Goodbye")
    typing.commit()
    assert node_of(page, "STORED").text == "Goodbye"
    (change,) = page.m_edit.changes
    assert change.file == PATH and change.uid == 2 and change.props == {"TEXT": "Goodbye"}


def test_undo_takes_the_text_back(page):
    stagetext2070.begin(page, *stage_point(page, "STORED"))
    typing = editor_over(page)
    typing.m_box.setPlainText("Goodbye")
    typing.commit()
    page.undo()
    assert node_of(page, "STORED").text == "Hello" and page.m_edit.changes == []


def test_the_same_text_and_a_number_record_nothing(page):
    stagetext2070.commit(page, node_of(page, "STORED"), "Hello")
    stagetext2070.commit(page, node_of(page, "STORED"), "123")
    assert page.m_edit.changes == [] and len(page.m_messages) == 1


def test_a_line_of_the_games_texts_is_left_to_the_texts_app_and_a_widget_without_an_id_is_refused(page):
    assert not stagetext2070.begin(page, *stage_point(page, "LINE"))
    assert "5" in page.m_messages[-1]
    assert not stagetext2070.begin(page, *stage_point(page, "NOID"))
    assert editor_over(page) is None and len(page.m_messages) == 2 and page.m_edit.changes == []


def test_a_page_the_host_gave_no_edit_refuses_a_double_click_and_says_so(page):
    page.m_is_editable = False
    assert not stagetext2070.begin(page, *stage_point(page, "STORED"))
    assert editor_over(page) is None and len(page.m_messages) == 1


def test_a_double_click_on_nothing_or_in_play_mode_opens_nothing(page):
    assert not stagetext2070.begin(page, 1.0, 1.0) and page.m_messages
    page.m_is_playing = True
    assert not stagetext2070.begin(page, *stage_point(page, "STORED"))
    assert editor_over(page) is None


def rows(page) -> list[str]:
    from annotoolbox.uiedit import doctree

    out, items = [], [page.m_elements.topLevelItem(0)]
    while items and items[0] is not None:
        item = items.pop(0)
        out.append(doctree.node_of(item).name)
        items += [item.child(i) for i in range(item.childCount())]
    return out


def test_the_element_tree_lists_the_dialogs_widgets_and_a_pick_on_the_stage_selects_its_row(page):
    from annotoolbox.uiedit import doctree

    assert rows(page) == ["TEST", "STORED", "LINE", "NOID"]
    page.inspect(node_of(page, "LINE"))
    assert doctree.node_of(page.m_elements.currentItem()).name == "LINE"
    page.inspect(node_of(page, "NOID"))  # a widget without an id is found by its path
    assert doctree.node_of(page.m_elements.currentItem()).id == "TEST/NOID"


def test_a_row_picked_in_the_tree_is_the_stages_pick(page):
    for position in range(page.m_elements.topLevelItem(0).childCount()):
        item = page.m_elements.topLevelItem(0).child(position)
        if item.text(0) == "LINE":
            page.m_elements.setCurrentItem(item)
    assert page.m_stage.m_selected is node_of(page, "LINE")


def test_the_tree_is_empty_while_no_dialog_is_shown(page):
    from annotoolbox.uiedit import oldelements

    oldelements.fill(page, "")
    assert page.m_elements.topLevelItemCount() == 0
    oldelements.select(page, None)  # nothing to mark, nothing raised


def test_an_edit_the_document_refuses_is_said_and_nothing_recorded(page):
    page.edit_text(node_of(page, "STORED"), "Hello")  # the text it already is: the document changes nothing
    assert page.m_edit.changes == [] and page.m_messages
