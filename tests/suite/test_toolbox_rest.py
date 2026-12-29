"""The rest of the Toolbox's window: the Project page keeps its state and leaves with Esc, the command bar follows an
app's menus, an app run alone has its own settings key, Home is read again, ``CBackground.run_one``, a job's second
button, and the setup work that tells its failure."""

from __future__ import annotations

import ast
import sys
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

import shiboken6
from PySide6.QtCore import QEvent, QObject, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox
from tests.sources.sourcesfakes import asset_game

from annotoolbox.infra.i18n import tr
from annotoolbox.suite import background
from annotoolbox.suite.apps.extspecs import SAppSpec
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import navrail, setuppage, shell
from annotoolbox.suite.widgets import notify


class _MenuWindow(QMainWindow):
    """An app that changes its menus (a mode switch) and says so."""

    menus_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.m_menu = self.menuBar().addMenu("&File")
        self.add("Save", "Ctrl+S")

    def add(self, text: str, key: str) -> None:
        action = QAction(text, self)
        action.setShortcut(QKeySequence(key))
        self.m_menu.addAction(action)


@pytest.fixture
def settings(tmp_path):
    s = CSettings(anno117=str(asset_game(tmp_path / "117")), workspace=str(tmp_path / "ws"))
    path = tmp_path / "settings.json"
    s.save(path)
    return s, path


def _window(settings, *specs):
    return shell.CSuiteWindow(
        list(specs) or [SAppSpec("one", "One", "app_islands", "", lambda _s: QLabel())], *settings
    )


def test_the_command_bar_follows_the_front_apps_menus_when_they_change(qt, settings):
    window = _window(settings, SAppSpec("doc", "Doc", "app_assets", "", lambda _s: _MenuWindow()))
    window.show_app("doc")
    assert [a.text() for a in window.m_command_bar.actions()] == ["Save"]
    page = window.m_pages["doc"]
    page.m_menu.clear()
    page.add("Export", "Ctrl+E")
    page.menus_changed.emit()
    assert [a.text() for a in window.m_command_bar.actions()] == ["Export"]  # not the commands of before


def test_an_app_run_alone_keeps_its_own_settings_key_and_offers_no_other_app(qt, settings):
    window = _window(settings, SAppSpec("one", "One", "app_islands", "", lambda _s: QLabel()))
    window.m_settings.apps["shell"] = {"app": "kept", navrail.SETTING: False}
    window.show_app("one")
    window.set_single()
    window.save_settings()
    assert window.m_settings.apps["shell"]["app"] == "kept"  # the full Toolbox's last app is not overwritten
    assert window.m_settings.apps[shell.SINGLE_SETTINGS]["app"] == "one"
    assert not any(action.isEnabled() for action in window.m_switch_actions.values())
    assert not window.m_central.m_apps.menuAction().isVisible()
    assert window.command_registry().get("app.switch1").run is None  # the keys switch nothing
    window.m_is_single = False
    assert window.command_registry().get("app.switch1").run is not None


def test_home_reads_the_game_and_the_project_again_each_time_it_is_shown(qt, settings):
    window = _window(settings)
    window.m_rail.home.trigger()
    assert window.m_home.m_game.text() == tr("home.no_game_yet")
    window.m_settings.game = "anno117"
    window.show_app("one")
    window.m_rail.home.trigger()
    assert "117" in window.m_home.m_game.text()


def test_the_project_page_keeps_what_was_typed_and_esc_goes_back_to_the_page_it_came_from(qt, settings):
    window = _window(settings)
    window.show()
    window.show_app("one")
    page = window.open_project()
    page.m_name.setText("typed")
    window.show_app("one")
    assert window.open_project() is page and page.m_name.text() == "typed"
    page.reject()  # Esc
    assert window.m_current == "one" and window.m_stack.currentWidget() is window.m_pages["one"]
    window.m_rail.home.trigger()
    window.open_project()
    page.reject()
    assert window.m_current == navrail.HOME


