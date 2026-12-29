"""The asset editor's session logic (assetedit/assetsession.py) without a window: the clipboard, a link's request for an
asset, the actions a document allows, the GUID range, and what the tabs list."""

from __future__ import annotations

import pytest
from tests.sources.sourcesfakes import asset_game

from annotoolbox.assetedit import assetsession
from annotoolbox.assetedit.assetsession import CAssetSession
from annotoolbox.gamedata.assets.assetgame import open_game
from annotoolbox.infra.i18n import tr


@pytest.fixture
def game(tmp_path):
    return open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache")


@pytest.fixture
def doc(game):
    return game.document()


def test_a_paste_without_a_clipboard_or_a_picked_asset_only_says_so(doc):
    session = CAssetSession()
    assert session.paste(doc, 2001).made == [] and session.paste(doc, 2001).message
    session.clip([2001], False)
    assert session.paste(doc, None).message and session.paste(None, 2001).message


def test_a_copy_pastes_a_new_asset_and_a_cut_clipboard_then_holds_the_new_ones(doc):
    session = CAssetSession()
    assert session.clip([2001], is_cut=False)
    pasted = session.paste(doc, 2002)
    assert len(pasted.made) == 1 and doc.exists(pasted.made[0]) and pasted.message
    assert session.m_clipboard == ([2001], False)
    session.clip([pasted.made[0]], is_cut=True)
    moved = session.paste(doc, 2001)
    assert session.m_clipboard == (list(moved.made), False)
    session.forget_clipboard()
    assert session.m_clipboard is None


def test_a_cut_of_an_asset_the_document_lost_pastes_nothing_and_says_nothing(doc):
    session = CAssetSession()
    session.clip([999999], False)
    assert session.paste(doc, 2001) == assetsession.SPasted()


def test_a_request_for_the_open_game_is_shown_or_missing_and_for_another_one_pending(game, doc):
    session = CAssetSession()
    assert session.ask("anno117", 2001, game, doc, False) == assetsession.SRequest("shown", go_to=2001)
    assert session.ask("anno117", 7, game, doc, False).result == "missing" and session.m_pending is None
    pending = session.ask("anno1800", 5, game, doc, False)
    assert (pending.result, pending.open_key, session.m_pending) == ("pending", "anno1800", ("anno1800", 5))
    assert session.ask("anno1800", 6, None, None, True).open_key is None  # a game is opening: it is not opened twice
    assert session.m_pending == ("anno1800", 6)  # a later request replaces the pending one


def test_a_pending_request_is_served_once_by_the_game_it_asked_for(game, doc):
    session = CAssetSession()
    session.ask("anno117", 2001, None, None, False)
    assert session.served("anno117", doc) == assetsession.SRequest(go_to=2001)
    assert session.served("anno117", doc) == assetsession.SRequest()  # once
    session.ask("anno117", 424242, None, None, False)
    assert session.served("anno117", doc) == assetsession.SRequest()  # the asset is not in the game


def test_a_request_for_another_game_meanwhile_opens_that_game_next(doc):
    session = CAssetSession()
    session.ask("anno1800", 5, None, None, False)
    step = session.served("anno117", doc)
    assert step.open_key == "anno1800" and session.m_pending == ("anno1800", 5)


def test_a_failed_open_tells_whether_a_link_asked_and_drops_the_request():
    session = CAssetSession()
    assert session.take_link_ask() is False
    session.ask("anno117", 1, None, None, True)
    assert session.take_link_ask() is True and session.m_pending is None


def test_the_actions_follow_the_document_and_the_picked_asset(game, doc):
    none = assetsession.action_state(None, None, None, "Assets")
    assert none.enabled == {} and none.title == "Assets"
    state = assetsession.action_state(game, doc, None, "Assets")
    assert state.enabled["undo"] is False and state.enabled["paste"] is False and state.enabled["mod"] is True
    assert state.enabled["import_profile"] is True and state.enabled["import_archive"] is False
    assert assetsession.action_state(game, doc, 2001, "Assets").enabled["delete"] is True
    doc.set_value(2001, "Building/Upkeep", "9")
    changed = assetsession.action_state(game, doc, 2001, "Assets")
    assert changed.enabled["undo"] is True and changed.enabled["redo"] is False
    assert changed.title == f"{game.m_layout.name} * · Assets"
    assert state.title == f"{game.m_layout.name} · Assets"


def test_a_picked_range_is_taken_and_a_new_asset_outside_it_is_noted(doc):
    first = doc.new_asset("House", "Early")
    notes = assetsession.apply_range(doc, (900_000, 900_100), "own", "")
    assert len(notes) == 2 and "900" in notes[0].replace(".", "").replace(",", "")
    assert doc.m_changes.outside_range() == [first]
    assert len(assetsession.apply_range(doc, (first, first + 1000), "own", "")) == 1


def test_the_columns_of_a_view_are_the_trimmed_comma_separated_paths():
    assert assetsession.column_paths(" A/B ,, C ,") == ["A/B", "C"] and assetsession.column_paths("") == []


def test_a_balancing_table_needs_a_document_and_columns(doc):
    assert assetsession.balancing_rows(None, [2001], ["Building/Upkeep"]) == []
    assert assetsession.balancing_rows(doc, [2001], []) == []
    ((guid, name, cells),) = assetsession.balancing_rows(doc, [2001], ["Building/Upkeep"])
    assert (guid, name, cells[0].text) == (2001, "Hut", "5")
    assert assetsession.cell_tip(cells[0]) == cells[0].origin
    doc.set_value(2001, "Building/Upkeep", "9")
    cell = assetsession.balancing_rows(doc, [2001], ["Building/Upkeep"])[0][2][0]
    assert "5" in assetsession.cell_tip(cell) and cell.origin in assetsession.cell_tip(cell)


def test_the_template_tab_lists_properties_with_their_defaults_and_none_without_a_template(doc):
    lines = assetsession.template_lines(doc, 2001)
    assert lines is not None and "House" in lines.title
    assert [tag for tag, _ in lines.properties] == ["Standard", "Building"]
    assert assetsession.template_lines(doc, None) is None


def test_the_usage_tab_lists_who_names_the_asset_and_what_the_change_set_changed(doc):
    assert assetsession.usage_lines(doc, None) is None and assetsession.usage_lines(doc, 424242) is None
    lines = assetsession.usage_lines(doc, 1001)  # 2001 names it
    assert [guid for guid, _ in lines.users] == [2001] and lines.diff == []
    assert "Hut (2001)" in lines.users[0][1]
    doc.set_value(2001, "Building/Upkeep", "9")
    assert ("Building/Upkeep", "", "9") in assetsession.usage_lines(doc, 2001).diff
    assert assetsession.usage_lines(doc, 2001).users == []


def test_the_history_lists_the_opened_state_and_marks_the_saved_one(doc):
    assert len(assetsession.history_labels(doc)) == 1
    doc.set_value(2001, "Building/Upkeep", "9")
    assert len(assetsession.history_labels(doc)) == 2
    doc.m_undo.m_clean = len(doc.m_undo.m_commands)
    assert assetsession.history_labels(doc)[-1].endswith(tr("common.saved"))
