"""Work off the window's thread for every app of the Toolbox: ``CBackground.run(work, callback)`` runs ``work`` on a
thread and calls ``callback`` with its result (or the exception it raised) back on the window's thread.
``run_one(key, work, callback)`` refuses a second job of the same key while one runs; ``emit_safe`` emits a signal from
a job's thread without failing on a closed window (``emit_named`` / ``emitter`` where the job would read the signal
off a Qt object itself). ``CLatest(background)`` is the same for work of which only the
newest result counts (a file picked while the one before is still built). ``long_lived()`` wraps work that builds
what the window keeps (an opened island). A job that takes long gets a ``CJobTalk``: its progress on the window's
thread, and a stop that ends it at its next report (``CStopped``). ``run_heavy``: ``run_one`` plus ``jobguard``.
"""

from __future__ import annotations

import gc
import threading
import time
from collections import deque
from collections.abc import Callable
from contextlib import contextmanager

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QTimer, Signal

from . import jobguard

_g_building = 0
_building_lock = threading.Lock()
_g_gui_collects = False  # the cycle collector runs on the GUI thread only (``collect_on_gui_thread``)
_g_ticks = 0
COLLECT_MS = 250  # [I] between two young collections on the GUI thread
OLDER_EVERY, FULL_EVERY = 4, 80  # [I] steps between a collection of the older generation and of all of them
_g_timers: list[QTimer] = []


def collect_on_gui_thread(application: QCoreApplication) -> None:
    """Collect cyclic garbage on the GUI thread only. The automatic collector runs in whichever thread allocates past
    its threshold: one that found a dead window's cycle destroyed its widgets on a job's thread, and under load that
    corrupted the heap. Automatic collection goes off and a timer on the GUI thread takes its place."""
    global _g_gui_collects
    if _g_gui_collects:
        return
    _g_gui_collects = True
    gc.disable()
    timer = QTimer(application)
    timer.setInterval(COLLECT_MS)
    timer.timeout.connect(collect_step)
    timer.start()
    _g_timers.append(timer)


def collect_step() -> None:
    """One step of the collection ``collect_on_gui_thread`` stands for: the young generation, now and then the older
    one and all of them (never while an island is being built: ``long_lived``)."""
    global _g_ticks
    if _g_building or not _g_gui_collects:
        return
    _g_ticks += 1
    gc.collect(2 if _g_ticks % FULL_EVERY == 0 else 1 if _g_ticks % OLDER_EVERY == 0 else 0)


def is_collecting_on_gui_thread() -> bool:
    return _g_gui_collects


@contextmanager
def long_lived():
    """Work that builds what the window keeps: the cycle collector waits while it runs, and what was built is left
    out of later collections. Each full collection over a continental island's millions of objects held the
    interpreter, and so the window, for up to 0.45 s (unloaded). ``release_long_lived`` hands it back."""
    global _g_building
    with _building_lock:
        _g_building += 1
        gc.disable()
    try:
        yield
    finally:
        with _building_lock:
            _g_building -= 1
            if not _g_building:
                gc.freeze()
                if not _g_gui_collects:
                    gc.enable()


def keep_long_lived() -> None:
    """Leave everything alive now out of later collections, for what a window fills in from built data. Whoever calls
    it releases with ``release_long_lived`` when the data goes (the Viewer: a new game, the window closing)."""
    gc.freeze()


def release_long_lived() -> None:
    """What ``long_lived`` kept out of the collections goes back in (an island closed: its cycles can go)."""
    gc.unfreeze()


class _CRelay(QObject):
    """Runs what a job's thread hands it on the GUI thread. It lives as long as the process, so a thread can always
    emit its signal; the object whose signal is meant may be deleted by the GUI thread at any moment. The function
    goes through a queue and an event wakes the GUI thread: a job's thread calls no signal at all (a signal with a
    Python object as its argument copied the object without the interpreter lock, and a signal emitted from a thread
    Qt did not start made Qt adopt that thread, whose clean-up at its end crashed under load)."""

    WAKE = QEvent.Type(QEvent.registerEventType())

    def __init__(self) -> None:
        super().__init__()
        self.m_queue: deque = deque()

    def event(self, event: QEvent) -> bool:
        if event.type() == self.WAKE:
            self.m_queue.popleft()()
            return True
        return super().event(event)

    def hand_over(self, work) -> None:
        self.m_queue.append(work)  # before the event: the GUI thread always finds its function
        QCoreApplication.postEvent(self, QEvent(self.WAKE))


