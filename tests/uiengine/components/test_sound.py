"""The ``Sound`` component: the sounds a press, a hover or a show fires are listed from the game's data, and an event's
clip is found in the game's banks."""

from __future__ import annotations

from tests.exporting.exportingfakes import bank_with_media
from tests.uiengine.components.interactionfakes import frame_of, hit
from tests.uiengine.infotipfakes import FakeTipTree, context

from annotoolbox.uiengine.components import interaction as ids
from annotoolbox.uiengine.components import interactions, sound

SOUND = 7
AUDIO = (
    "<Asset><Template>Audio</Template><Values><Standard><GUID>900</GUID><Name>UI_Click</Name></Standard>"
    "<WwiseStandard><WwiseID>3671371067</WwiseID></WwiseStandard></Values></Asset>"
)


def sounding(name: str, guid: int, is_playing: bool):
    return hit(name, {(SOUND, sound.SOUND_GUID): guid, (SOUND, sound.PLAY): is_playing})


def test_a_sound_names_its_asset_and_wwise_event_from_the_games_data():
    ctx = context({1: []}, {900: AUDIO})
    found = sound.event_of(ctx, sounding("Button", 900, False), SOUND)
    assert found == sound.SSoundEvent("Button", 900, "UI_Click", 3671371067)
    assert found.line() == "Button: sound UI_Click (event 3671371067)"


def test_a_sound_the_data_does_not_name_is_listed_by_its_guid_without_an_event():
    found = sound.event_of(context({1: []}), sounding("Button", 901, False), SOUND)
    assert found == sound.SSoundEvent("Button", 901, "", 0)
    assert "901" in found.line()


def test_a_sound_with_no_asset_is_no_event():
    assert sound.event_of(context({1: []}), sounding("Button", 0, False), SOUND) is None
    assert sound.event_of(context({1: []}), hit("Button"), SOUND) is None


def test_a_play_that_turns_true_is_heard_once_and_again_after_it_fell(carries):
    carries("Button", {ids.SOUND: SOUND})
    ctx, session = context({1: []}, {900: AUDIO}), interactions.SSession()
    interactions.fired(ctx, frame_of(sounding("Button", 900, False)), session, 0.0)
    assert session.heard == [] and session.heard_count == 0
    for second, playing in ((0.1, True), (0.2, True), (0.3, False), (0.4, True)):
        interactions.fired(ctx, frame_of(sounding("Button", 900, playing)), session, second)
    assert [event.name for event in session.heard] == ["UI_Click", "UI_Click"] and session.heard_count == 2


def test_the_session_keeps_only_the_last_sounds_and_clearing_forgets_them(carries):
    carries("Button", {ids.SOUND: SOUND})
    ctx, session = context({1: []}), interactions.SSession()
    for number in range(interactions.HEARD + 3):
        interactions.fired(ctx, frame_of(sounding("Button", 100 + number, True)), session, 0.0)
        interactions.fired(ctx, frame_of(sounding("Button", 100 + number, False)), session, 0.0)
    assert len(session.heard) == interactions.HEARD and session.heard_count == interactions.HEARD + 3
    assert session.heard[-1].guid == 100 + interactions.HEARD + 2
    session.clear()
    assert session.heard == [] and session.heard_count == 0


def test_an_embedded_clip_of_an_event_is_found_in_the_bank_that_holds_it():
    sound.reset()
    tree = FakeTipTree({"data/sound/main.bnk": bank_with_media()})
    name, data = sound.clip_of(tree, 1)  # the fake bank's event 1 plays its first sound, media 55
    assert name == "55.wem" and data[:4] == b"RIFF"
    assert sound.clip_of(tree, 424242) is None  # no bank has the event


def test_a_streamed_clip_is_read_from_its_media_file(monkeypatch):
    sound.reset()
    tree = FakeTipTree({"data/sound/1.bnk": b"", "media/7.wem": b"WEMDATA"})

    class FakeIndex:
        def __init__(self, bank_files, exists, read):
            self.m_files = list(bank_files)

        def files_of(self, wwise_id):
            return ["data/sound/1.bnk", "media/7.wem"] if wwise_id == 5 else []

    monkeypatch.setattr(sound, "CWwiseIndex", FakeIndex)
    assert sound.clip_of(tree, 5) == ("media/7.wem", b"WEMDATA")
    assert sound.clip_of(tree, 6) is None
