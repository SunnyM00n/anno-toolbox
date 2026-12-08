"""The game state of the fill plans: the JSON description and its failures, and what a save gives."""

from __future__ import annotations

import pytest
from tests.saveedit.saveeditfakes import fake_save2070

from annotoolbox.formats import savegame2070
from annotoolbox.guiold import valuesstate
from annotoolbox.guiold.values import ESource


def test_a_state_file_is_read(tmp_path):
    path = tmp_path / "state.json"
    path.write_text('{"online": false, "residents": {"Ecos1": 5}, "fertilities": ["Soy"]}', encoding="utf-8")
    state = valuesstate.read_state(path)
    assert state.online is False and state.residents == {"Ecos1": 5} and state.fertilities == ["Soy"]
    assert state.source == ESource.GIVEN and state.credits is None


@pytest.mark.parametrize(
    "text",
    ["", "{", "[1]", "null", '{"wealth": 3}', '{"credits": "3"}', '{"residents": [1]}', '{"online": 1}'],
)
def test_a_bad_state_is_one_error(tmp_path, text):
    path = tmp_path / "state.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(valuesstate.CStateError):
        valuesstate.read_state(path)


def test_a_save_gives_what_the_game_holds(tmp_path):
    path = fake_save2070(tmp_path / "s.sww", credits=1234, has_game_facts=True)
    state = valuesstate.from_save(path)
    assert state.source == ESource.SAVED_GAME and state.credits == 1234 and state.is_in_game
    assert state.residents == {"Ecos1": 376}  # no ruins, no total, no other table
    assert state.intermediate_levels == ["IntermediateEcos", "IntermediateEcos2"]
    assert state.has_ships and state.is_diplomacy_active and state.is_paused is None and state.selected is None


@pytest.mark.parametrize(("selected", "paused"), [(110, False), (120, True), (130, None), (999, None)])
def test_a_save_says_whether_the_selected_producer_is_stopped_where_all_of_its_kind_agree(tmp_path, selected, paused):
    path = fake_save2070(tmp_path / "s.sww", has_game_facts=True)
    assert valuesstate.from_save(path, selected).is_paused is paused


def test_a_save_without_the_records_raises_the_save_error(tmp_path):
    with pytest.raises(savegame2070.CSave2070Error, match="has no"):
        valuesstate.from_save(fake_save2070(tmp_path / "s.sww"))


def test_a_broken_save_raises_the_save_error(tmp_path):
    path = tmp_path / "save.sww"
    path.write_bytes(b"not a save")
    with pytest.raises(savegame2070.CSave2070Error):
        valuesstate.from_save(path)


def test_a_state_says_which_of_its_values_came_out_of_a_save():
    state = valuesstate.state_of({"has_ships": True, "credits": 3, "saved": ["has_ships"]})
    assert state.source_of("has_ships") == ESource.SAVED_GAME and state.source_of("credits") == ESource.GIVEN


@pytest.mark.parametrize("saved", [["has_ships"], ["no_such_field"], "credits", [1]])
def test_a_saved_name_the_state_does_not_give_is_an_error(saved):
    with pytest.raises(valuesstate.CStateError):
        valuesstate.state_of({"credits": 3, "saved": saved})