def test_a_running_job_keeps_the_project_pages_buttons_off_when_the_page_is_shown_again(qt, settings):
    window = _window(settings)
    page = window.open_project()
    page._m_is_building = True
    page._busy(True)
    window.show_app("one")
    window.open_project()
    assert all(not button.isEnabled() for button in page.m_buttons.values())
    page.build()  # a second build is refused: nothing starts, nothing is saved over the running one
    assert page._m_is_building
    page._m_is_building = False
    page.load_current()
    assert all(button.isEnabled() for button in page.m_buttons.values())


def test_run_one_refuses_a_second_job_of_the_key_until_the_first_called_back(qt):
    work = background.CBackground()
    gate, got = threading.Event(), []

    def slow():
        gate.wait(5)
        return "a"

    assert work.run_one("doc", slow, got.append)
    assert work.is_running("doc") and not work.run_one("doc", lambda: "b", got.append)
    assert work.run_one("other", lambda: "c", got.append, is_waiting=True)  # another key is free
    gate.set()
    work.join()
    QApplication.processEvents()
    assert sorted(got) == ["a", "c"] and not work.is_running("doc")
    assert work.run_one("doc", lambda: "d", got.append, is_waiting=True) and got[-1] == "d"


def test_run_one_frees_its_key_when_the_callback_raises(qt):
    work = background.CBackground()

    def bad(_result):
        raise RuntimeError("callback")  # Qt prints a slot's exception and goes on

    work.run_one("doc", lambda: 1, bad, is_waiting=True)
    assert not work.is_running("doc")


def test_emit_safe_says_false_for_a_deleted_object(qt):
    class _Talker(QObject):
        said = Signal(str)

    talker = _Talker()
    assert background.emit_safe(talker.said, "x")

    class _Gone:
        def emit(self, *_arguments):
            raise RuntimeError("Internal C++ object already deleted.")

    assert background.emit_safe(_Gone(), "y") is False


def _wait_for(qt, condition, seconds: float = 10.0) -> bool:
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.005)
    return condition()


def test_a_jobs_thread_only_hands_a_function_over_and_the_gui_thread_calls_back(qt, monkeypatch):
    """The thread touches no Qt object of its window (reading its signal raced the window's deletion: heap
    corruption under load); the callback runs on the GUI thread."""
    posted: list[threading.Thread] = []
    real = background.post
    monkeypatch.setattr(background, "post", lambda work: (posted.append(threading.current_thread()), real(work))[1])
    monkeypatch.setattr(background, "emit_safe", lambda *_a: pytest.fail("a job's thread emits no signal itself"))
    owner = QLabel()
    work, ran_on = background.CBackground(owner), []
    work.run(lambda: 7, lambda result: ran_on.append((result, threading.current_thread())))
    assert _wait_for(qt, lambda: bool(ran_on))
    assert ran_on == [(7, threading.main_thread())]
    assert len(posted) == 1 and posted[0] is not threading.main_thread()


def test_a_result_for_a_window_closed_meanwhile_is_dropped(qt):
    owner, release, got = QLabel(), threading.Event(), []
    work = background.CBackground(owner)
    work.run(lambda: release.wait(10), got.append)
    thread = work._m_threads[0]
    owner.deleteLater()
    qt.sendPostedEvents(None, QEvent.Type.DeferredDelete)  # the window goes while the job runs
    assert not shiboken6.isValid(work)
    release.set()
    thread.join(10)
    for _ in range(20):
        qt.processEvents()
        time.sleep(0.005)
    assert got == []


def test_emit_safe_from_a_thread_arrives_on_the_gui_thread(qt):
    class _Talker(QObject):
        said = Signal(str)

    talker, heard = _Talker(), []
    talker.said.connect(lambda text: heard.append((text, threading.current_thread())))
    signal = talker.said
    thread = threading.Thread(target=lambda: background.emit_safe(signal, "x"))
    thread.start()
    thread.join()
    assert _wait_for(qt, lambda: bool(heard)) and heard == [("x", threading.main_thread())]
    del talker
    thread = threading.Thread(target=lambda: background.emit_safe(signal, "y"))
    thread.start()
    thread.join()
    for _ in range(10):
        qt.processEvents()  # the object is gone: dropped, no error


