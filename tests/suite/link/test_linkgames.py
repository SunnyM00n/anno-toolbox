"""The live link per game: each game's session file and pipe, the game taken from the handshake, the words of the
status and of the manual route, against the stand-in game (tests/fakegame.py) with a game id of each of the three."""

from __future__ import annotations

import os
import time

import pytest
from tests import fakegame

from annotoolbox.infra.i18n import tr
from annotoolbox.suite.link import linkclient, linkprotocol, livelink

GAMES = linkprotocol.LINK_GAMES
NAMES = {"anno117": "Anno 117", "anno1800": "Anno 1800", "anno2205": "Anno 2205"}


def _inert(game: str) -> fakegame.FakeGame:
    """The game as Anno 1800 and 2205 start today: the link answers the handshake and ping, nothing else."""
    return fakegame.FakeGame(game=game, build="1", kinds=(), inert=game != "anno117")


@pytest.mark.parametrize("game", GAMES)
def test_a_session_file_belongs_to_its_game(tmp_path, game):
    info = fakegame.session_for(_inert(game), fakegame.pipe_name(game, 4711))
    fakegame.write_session(tmp_path, info)
    assert linkprotocol.read_session(tmp_path, game) == info
    other = next(g for g in GAMES if g != game)
    assert linkprotocol.read_session(tmp_path, other) is None  # its pipe and its game field say another game
    assert linkprotocol.parse_session(linkprotocol.session_text(info)) == info  # no game named: any of the three


def test_a_pipe_of_another_game_or_a_made_up_one_is_not_trusted(tmp_path):
    info = fakegame.session_for(_inert("anno1800"), fakegame.pipe_name("anno1800"))
    text = linkprotocol.session_text(info)
    assert linkprotocol.parse_session(text, "anno1800") == info
    with pytest.raises(linkprotocol.CSessionError):
        linkprotocol.parse_session(text.replace('"game": "anno1800"', '"game": "anno117"'), "anno1800")
    for name in (r"\\.\pipe\anno1404-live-link-1", r"\\.\pipe\live-link-1", r"\\.\pipe\anno1800-other-1"):
        bad = linkprotocol.session_text(linkprotocol.SSessionInfo(name, "a" * 32, game="anno1800"))
        with pytest.raises(linkprotocol.CSessionError):
            linkprotocol.parse_session(bad)


def test_each_game_has_a_session_folder_under_its_own_documents_folder():
    folders = {g: linkprotocol.session_folder(game=g) for g in GAMES}
    assert [f.parent.name for f in folders.values()] == ["Anno 117 - Pax Romana", "Anno 1800", "Anno 2205"]
    assert all(f.name == linkprotocol.SESSION_FOLDER for f in folders.values())


def _write(folder, token: str, age_s: float = 0.0):
    """A usable session file with ``token`` in ``folder``, written ``age_s`` seconds ago."""
    folder.mkdir(parents=True, exist_ok=True)
    info = linkprotocol.SSessionInfo(fakegame.pipe_name("anno117", 4711), token, game="anno117")
    path = folder / linkprotocol.SESSION_FILE
    path.write_text(linkprotocol.session_text(info), encoding="utf-8")
    os.utime(path, (time.time() - age_s, time.time() - age_s))
    return path


def test_the_session_file_is_read_from_local_app_data(tmp_path):
    documents, local = tmp_path / "documents", tmp_path / "local"
    _write(linkprotocol.local_session_folder("anno117", local), "n" * 32)
    assert linkprotocol.local_session_folder("anno117", local) == local / "anno-live-link" / "anno117"
    assert linkprotocol.read_session(documents, "anno117", local).token == "n" * 32


def test_an_older_helpers_file_under_documents_is_still_read_and_the_newer_file_wins(tmp_path):
    documents, local = tmp_path / "documents", tmp_path / "local"
    _write(linkprotocol.session_folder(documents), "o" * 32, age_s=10)
    assert linkprotocol.read_session(documents, "anno117", local).token == "o" * 32  # the only one there
    new = _write(linkprotocol.local_session_folder("anno117", local), "n" * 32)
    assert linkprotocol.read_session(documents, "anno117", local).token == "n" * 32
    os.utime(new, (time.time() - 100, time.time() - 100))  # left by a crash, before the older helper ran again
    assert linkprotocol.read_session(documents, "anno117", local).token == "o" * 32
    new.write_text("half a file", encoding="utf-8")  # the newest is unusable: the other one
    assert linkprotocol.read_session(documents, "anno117", local).token == "o" * 32


