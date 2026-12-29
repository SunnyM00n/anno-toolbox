"""The service over the store of what is kept (docs/build-cache.md, "The service"): one build per entry in a process, the
events a window listens to, builds ahead of use, and an earlier build shown while a new one is made.

``fetch`` is ``keptstore.fetch`` with the in-process wait and the ``cache.updated`` event; ``build_ahead`` runs the
jobs the apps registered (``register_ahead``) for a game in the background; ``previous`` reads an entry of an earlier
build for a kind that may be shown stale. Plain Python: the window turns the events into signals (``suite/shell/cachestatus``).
"""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from . import keptplace, keptstore

GAME_CHANGED = "game.changed"  # game, folder: the game's files changed (an update)
CACHE_UPDATED = "cache.updated"  # kind, game, path: an entry was built
CACHE_PROGRESS = "cache.progress"  # game, name, done, total, is_finished: a build ahead moved on


@dataclass(frozen=True)
class SAheadJob:
    """One thing built ahead for a game: ``run(game, folder)`` opens or builds it, so it is kept."""

    name: str
    games: tuple[str, ...]
    run: Callable[[str, Path], None]
    rank: int = 0  # jobs run lowest first: what a window waits for before what only a rare tool uses


_g_handlers: dict[str, list[Callable[..., None]]] = {}
_g_jobs: dict[str, SAheadJob] = {}
_g_flights: dict[str, list] = {}  # an entry's file -> [its lock, how many threads hold or wait for it]
_g_running: dict[str, CAheadRun] = {}  # a game -> the build ahead under way
_lock = threading.Lock()


def reset() -> None:
    """Forget every handler, job and run (tests)."""
    with _lock:
        runs = list(_g_running.values())
        _g_handlers.clear()
        _g_jobs.clear()
    for run in runs:
        run.cancel()
        run.wait(5.0)


def subscribe(event: str, handler: Callable[..., None]) -> Callable[[], None]:
    """``handler(**data)`` is called, on whatever thread caused it, for every ``event`` from now on; the result
    stops it."""
    with _lock:
        _g_handlers.setdefault(event, []).append(handler)

    def unsubscribe() -> None:
        with _lock:
            if handler in _g_handlers.get(event, []):
                _g_handlers[event].remove(handler)

    return unsubscribe


def emit(event: str, **data: object) -> None:
    """Tell every handler of ``event``; one that raises does not stop the others or the work that caused it."""
    with _lock:
        handlers = list(_g_handlers.get(event, []))
    for handler in handlers:
        try:
            handler(**data)
        except Exception:  # pattern: ok (a listener's fault must never stop the build that told it)
            continue


@contextlib.contextmanager
def _flight(path: Path) -> Iterator[None]:
    """One thread at a time per entry: the others wait on the lock instead of polling the claim file."""
    name = str(path)
    with _lock:
        flight = _g_flights.setdefault(name, [threading.Lock(), 0])
        flight[1] += 1
    try:
        with flight[0]:
            yield
    finally:
        with _lock:
            flight[1] -= 1
            if not flight[1]:
                _g_flights.pop(name, None)


def fetch[T](
    path: Path,
    kind: keptstore.SKind,
    key: keptstore.SKey,
    build: Callable[[], T],
    *,
    wait: keptstore.SWait | None = None,
    on_wait: Callable[[], None] | None = None,
    is_current: Callable[[], bool] | None = None,
) -> T:
    """``keptstore.fetch`` with one build per entry in this process; ``cache.updated`` is emitted when it built."""
    did_build = False

    def counted() -> T:
        nonlocal did_build
        did_build = True
        return build()

    with _flight(path):
        value = keptstore.fetch(path, kind, key, counted, wait=wait, on_wait=on_wait, is_current=is_current)
    if did_build:
        emit(CACHE_UPDATED, kind=kind.name, game=key.game, path=str(path))
    return value


def previous(kind: keptstore.SKind, place: keptplace.SPlace, key: keptstore.SKey, name: str = "entry"):
    """(the value, the build) of ``kind``'s newest entry of an earlier build of this install, for a kind that may be shown
    stale; None where there is none. Never for the archive lists: a stale list reads wrong bytes."""
    if not kind.can_show_stale:
        return None
    here = place.build_folder.name
    found: list[tuple[float, Path]] = []
    try:
        for folder in place.install_folder.iterdir():
            entry = folder / kind.name / f"{name}{keptplace.ENTRY_SUFFIX}"
            if folder.name != here and entry.is_file():
                found.append((entry.stat().st_mtime, entry))
    except OSError:
        return None
    for _written, entry in sorted(found, reverse=True):
        stale = keptstore.read_stale(entry, kind, key)
        if stale is not None:
            return stale
    return None


# Builds ahead


def register_ahead(job: SAheadJob) -> SAheadJob:
    """Make ``job`` one of the things ``build_ahead`` builds for its games (a job of the same name is replaced)."""
    with _lock:
        _g_jobs[job.name] = job
    return job


class CAheadRun:
    """The jobs of one game running one after another on a thread of their own; ``cancel`` stops after the one under
    way, ``wait`` joins the thread."""

    def __init__(self, game: str, folder: Path, jobs: list[SAheadJob]) -> None:
        self.m_game, self.m_folder, self.m_jobs = game, folder, jobs
        self.m_failed: list[str] = []
        self._m_cancel = threading.Event()
        self._m_thread = threading.Thread(target=self._run, name=f"kept-ahead-{game}", daemon=True)

    def start(self) -> None:
        self._m_thread.start()

    def cancel(self) -> None:
        self._m_cancel.set()

    def wait(self, timeout_s: float | None = None) -> bool:
        """Whether the run is over (it ended within ``timeout_s``)."""
        self._m_thread.join(timeout_s)
        return not self._m_thread.is_alive()

    def _said(self, name: str, done: int, is_finished: bool = False) -> None:
        emit(CACHE_PROGRESS, game=self.m_game, name=name, done=done, total=len(self.m_jobs), is_finished=is_finished)

    def _run(self) -> None:
        try:
            for done, job in enumerate(self.m_jobs):
                if self._m_cancel.is_set():
                    break
                self._said(job.name, done)
                try:
                    job.run(self.m_game, self.m_folder)
                except Exception:  # pattern: ok (a job's thread top: one failing job must not stop the others)
                    self.m_failed.append(job.name)
            self._said("", len(self.m_jobs), is_finished=True)
        finally:
            with _lock:
                if _g_running.get(self.m_game) is self:
                    del _g_running[self.m_game]


def build_ahead(game: str, folder: Path) -> CAheadRun | None:
    """Start building what the registered jobs keep for ``game`` at ``folder``; None when there is no job for the game
    or a run of it is under way already (one per game)."""
    with _lock:
        jobs = sorted((job for job in _g_jobs.values() if game in job.games), key=lambda job: (job.rank, job.name))
        if not jobs or game in _g_running:
            return None
        run = CAheadRun(game, Path(folder), jobs)
        _g_running[game] = run
    run.start()
    return run


def is_building(game: str) -> bool:
    """Whether a build ahead of ``game`` is under way."""
    with _lock:
        return game in _g_running
