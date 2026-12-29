"""The window's part of the Toolbox's cache (``suite/shell/cachestatus``, ``suite/shell/storagepage``): the menu entry, the question
with its sizes and choices, what the answers do, the status line while indexes are rebuilt, the housekeeping and the
Storage page."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

import shiboken6
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QMainWindow, QMessageBox

from annotoolbox.infra import keptclean, keptinfo, keptplace, keptservice, keptstore
from annotoolbox.infra.i18n import tr
from annotoolbox.suite.shell import cachestatus, storagepage

KIND = keptstore.SKind("t-status", 1, "install", False, "indexes")


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    keptservice.reset()
    return tmp_path / "cache"


def _settings(tmp_path: Path, **more) -> SimpleNamespace:
    folder = tmp_path / "ws"
    return SimpleNamespace(
        apps={},
        workspace=str(folder),
        cache_cap_gb=10,
        index_dir=lambda key: keptplace.install_folder_of(key, getattr(settings_holder[0], key, "")),
        old_index_dir=lambda key: folder / "game-index" / key,
        **more,
    )


settings_holder: list = [None]


def _status(qt, tmp_path: Path, **more):
    window = QMainWindow()
    settings = _settings(tmp_path, **more)
    settings_holder[0] = settings
    return window, settings, cachestatus.CCacheStatus(window, settings)


def _items(tmp_path: Path) -> list[keptclean.SUnused]:
    return [
        keptclean.SUnused(tmp_path / "a", 3_000_000, "older build"),
        keptclean.SUnused(tmp_path / "b", 10, "old lists"),
    ]


def test_the_menu_offers_the_removal_and_the_question_names_the_size_and_what_it_is(qt, tmp_path, monkeypatch):
    window = QMainWindow()
    settings = _settings(tmp_path)
    settings_holder[0] = settings
    status = cachestatus.attach(window, settings, should_start=False)
    menu = next(
        a.menu()
        for a in window.menuBar().actions()
        if tr("common.cache_cleanup_menu") in [x.text() for x in a.menu().actions()]
    )
    assert tr("common.cache_cleanup_menu") in [a.text() for a in menu.actions()]
    seen = []

    def exec_(box):
        seen.append((box.text(), [b.text().replace("&", "") for b in box.buttons()]))

    monkeypatch.setattr(QMessageBox, "exec", exec_)
    assert status.ask(_items(tmp_path), is_menu=False) == "later"  # closed without a button: not now
    text, buttons = seen[0]
    assert "3 MB" in text and tr("common.cache_why_older_build") in text and tr("common.cache_why_old_lists") in text
    assert len(buttons) == 3
    status.ask(_items(tmp_path), is_menu=True)
    assert len(seen[1][1]) == 2  # the menu's question has no "don't ask again"
    window.deleteLater()


def test_the_start_up_work_is_one_thread_that_hands_back_to_the_window(qt, tmp_path):
    window = QMainWindow()
    settings = _settings(tmp_path)
    settings_holder[0] = settings
    status = cachestatus.attach(window, settings)  # nothing to move, look at or offer: no game folder is set
    deadline = time.monotonic() + 10
    while not settings.apps.get(cachestatus.SETTING, {}).get("seen") and time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.01)
    assert settings.apps[cachestatus.SETTING]["seen"]  # the first start-up work ran and asked for the search once
    for thread in threading.enumerate():  # none of its threads outlives the window
        if thread.name.startswith("cache-") and thread is not threading.current_thread():
            thread.join(10)
    qt.processEvents()
    assert status.m_is_busy is False
    window.deleteLater()


def test_sizes_are_written_in_the_unit_that_fits():
    assert cachestatus.size_text(900) == "1 kB" and cachestatus.size_text(2_500_000) == "2 MB"
    assert cachestatus.size_text(3_400_000_000) == "3.4 GB"


def test_removing_answers_remove_deletes_and_never_is_remembered(qt, tmp_path, cache, monkeypatch):
    window, settings, status = _status(qt, tmp_path)
    target = cache / "toolbox" / "anno117" / "i" / "old"
    target.mkdir(parents=True)
    (target / "f.kept").write_bytes(b"1234")
    items = [keptclean.SUnused(target, 4, "older build")]
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: told.append(args[2]))
    monkeypatch.setattr(status, "ask", lambda found, is_menu: "never")
    status._offered(items, is_menu=False)
    assert settings.apps[cachestatus.SETTING]["answer"] == "never" and target.exists()
    status._offered(items, is_menu=False)  # not asked again at the start
    monkeypatch.setattr(status, "ask", lambda found, is_menu: pytest.fail("asked again after 'never'"))
    status._offered(items, is_menu=False)
    monkeypatch.setattr(status, "ask", lambda found, is_menu: "remove")
    status._offered(items, is_menu=True)  # the menu asks whatever was answered
    deadline = time.monotonic() + 5
    while not told and time.monotonic() < deadline:  # the result comes back on this thread
        qt.processEvents()
        time.sleep(0.01)
    assert not target.exists() and told == [tr("common.cache_cleanup_done", count="1", size="0 kB")]
    window.deleteLater()


def test_nothing_unused_says_so_only_when_the_menu_asked(qt, tmp_path, monkeypatch):
    window, _settings_, status = _status(qt, tmp_path)
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: told.append(args[2]))
    status._offered([], is_menu=False)
    assert told == []
    status._offered([], is_menu=True)
    assert told == [tr("common.cache_cleanup_none")]
    status._offered(OSError("cache folder"), is_menu=True)  # a folder that cannot be read: the same as nothing
    assert len(told) == 2
    window.deleteLater()


def test_the_status_line_follows_a_build_ahead_and_goes_when_it_is_done(qt, tmp_path):
    window, _settings_, status = _status(qt, tmp_path)
    status._progress("anno117", 0, 3, False)
    (task,) = status.m_tasks.active()
    assert task.text == tr("common.cache_rebuilding", game="Anno 117", done=1, total=3) and task.in_place_s == 0
    status._progress("anno117", 3, 3, True)
    assert status.m_tasks.active() == []
    window.deleteLater()


def test_the_start_up_housekeeping_moves_finishes_and_holds_the_cap(tmp_path, cache):
    game = tmp_path / "game"
    game.mkdir()
    settings = _settings(tmp_path, anno117=str(game))
    settings_holder[0] = settings
    old = tmp_path / "ws" / "game-index" / "anno117" / "index117"
    old.mkdir(parents=True)
    (old / "a.json").write_text("{}")
    editor = tmp_path / "ws" / keptinfo.EDITOR_CACHE
    editor.mkdir(parents=True)
    for i, age in enumerate((300, 200, 100)):
        file = editor / f"{i}.png"
        file.write_bytes(b"x" * 1024**2)
        os.utime(file, (time.time() - age,) * 2)
    settings.cache_cap_gb = 1  # a cap of 1 GB: nothing is dropped
    cachestatus.housekeeping(settings)
    assert (settings.index_dir("anno117") / "index117" / "a.json").is_file() and not old.exists()
    assert len(list(editor.iterdir())) == 3
    keptclean.prune_pictures(2 * 1024**2, [editor])  # the same call with a cap that bites
    assert sorted(file.name for file in editor.iterdir()) == ["1.png", "2.png"]


def test_the_games_in_use_are_the_set_folders_that_exist(tmp_path):
    (tmp_path / "g").mkdir()
    settings = SimpleNamespace(anno117=str(tmp_path / "g"), anno1800=str(tmp_path / "missing"), anno2070="")
    assert cachestatus.games_in_use(settings) == {"anno117": tmp_path / "g"}


# The Storage page


def test_the_storage_page_counts_each_group_and_clears_one_after_the_question(qt, tmp_path, cache, monkeypatch):
    place = keptplace.place_of("anno117", tmp_path / "game", "b1")
    keptstore.write(place.entry(KIND), KIND, place.key("s"), "x" * 100)
    settings = _settings(tmp_path)
    settings_holder[0] = settings
    page = storagepage.CStoragePage(settings)
    deadline = time.monotonic() + 5
    while page.m_sizes[keptinfo.INDEXES].text() == tr("settings.storage_counting") and time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.01)
    assert (
        page.m_sizes[keptinfo.INDEXES].text().endswith("files")
        and " 0 files" not in page.m_sizes[keptinfo.INDEXES].text()
    )
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    page.clear(keptinfo.INDEXES)
    assert place.entry(KIND).exists()  # the answer was No
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    page.clear(keptinfo.INDEXES)
    assert not page.m_clear[keptinfo.INDEXES].isEnabled()  # the deletion runs off the window's thread
    _wait_for(qt, lambda: page.m_clear[keptinfo.INDEXES].isEnabled())
    assert not place.entry(KIND).exists()
    page.m_cap.setValue(25)
    assert settings.cache_cap_gb == 25
    page.deleteLater()


def test_the_storage_page_rebuilds_a_game_by_dropping_its_entries_and_building_ahead(qt, tmp_path, monkeypatch):
    maindata = tmp_path / "game" / "maindata"
    maindata.mkdir(parents=True)
    from tests.formats.formatfakes import write_rda

    write_rda(maindata / "config.rda", [(0, {"data/a.txt": b"1"})])
    settings = _settings(tmp_path, anno117=str(tmp_path / "game"))
    settings_holder[0] = settings
    from annotoolbox.othergames import installs

    place = installs.GAMES["anno117"].place(tmp_path / "game")
    keptstore.write(place.entry(KIND), KIND, place.key("s"), "x")
    asked = []
    monkeypatch.setattr(keptservice, "build_ahead", lambda game, folder: asked.append((game, folder)))
    page = storagepage.CStoragePage(settings)
    page.rebuild("anno117")
    _wait_for(qt, lambda: bool(asked))  # the removal and the build-ahead call run off the window's thread
    assert not place.entry(KIND).exists() and asked == [("anno117", tmp_path / "game")]
    page.deleteLater()


def test_a_storage_page_deleted_while_it_counts_gets_no_answer_and_no_crash(qt, tmp_path, monkeypatch):
    """The settings window closes at once (a test, or a person): the count that ends later is dropped."""
    gate, started = threading.Event(), threading.Event()

    def slow_sizes(_workspace=None):
        started.set()
        gate.wait(10)
        raise OSError("a folder went away")  # the count fails too: nothing to show

    monkeypatch.setattr(keptinfo, "sizes", slow_sizes)
    page = storagepage.CStoragePage(_settings(tmp_path))
    assert started.wait(10)
    thread = page.m_background._m_threads[0]
    page.deleteLater()
    qt.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not shiboken6.isValid(page)
    gate.set()
    thread.join(10)
    for _ in range(20):
        qt.processEvents()
        time.sleep(0.005)


def _wait_for(qt, condition) -> None:
    deadline = time.monotonic() + 5
    while not condition() and time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.01)
    assert condition()


def test_two_games_rebuilding_each_have_a_job_and_one_ending_leaves_the_other(qt, tmp_path):
    window, _settings_, status = _status(qt, tmp_path)
    status._progress("anno117", 0, 3, False)
    status._progress("anno1800", 1, 2, False)
    assert len(status.m_tasks.active()) == 2
    status._progress("anno117", 3, 3, True)
    (left,) = status.m_tasks.active()
    assert "1800" in left.text
    status._progress("anno1800", 2, 2, True)
    assert status.m_tasks.active() == []
    window.deleteLater()