def test_emit_named_looks_the_signal_up_on_the_gui_thread(qt):
    class _Talker(QObject):
        said = Signal(str)

        def __getattribute__(self, name):
            if name == "said":
                seen.append(threading.current_thread())
            return super().__getattribute__(name)

    seen: list[threading.Thread] = []
    talker, heard = _Talker(), []
    talker.said.connect(heard.append)
    seen.clear()
    thread = threading.Thread(target=lambda: background.emitter(talker, "said")("x"))
    thread.start()
    thread.join()
    assert seen == [] and _wait_for(qt, lambda: heard == ["x"])  # the job's thread never read the signal
    assert seen == [threading.main_thread()]
    shiboken6.delete(talker)
    assert background.emit_named(talker, "said", "y") is True  # gone by the time it runs: dropped, no error
    qt.processEvents()


def test_call_on_gui_runs_the_work_on_the_gui_thread_and_hands_back_its_result_or_error(qt):
    assert background.call_on_gui(lambda: threading.current_thread()) is threading.main_thread()
    got: list = []

    def job() -> None:
        got.append(background.call_on_gui(lambda: threading.current_thread()))
        try:
            background.call_on_gui(lambda: 1 / 0)
        except ZeroDivisionError as exc:
            got.append(exc)

    thread = threading.Thread(target=job)
    thread.start()
    assert _wait_for(qt, lambda: len(got) == 2)
    thread.join()
    assert got[0] is threading.main_thread() and isinstance(got[1], ZeroDivisionError)


def test_call_on_gui_gives_up_when_the_gui_thread_never_gets_to_it(qt):
    failed: list[BaseException] = []

    def job() -> None:
        try:
            background.call_on_gui(lambda: None, timeout_s=0.05)
        except TimeoutError as exc:
            failed.append(exc)

    thread = threading.Thread(target=job)
    thread.start()
    thread.join()  # the event loop is not run meanwhile
    assert len(failed) == 1
    qt.processEvents()