def test_without_local_app_data_the_wine_prefix_beside_documents_is_looked_in(tmp_path, monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    documents = tmp_path / "steamuser" / "Documents" / "Anno 117 - Pax Romana"
    monkeypatch.setattr(linkprotocol.gametree, "user_dir", lambda _game: documents)
    expected = tmp_path / "steamuser" / "AppData" / "Local" / "anno-live-link" / "anno117"
    assert linkprotocol.local_session_folder("anno117") == expected


@pytest.mark.parametrize("game", GAMES)
def test_the_game_comes_from_the_handshake_and_the_status_says_it(tmp_path, game):
    channel, fake = fakegame.pair(_inert(game))
    fakegame.write_session(tmp_path, fakegame.session_for(fake, fakegame.pipe_name(game, 9)))
    opened = []
    link = linkclient.connect_game(tmp_path, opener=lambda name: opened.append(name) or channel, game=game)
    assert link is not None and link.connected and opened == [fakegame.pipe_name(game, 9)]
    status = link.status()
    assert status.game == game and link.m_welcome["game"] == game
    assert status.text == tr("common.game_link_linked_build", game=NAMES[game], build="1")
    link.close()
    fake.drop()


def test_a_game_that_says_another_name_than_its_session_file_is_not_linked(tmp_path):
    channel, fake = fakegame.pair(fakegame.FakeGame(game="anno117"))
    fakegame.write_session(tmp_path, fakegame.session_for(fake, fakegame.pipe_name("anno1800")))
    # the session file says Anno 1800 (its pipe, its game field are rewritten to it), the welcome says Anno 117
    info = linkprotocol.SSessionInfo(fakegame.pipe_name("anno1800"), fake.token, game="anno1800")
    fakegame.write_session(tmp_path, info)
    assert linkclient.connect_game(tmp_path, opener=lambda _name: channel, game="anno1800") is None
    fake.drop()


def test_no_game_named_tries_each_game_in_turn(tmp_path, monkeypatch):
    channel, fake = fakegame.pair(_inert("anno2205"))
    info = fakegame.session_for(fake, fakegame.pipe_name("anno2205"))
    asked = []

    def read(user_dir=None, game=linkprotocol.DEFAULT_GAME, local_dir=None):
        asked.append(game)
        return info if game == "anno2205" else None

    monkeypatch.setattr(linkprotocol, "read_session", read)
    link = linkclient.connect_game(opener=lambda _name: channel)
    assert link is not None and link.status().game == "anno2205"
    assert asked == ["anno117", "anno1800", "anno2205"]
    link.close()
    fake.drop()


@pytest.mark.parametrize("game", ["anno1800", "anno2205"])
def test_a_game_without_an_engine_side_answers_unavailable_to_all_but_ping(game):
    link = fakegame.connect(_inert(game))
    try:
        assert link.connected and link.capabilities() == frozenset()
        assert link._transmit(livelink.SSent("ping", {})).is_ok
        for name, args in (("reload.assets", {}), ("select", {"guid": 1}), ("jump", {"object": 1})):
            reply = link._transmit(livelink.SSent(name, args))
            assert reply.status == livelink.UNAVAILABLE, (name, reply)
        reply = link.reload(livelink.ASSETS)  # the client does not even ask: the game said it takes no reload
        assert reply.status == livelink.UNAVAILABLE and "restart the game" in reply.message
    finally:
        fakegame.disconnect(link)


def test_the_manual_route_has_the_words_of_each_game():
    assert "Shift" in livelink.manual(livelink.ASSETS) and livelink.manual(
        livelink.ASSETS, "anno117"
    ) == livelink.manual(livelink.ASSETS)
    assert "mod list" in livelink.manual(livelink.ASSETS, "anno1800") and "title screen" in livelink.manual(
        livelink.TEXTS, "anno1800"
    )
    assert "bind" in livelink.manual(livelink.ASSETS, "anno2205")
    for game in ("anno1800", "anno2205"):
        assert livelink.manual(livelink.MODELS, game) == "restart the game"  # no live reload of models there
        assert "save the game" in livelink.manual(livelink.SESSION, game)
    assert livelink.manual(livelink.MODELS) == tr("common.restart_game_switch_live_reload")  # 117's own words


def test_without_a_link_the_manual_route_follows_the_game_the_suite_works_on():
    livelink.reset()
    try:
        livelink.set_target_game("anno1800")
        reply = livelink.current().reload(livelink.ASSETS)
        assert reply.status == livelink.NOT_CONNECTED and reply.message == livelink.manual(livelink.ASSETS, "anno1800")
        livelink.set_target_game("")
        assert "Shift" in livelink.current().reload(livelink.ASSETS).message
    finally:
        livelink.set_target_game("")
        livelink.reset()


def test_the_panel_names_the_session_file_of_the_linked_game(monkeypatch):
    from annotoolbox.suite.link import linkpanel

    link = fakegame.connect(_inert("anno2205"))
    try:
        livelink.use(link)
        row = dict(linkpanel.rows(link))
        session = next(text for text in row.values() if "session.json" in text)
        assert "anno2205" in session or "Anno 2205" in session  # the local app data folder, or an older file
        assert row[next(iter(row))].startswith(tr("common.game_link_linked", game="Anno 2205"))
    finally:
        livelink.reset()
        fakegame.disconnect(link)


def test_the_palette_says_which_game_it_is_linked_to(qt):
    pytest.importorskip("PySide6")

    from annotoolbox.suite.link import linkpalette

    link = fakegame.connect(_inert("anno1800"))
    try:
        livelink.use(link)
        window = linkpalette.CPaletteWindow(None, {})
        assert window.m_connection.text() == tr("common.game_link_linked_build", game="Anno 1800", build="1")
        assert window.m_game == "anno1800" and window.m_list.count() == 0  # no catalogue of console commands for it yet
        window.close()
        qt.processEvents()
    finally:
        livelink.reset()
        fakegame.disconnect(link)
