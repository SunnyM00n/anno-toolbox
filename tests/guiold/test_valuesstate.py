"""The game state of the fill plans: the JSON description and its failures, and what a save gives."""

from __future__ import annotations

import pytest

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


def test_a_save_gives_its_credits(tmp_path, monkeypatch):
    path = tmp_path / "save.sww"
    path.write_bytes(b"x")
    monkeypatch.setattr(savegame2070, "read_bytes", lambda data, name: "the save")
    monkeypatch.setattr(savegame2070, "read_money", lambda save: 1234)
    state = valuesstate.from_save(path)
    assert state.source == ESource.SAVED_GAME and state.credits == 1234


def test_a_broken_save_raises_the_save_error(tmp_path):
    path = tmp_path / "save.sww"
    path.write_bytes(b"not a save")
    with pytest.raises(savegame2070.CSave2070Error):
        valuesstate.from_save(path)