_g_relay: list[_CRelay] = []
_relay_lock = threading.Lock()


def _relay() -> _CRelay:
    with _relay_lock:
        if not _g_relay:
            relay = _CRelay()
            app = QCoreApplication.instance()
            if app is not None and relay.thread() is not app.thread():
                relay.moveToThread(app.thread())  # made on a job's thread: it belongs to the GUI thread
            _g_relay.append(relay)
        return _g_relay[0]


def post(work) -> bool:
    """``work()`` on the GUI thread, from any thread. A job's thread hands over a function and reaches no widget or
    signal of its window itself: reading them while the GUI thread deletes the window corrupted the heap. False when
    the application is gone. On the GUI thread itself it runs at once."""
    if threading.current_thread() is threading.main_thread():
        work()
        return True
    try:
        _relay().hand_over(work)
    except RuntimeError:
        return False
    return True


def call_on_gui(work, timeout_s: float = 20.0):
    """``work()`` on the GUI thread, from any thread, and its result (or its exception) here. For what Qt does only
    there (the font database: a font registered from a job's thread raced the window's own text). Without a running
    application it runs in place; raises ``TimeoutError`` when the GUI thread does not get to it (a caller must not
    hold up the GUI thread while it waits)."""
    app = QCoreApplication.instance()
    if app is None or threading.current_thread() is threading.main_thread():
        return work()
    done, box = threading.Event(), []

    def run() -> None:
        try:
            box.append((True, work()))
        except Exception as exc:  # handed back to the caller's thread
            box.append((False, exc))
        done.set()

    if not post(run):
        raise RuntimeError("the application is gone")
    if not done.wait(timeout_s):
        raise TimeoutError("the GUI thread did not run the call")
    is_ok, value = box[0]
    if not is_ok:
        raise value
    return value


def emit_safe(signal, *arguments) -> bool:
    """``signal.emit(*arguments)`` from a job's thread; False when the object behind it was deleted (the window closed
    while the job ran), which Qt reports as a RuntimeError. Off the GUI thread the emit is handed to it and True is
    returned: the object can only be deleted there, so the emit never meets its deletion (a window closing while a job
    ends crashed a worker with heap corruption); a signal whose object is gone by then is dropped."""
    if threading.current_thread() is threading.main_thread():
        try:
            signal.emit(*arguments)
        except RuntimeError:
            return False
        return True

    def emit() -> None:
        try:
            signal.emit(*arguments)
        except RuntimeError:  # the object was deleted meanwhile: nobody to tell
            pass

    return post(emit)


def emit_named(owner: QObject, name: str, *arguments) -> bool:
    """``owner.<name>.emit(*arguments)`` from a job's thread, where the signal is looked up on the GUI thread too:
    reading ``owner.<name>`` in the job touched the Qt object while the GUI thread could delete it. True unless the
    application is gone."""

    def emit() -> None:
        try:
            getattr(owner, name).emit(*arguments)
        except RuntimeError:  # the object was deleted meanwhile: nobody to tell
            pass

    return post(emit)


def emitter(owner: QObject, name: str) -> Callable[..., None]:
    """A function that emits ``owner.<name>`` through ``emit_named``: what a job gets where it would otherwise get
    ``owner.<name>.emit`` (a bound ``emit`` called on the job's thread reaches the Qt object there)."""

    def emit(*arguments) -> None:
        emit_named(owner, name, *arguments)

    return emit


class CStopped(Exception):
    """The person stopped the job: ``CJobTalk.say`` raises it on the job's thread."""


class CJobTalk(QObject):
    """What a long job and its window say to each other. The job calls ``say(text)`` from its thread: the text
    reaches the window's thread as ``said``, and once ``stop()`` was called the call raises ``CStopped`` instead, so
    every report is a place where the job can end. The job must leave nothing half done there."""

    said = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._m_stop = threading.Event()

    def say(self, text: str = "") -> None:
        if self._m_stop.is_set():
            raise CStopped
        if text:
            emit_named(self, "said", text)

    def stop(self) -> None:
        self._m_stop.set()

    @property
    def stopped(self) -> bool:
        return self._m_stop.is_set()


