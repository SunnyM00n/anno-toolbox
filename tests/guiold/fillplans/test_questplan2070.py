"""The open quest's panel: header, body, the goals by their state, the sender's words."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry

PATHS = ["QUEST_LABEL_BOX/QUEST_PANEL0/QUEST_LABEL0"]


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "newsmenu", game.parse(dialog(PATHS, {})), game.plan(**state))


def test_the_panel_has_a_header_and_marks_each_goal_by_its_state(tmp_path):
    filled = _run(
        tmp_path,
        quest_category="Lieferung",
        quest_title="Mit besten Gruessen",
        quest_goals=["reached:Select the ship.", "active:Fetch: 40 t"],
        quest_story="The material is enough.",
    )
    assert not filled.missed, filled.missed
    label = find(filled.dialog, "QUEST_LABEL0")
    markup = label.props["TEXT"]
    assert label.props["VISIBLE"] == "1"
    assert "<headercategory>Lieferung</headercategory>" in markup  # the sheet writes it in capitals
    assert markup.index("questheader") < markup.index("Mit besten Gruessen") < markup.index("questbody")
    assert '<li class="questinfostate-reached">Select the ship.</li>' in markup
    assert '<li class="questinfostate-active">Fetch: 40 t</li>' in markup
    assert "<queststory>The material is enough.</queststory>" in markup
    assert "questsendericon" not in markup  # no sender named


def test_a_sender_s_picture_stands_in_a_column_beside_the_words(tmp_path):
    filled = _run(tmp_path, quest_title="T", quest_story="Words.", quest_sender=2330023)
    markup = find(filled.dialog, "QUEST_LABEL0").props["TEXT"]
    column = '<td class="questsendericoncolumn"><icon class="questsendericon" type="autosize" guid="2330023"/></td>'
    assert column + "<td><queststory>Words.</queststory></td>" in markup


def test_without_a_quest_the_dialog_is_left_as_it_is(tmp_path):
    assert _run(tmp_path).fills == ()
