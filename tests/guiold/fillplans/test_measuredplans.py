"""The fill plans' measured choices read their record: switched off, a plan writes what the files give."""

from __future__ import annotations

import pytest
from tests.guiold.guioldfakes import CFakeGame, dialog, find, values

from annotoolbox.guiold import measured
from annotoolbox.guiold.fillplans import homeplan2070, hudplan2070, infobarplan2070, registry
from annotoolbox.guiold.values import MEASURED, ESource, measured_fill

MINIMAP = ("BUDDY_LIST_BUTTON", "CHAT_BUTTON", "OBJECT_BUTTONS/SELECT_NEXT_SHIP_BUTTON")


def test_the_greyed_hud_buttons_are_marked_measured_and_stay_as_stored_without_the_record(tmp_path):
    game = CFakeGame(tmp_path)
    plan = game.plan(online=False, has_ships=False)
    filled = registry.fill(game.m_files, "minimap", game.parse(dialog(list(MINIMAP))), plan)
    assert {item.mark for item in filled.fills} == {MEASURED}
    assert find(filled.dialog, "CHAT_BUTTON").props["FILLSTATE"] == "Normal+Disabled"
    with measured.without("hud_greying"):
        assert hudplan2070.fill_minimap(plan) == []


def test_the_goods_panel_is_not_moved_without_the_record(tmp_path):
    game = CFakeGame(tmp_path)
    plan = game.plan(has_island=True)
    assert values(infobarplan2070.fill(plan), "WARES_PANEL_BG", "LEFT") == [175]
    with measured.without():
        assert values(infobarplan2070.fill(plan), "WARES_PANEL_BG", "LEFT") == []


def test_a_measured_fill_leads_its_note_with_its_record_and_needs_one(tmp_path):
    plan = CFakeGame(tmp_path).plan(online=False, has_ships=False, is_paused=False)
    fills = [*hudplan2070.fill_minimap(plan), *homeplan2070.fill_page(plan), plan.pause_sign("STOP")]
    named = [item.note.split(":")[0] for item in fills if item.mark == MEASURED]
    assert set(named) == {"hud_greying", "offline_elections_greyed", "pause_sign_only_stopped"}
    with pytest.raises(KeyError):
        measured_fill("X", "VISIBLE", False, ESource.STORED, "no_such_record", "why")


def test_a_value_a_save_gave_is_marked_as_the_saves(tmp_path):
    plan = CFakeGame(tmp_path).plan(
        online=False, has_ships=False, can_continue=True, saved=["has_ships", "can_continue"]
    )
    by_window = {item.window: item.source for item in [*hudplan2070.fill_minimap(plan), *homeplan2070.fill_page(plan)]}
    assert by_window["SELECT_NEXT_SHIP_BUTTON"] == by_window["QUICKSTART_PANEL"] == ESource.SAVED_GAME
    assert by_window["CHAT_BUTTON"] == ESource.GIVEN
