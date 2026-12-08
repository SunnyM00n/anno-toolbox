"""The mission title banner's fill plan: the mission's number as headline, its name as the line under it."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry

TEXTS = {3000001: "Mission [CURRENT_MISSION_ID]"}


def _run(tmp_path, monkeypatch, **state):
    game = CFakeGame(tmp_path)
    plan = game.plan(**state)
    monkeypatch.setattr(plan.data, "text", lambda ident: TEXTS.get(ident, f"#{ident}"))
    return registry.fill(game.m_files, "campaign_title", game.parse(dialog(["TITLE", "SUBTITLE"], {})), plan)


def test_the_banner_numbers_the_mission_and_names_it(tmp_path, monkeypatch):
    filled = _run(tmp_path, monkeypatch, mission_number=2, mission_guid=3003000)
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "TITLE").props["TEXT"] == "Mission 2"
    assert find(filled.dialog, "SUBTITLE").props["TEXTSETTING"]["TEXTGUID"] == "3003000"


def test_an_unknown_mission_stays_a_placeholder(tmp_path, monkeypatch):
    filled = _run(tmp_path, monkeypatch)
    assert [(item.window, item.value) for item in filled.fills] == [("TITLE", None), ("SUBTITLE", None)]
