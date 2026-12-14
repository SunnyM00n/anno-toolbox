"""Noticing a game update (``infra/keptwatch``): a changed stamp counts only once the newest archive has settled, and the
first look counts when entries of other builds are on disk."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.formats.formatfakes import write_rda

from annotoolbox.infra import keptplace, keptservice, keptstore, keptwatch
from annotoolbox.sources import gamewatch

KIND = keptstore.SKind("t-watch", 1, "install", False, "indexes")


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    keptservice.reset()
    yield tmp_path / "cache"
    keptservice.reset()


class _Game:
    """A game whose stamp and newest archive the test moves."""

    def __init__(self) -> None:
        self.build, self.newest_s, self.now = "0000000000000001", 0.0, 10_000.0

    def look(self, game: str, folder: Path) -> keptwatch.SLook:
        return keptwatch.SLook(self.build, self.newest_s)


def _watch(game: _Game) -> keptwatch.CGameWatch:
    return keptwatch.CGameWatch(game.look, lambda: game.now)


def test_the_first_look_and_an_unchanged_game_say_nothing(tmp_path: Path):
    game, heard = _Game(), []
    keptservice.subscribe(keptservice.GAME_CHANGED, lambda **data: heard.append(data))
    watch = _watch(game)
    assert watch.check("anno117", tmp_path) is keptwatch.EChange.FIRST
    assert watch.check("anno117", tmp_path) is keptwatch.EChange.SAME and heard == []


def test_a_changed_stamp_waits_until_the_newest_archive_has_settled_then_is_told_once(tmp_path: Path):
    game, heard = _Game(), []
    keptservice.subscribe(keptservice.GAME_CHANGED, lambda **data: heard.append(data))
    watch = _watch(game)
    watch.check("anno117", tmp_path)
    game.build, game.newest_s = (
        "0000000000000002",
        game.now - 30,
    )  # an archive written half a minute ago: still being written
    assert watch.check("anno117", tmp_path) is keptwatch.EChange.SETTLING and heard == []
    game.now += keptwatch.UPDATE_SETTLE_S
    assert watch.check("anno117", tmp_path) is keptwatch.EChange.CHANGED
    assert [(item["build"], item["was"]) for item in heard] == [("0000000000000002", "0000000000000001")]
    assert watch.check("anno117", tmp_path) is keptwatch.EChange.SAME and len(heard) == 1


def test_a_game_updated_while_the_toolbox_was_closed_counts_at_the_first_look(tmp_path: Path):
    old = keptplace.place_of("anno117", tmp_path / "game", "0000000000000001")
    keptstore.write(old.entry(KIND), KIND, old.key("s"), {"x": 1})  # the Toolbox kept something of build b1
    game, heard = _Game(), []
    game.build = "0000000000000002"
    keptservice.subscribe(keptservice.GAME_CHANGED, lambda **data: heard.append(data["build"]))
    assert _watch(game).check("anno117", tmp_path / "game") is keptwatch.EChange.CHANGED
    assert heard == ["0000000000000002"]
    same = _Game()
    same.build = "0000000000000001"
    assert _watch(same).check("anno117", tmp_path / "game") is keptwatch.EChange.FIRST  # b1 is there: no news


def test_an_install_with_index_folders_but_no_build_yet_is_no_news(tmp_path: Path):
    place = keptplace.place_of("anno117", tmp_path / "game", "0000000000000002")
    for name in ("index117", "ui/thumbs"):  # what the move out of the workspace leaves before the first build
        (place.install_folder / name).mkdir(parents=True)
    game = _Game()
    game.build = "0000000000000002"
    assert _watch(game).check("anno117", tmp_path / "game") is keptwatch.EChange.FIRST


def test_a_game_without_archives_is_no_change(tmp_path: Path):
    game = _Game()
    game.build = ""
    assert _watch(game).check("anno117", tmp_path) is keptwatch.EChange.SAME


def test_the_stamp_is_checked_again_after_a_build(tmp_path: Path):
    game = _Game()
    watch = _watch(game)
    assert watch.is_current("anno117", tmp_path, "0000000000000001")
    game.build = "0000000000000002"  # an update arrived while the entry was being built
    assert not watch.is_current("anno117", tmp_path, "0000000000000001")


def test_a_look_at_an_installed_game_gives_its_stamp_and_its_newest_archive(tmp_path: Path):
    maindata = tmp_path / "maindata"
    maindata.mkdir()
    first = write_rda(maindata / "config.rda", [(0, {"data/a.txt": b"1"})])
    found = gamewatch.look("anno117", tmp_path)
    assert found.build == keptplace.stamp_of([first]) and found.newest_s == first.stat().st_mtime
    write_rda(maindata / "zz_patchfiles_200.rda", [(0, {"data/b.txt": b"2"})])
    assert gamewatch.look("anno117", tmp_path).build != found.build
    assert gamewatch.look("anno117", tmp_path / "nowhere") == keptwatch.SLook("", 0.0)
    assert gamewatch.look("anno9999", tmp_path) == keptwatch.SLook("", 0.0)