class CLatest:
    """Work of which only the newest result counts: a file picked while the one before is still being built. Every
    ``run`` supersedes the earlier ones, whose callbacks never come; ``cancel`` supersedes all of them. The work of a
    superseded job still runs to its end (a thread cannot be stopped), its result is dropped."""

    def __init__(self, background: CBackground) -> None:
        self._m_background = background
        self._m_serial = 0

    def run(self, work, callback, is_waiting: bool = False) -> None:
        """``background.run(work, callback)``, unless a newer ``run`` or ``cancel`` came first."""
        self._m_serial += 1
        serial = self._m_serial
        self._m_background.run(work, lambda result: serial == self._m_serial and callback(result), is_waiting)

    def cancel(self) -> None:
        """Whatever runs now is dropped when it ends."""
        self._m_serial += 1

    def is_current(self, serial: int) -> bool:
        """Whether ``serial`` (the ``serial`` property read when a job began) is still the newest job."""
        return serial == self._m_serial

    @property
    def serial(self) -> int:
        return self._m_serial


class CBackground(QObject):
    """Runs work off the window's thread and hands the result back on it."""

    done = Signal(object, object)  # callback, result (an exception when it failed)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.done.connect(lambda callback, result: callback(result))
        self._m_threads: list[threading.Thread] = []
        self._m_keys: set[str] = set()  # the ``run_one`` jobs that have not called back

    def _deliver(self, callback, result) -> None:
        """On the GUI thread: the callback, unless the window closed while the job ran (nobody to hand it to)."""
        if shiboken6.isValid(self):
            self.done.emit(callback, result)

    def run(self, work, callback, is_waiting: bool = False) -> None:
        """``work()`` off the window's thread, then ``callback(result)`` on it; the result is the exception when
        ``work`` raised. ``is_waiting``: run it here and call back at once (a test, or a caller that must have the result)."""

        if is_waiting:
            try:
                result = work()
            except Exception as exc:  # the window says why
                result = exc
            self._deliver(callback, result)
            return

        # The thread keeps ``box`` only: ``work`` and ``callback`` (which reach the window), the result and an error's
        # traceback are let go of on the GUI thread, so the last reference to a window is never dropped on a thread
        # where its destructor must not run.
        box: list = [work, callback]
        del work, callback

        def go() -> None:
            try:
                box.append(box[0]())
            except Exception as exc:  # the window says why
                box.append(exc)
            post(lambda: self._finish(box))

        thread = threading.Thread(target=go, daemon=True)
        self._m_threads = [earlier for earlier in self._m_threads if earlier.is_alive()] + [thread]
        thread.start()

    def _finish(self, box: list) -> None:
        """On the GUI thread: what the job made, handed to its callback; the job's own references end here."""
        work, callback, result = box
        box.clear()
        del work
        self._deliver(callback, result)

    def run_one(self, key: str, work, callback, is_waiting: bool = False) -> bool:
        """``run(work, callback)`` unless a job of the same ``key`` still runs (False then, nothing started): the one
        place that keeps a build, a save or a grow from starting twice over the same document."""
        if key in self._m_keys:
            return False
        self._m_keys.add(key)

        def finish(result) -> None:
            self._m_keys.discard(key)  # first: a callback that raises must not lock the key for good
            callback(result)

        self.run(work, finish, is_waiting)
        return True

    def run_heavy(self, key: str, work, callback, is_waiting: bool = False) -> bool:
        """``run_one`` for a long, memory-hungry job: it first waits for free memory and, if it runs very long, a stack
        report goes to the logs folder (``jobguard``). ``is_waiting`` runs it in place without the guards."""
        return self.run_one(key, work if is_waiting else jobguard.guarded(work, key), callback, is_waiting)

    def is_running(self, key: str) -> bool:
        """Whether a ``run_one`` job of ``key`` has not called back yet."""
        return key in self._m_keys

    def busy(self) -> bool:
        """Whether work still runs (its callback is lost when the owner is deleted before it ends)."""
        return any(thread.is_alive() for thread in self._m_threads)

    def join(self, timeout_s: float = 10.0) -> None:
        """Wait for the running work, at most ``timeout_s`` seconds in all (a test; the callbacks still need the event
        loop)."""
        end = time.monotonic() + timeout_s
        for thread in list(self._m_threads):
            thread.join(max(0.0, end - time.monotonic()))
