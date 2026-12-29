"""The rows of the Assets window's "Go to…" (``assetedit.assetrows``) and how the window uses the core's window kit:
the card before a game is open, Ctrl+P, the findings' count in the status bar."""

from __future__ import annotations

import pytest
from tests.sources.sourcesfakes import asset_game

from annotoolbox.assetedit import assetrows
from annotoolbox.gamedata.assets.assetgame import open_game


@pytest.fixture
def doc(tmp_path):
    return open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache").document()


def test_the_rows_are_the_assets_matching_every_word_by_name_guid_or_template(doc):
    everything = assetrows.go_to_rows(doc, "")
    assert {guid for _text, guid in everything} >= {2001, 2002}
    assert [guid for _text, guid in assetrows.go_to_rows(doc, "big hut")] == [2002]
    assert [guid for text, guid in assetrows.go_to_rows(doc, "2001") if guid == 2001] == [2001]
    assert assetrows.go_to_rows(doc, "no such asset") == []


def test_a_new_asset_is_listed_and_a_removed_one_is_not(doc):
    made = doc.new_asset("House", "Brand New Hut")
    assert (f"Brand New Hut  {made}  House", made) in assetrows.go_to_rows(doc, "brand new")
    doc.remove_asset(2001)
    assert 2001 in doc.m_changes.m_removed
    assert 2001 not in {guid for _text, guid in assetrows.go_to_rows(doc, "")}


def test_no_document_has_no_rows():
    assert assetrows.go_to_rows(None, "hut") == []


@pytest.mark.slow
def test_the_window_shows_a_card_until_a_game_is_open_and_counts_its_findings(qt, tmp_path):
    from annotoolbox.assetedit.assetwindow import CAssetWindow
    from annotoolbox.suite.settings import CSettings

    settings = CSettings(anno117=str(asset_game(tmp_path / "117")), workspace=str(tmp_path / "ws"))
    window = CAssetWindow(settings, tmp_path / "settings.json")
    assert window.m_gate.is_card_shown() and not window.m_acts["go_to"].isEnabled()
    assert any(button.text() for button in window.m_gate.m_card.m_buttons)
    window.open("anno117", is_waiting=True)
    assert not window.m_gate.is_card_shown() and window.m_acts["go_to"].isEnabled()
    assert window.m_acts["go_to"].shortcut().toString() == "Ctrl+P"
    assert window.m_acts["print"].shortcut().toString() != "Ctrl+P"
    window.m_findings.present([])
    assert window.m_status_parts.m_problems.isHidden()
    window.close()