def test_many_threads_hand_functions_over_and_each_runs_once_on_the_gui_thread(qt):
    """The relay's signal carries no Python object (copied without the interpreter lock it corrupted the heap): the
    functions wait in a queue, and many threads handing over at once lose none."""
    ran: list[tuple[int, threading.Thread]] = []
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        threads = [
            threading.Thread(
                target=lambda base=base: [
                    background.post(lambda n=base * 100 + n: ran.append((n, threading.current_thread())))
                    for n in range(100)
                ]
            )
            for base in range(8)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert _wait_for(qt, lambda: len(ran) == 800)
    finally:
        sys.setswitchinterval(old)
    assert sorted(n for n, _ in ran) == list(range(800))
    assert {thread for _, thread in ran} == {threading.main_thread()}


def test_a_game_font_is_registered_on_the_gui_thread(qt, monkeypatch):
    from annotoolbox.suite.widgets import gamefonts

    where: list[threading.Thread] = []
    monkeypatch.setattr(
        gamefonts.QFontDatabase,
        "addApplicationFontFromData",
        lambda _data: where.append(threading.current_thread()) or -1,
    )
    monkeypatch.setattr(gamefonts, "_g_by_content", {})
    got: list = []
    thread = threading.Thread(target=lambda: got.append(gamefonts.load(b"not a font")))
    thread.start()
    assert _wait_for(qt, lambda: bool(got))
    thread.join()
    assert got == [None] and where == [threading.main_thread()]


def _source_calls(names: set[str]):
    """(file, line, call) of every call in the package to a function of ``names`` whose argument is a bound ``emit`` or
    a signal read off an object."""
    for path in sorted(Path(background.__file__).parents[1].rglob("*.py")):
        if path.name == "background.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call):
                continue
            name = call.func.id if isinstance(call.func, ast.Name) else getattr(call.func, "attr", "")
            if name in names and any(isinstance(arg, ast.Attribute) for arg in call.args[:1]):
                yield path.name, call.lineno, ast.unparse(call)


def test_no_job_reads_a_signal_off_a_qt_object_in_its_thread():
    """``emit_safe(self.signal, ...)`` in a thread reads the Qt object there while the GUI thread may delete it (heap
    corruption under load): a job uses ``emit_named`` / ``emitter``."""
    assert list(_source_calls({"emit_safe"})) == []


def test_no_thread_hands_a_bound_emit_to_a_listener_of_the_link_or_the_caches():
    found = []
    for path in sorted(Path(background.__file__).parents[1].rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for call in ast.walk(tree):
            name = getattr(call.func, "attr", "") if isinstance(call, ast.Call) else ""
            if name in {"on", "on_change", "subscribe"} and any(
                isinstance(arg, ast.Attribute) and arg.attr == "emit" for arg in call.args
            ):
                found.append((path.name, call.lineno))
    assert found == []


def test_a_job_can_lose_its_second_button(qt):
    tasks = notify.CTasks()
    task = tasks.begin("compiling", extra=("Pause", lambda: None))
    tasks.update(task, 0.5, "half")
    assert tasks.m_tasks[task].extra is not None  # left out: it stays
    tasks.update(task, 0.6, "more", None)
    assert tasks.m_tasks[task].extra is None  # None: it goes


def test_the_setup_work_that_fails_is_told_not_lost_with_its_thread(qt, settings, monkeypatch):
    window = _window(settings)
    runner = setuppage.CSetupRunner(window)
    told = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _parent, _title, text: told.append(text))

    def broken(*_args):
        raise OSError("registry locked")

    monkeypatch.setattr(setuppage, "carry_out", broken)
    runner._work_safely(None, None, None)
    assert told and "registry locked" in told[0]


@pytest.fixture
def run_assets(qt, settings, monkeypatch):
    """``run_assets(opening)``: the real Assets page maker under ``shell.run`` (single app); the games its window opened."""
    from annotoolbox.assetedit.assetwindow import CAssetWindow
    from annotoolbox.render import shaderstart
    from annotoolbox.suite.apps import apps

    opened = []
    monkeypatch.setattr(shaderstart, "on_start", lambda *a, **k: None)
    monkeypatch.setattr(setuppage, "first_start", lambda *a, **k: None)
    monkeypatch.setattr(QApplication, "exec", lambda self: 0)
    monkeypatch.setattr(CAssetWindow, "open", lambda self, key, *a, **k: opened.append(key))
    state, path = settings
    state.apps["assets"] = {"game": "anno117"}  # the game last open
    state.save(path)

    def run(opening: tuple[str, ...] = ()) -> list[str]:
        opened.clear()
        assert shell.run(apps.available(), "assets", settings_path=path, is_single=True, opening=opening) == 0
        return list(opened)

    return run


def test_an_app_given_a_game_opens_that_one_alone_and_not_the_last_one_first(run_assets):
    assert run_assets(("anno1800",)) == ["anno1800"]  # one open, for the game asked


def test_an_app_given_no_game_opens_the_one_last_open(run_assets):
    assert run_assets() == ["anno117"]


def test_the_page_makers_open_what_was_asked_for_the_front_app_only(settings):
    from annotoolbox.suite.apps import apps

    window = _window(settings)
    window.m_opening = ("viewer", ("anno1800", "a.rdm"))
    last = {"game": "anno117", "file": "b.rdm"}
    assert apps._to_open(window, "viewer", last) == ("anno1800", "a.rdm")
    assert apps._to_open(window, "objects", last) == ("anno117", "b.rdm")  # another app: its own last
    assert apps._to_open(window, "assets", {}) == ("", "")


def test_what_the_command_line_asked_is_used_once(run_assets, monkeypatch):
    made = []
    real = shell.CSuiteWindow
    monkeypatch.setattr(shell, "CSuiteWindow", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    assert run_assets(("anno1800",)) == ["anno1800"]
    assert made[0].opening_for("assets") == ()  # a page made again later opens the last game
