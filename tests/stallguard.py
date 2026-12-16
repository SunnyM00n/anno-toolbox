"""A parallel run that stops making progress ends with a diagnosis instead of sitting for hours. The hang guard
(``hangguard.py``) watches one test; this watches the gaps between the events the workers send to the controller (a test
starting, finishing or reporting): a lost message leaves every worker waiting for its next test and the controller for
an event, with no test running for the hang guard to see. After ``ANNO_TEST_STALL`` seconds of silence (default: the
longest test limit plus five minutes) the controller writes the diagnosis (the scheduler's state, what each worker was
last given, the stacks of the controller and, with py-spy, of every worker) to stderr and to a file under ``out/``
(``ANNO_TEST_STALL_DIR``), ends the workers and itself with exit code 7 and one line naming the file. ``conftest.py``
installs it on the controller of a parallel run; a serial run has the hang guard's per-test limit."""

from __future__ import annotations

import faulthandler
import io
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import pytest
from tests import hangguard

EXIT_CODE = 7  # pytest's own codes stop at 5, the hang guard uses 3, the children 4 and 5
LONGEST_TEST_S = 900.0  # the largest ``time_limit`` a test marks
MARGIN_S = 300.0
MIN_XDIST = (3, 9)  # 3.8 never re-sends the units of a crashed worker to its replacement: the run hangs (xdist #1417)
SPY_TIMEOUT_S = 30.0
PID_PROPERTY = "stallguard_pid"


def seconds() -> float:
    try:
        return float(os.environ["ANNO_TEST_STALL"])
    except (KeyError, ValueError):
        return max(hangguard.seconds(), LONGEST_TEST_S) + MARGIN_S


def too_old(version: str) -> bool:
    """Whether this pytest-xdist version hangs after a worker crash."""
    try:
        return tuple(int(part) for part in version.split(".")[:2]) < MIN_XDIST
    except ValueError:
        return False


def py_spy() -> str | None:
    """The py-spy of the venv or the PATH, None without one."""
    beside = Path(sys.executable).with_name("py-spy.exe" if os.name == "nt" else "py-spy")
    return str(beside) if beside.is_file() else shutil.which("py-spy")


class WorkerPid:
    """In a worker: every test report carries the worker's process id, which the controller cannot see otherwise (the
    process a worker is launched as can be a launcher in front of the interpreter, which py-spy cannot read)."""

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        report = (yield).get_result()
        if call.when == "setup":
            report.user_properties.append((PID_PROPERTY, os.getpid()))


def stacks_of(pid: int) -> str:
    """``py-spy dump`` of a process, or the reason there is none."""
    spy = py_spy()
    if spy is None:
        return "(py-spy is not installed: no stacks of the workers)"
    command = [spy, "dump", "--pid", str(pid)]
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            text=True,
            errors="replace",
            timeout=SPY_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return f"(py-spy failed: {error})"
    return (done.stdout + done.stderr).strip() or f"(py-spy printed nothing, exit {done.returncode})"


def end_process_tree(pid: int) -> None:
    """End a process and the processes it started (a worker, the interpreter behind its launcher, its children)."""
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            check=False,
            timeout=30,
        )
    else:
        os.kill(pid, signal.SIGKILL)


def pending_line(worker: str, pending: list[str]) -> str:
    return f"  {worker}: {len(pending)} given and not reported" + (f", first: {pending[0]}" if pending else "")


class StallPlugin:
    """The controller's side: counts every event of the workers as progress and ends the run when none comes for
    ``limit`` seconds while the session still runs."""

    def __init__(
        self,
        config: pytest.Config,
        limit: float,
        out_dir: Path,
        clock: Callable[[], float] = time.monotonic,
        exit_run: Callable[[int], None] = os._exit,
    ):
        self.config = config
        self.limit = limit
        self.out_dir = out_dir
        self.clock = clock
        self.exit_run = exit_run
        self.last = clock()
        self.armed = False  # from the first event: collection and start-up are not watched
        self.finished_run = threading.Event()
        self.nodes: dict[str, object] = {}  # the workers by id
        self.last_event: dict[str, tuple[float, str]] = {}  # per worker: when, what
        self.started: dict[str, float] = {}  # tests started and not finished
        self.pids: dict[str, int] = {}  # the worker's own process id, from its reports (``WorkerPid``)
        self.collected = 0
        self.done = 0
        self.fired = threading.Event()

    def touch(self) -> None:
        self.last = self.clock()
        if not self.armed:
            self.armed = True
            threading.Thread(target=self._watch, name="stall-guard", daemon=True).start()

    def pytest_runtest_logstart(self, nodeid: str) -> None:
        self.started[nodeid] = self.clock()
        self.touch()

    def pytest_runtest_logfinish(self, nodeid: str) -> None:
        self.started.pop(nodeid, None)
        self.done += 1
        self.touch()

    @pytest.hookimpl(trylast=True)
    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        node = getattr(report, "node", None)
        gateway = getattr(node, "gateway", None)
        if gateway is not None:
            self.last_event[gateway.id] = (self.clock(), f"{report.when} {report.outcome} {report.nodeid}")
            for key, value in report.user_properties:
                if key == PID_PROPERTY:
                    self.pids[gateway.id] = int(value)
        self.touch()

    @pytest.hookimpl(optionalhook=True)
    def pytest_testnodeready(self, node) -> None:
        self.nodes[node.gateway.id] = node
        self.touch()

    @pytest.hookimpl(optionalhook=True)
    def pytest_testnodedown(self, node, error) -> None:
        self.last_event[node.gateway.id] = (self.clock(), f"worker down: {error}")
        self.touch()

    @pytest.hookimpl(optionalhook=True)
    def pytest_xdist_node_collection_finished(self, node, ids) -> None:
        self.collected = len(ids)
        self.touch()

    def pytest_sessionfinish(self) -> None:
        self.finished_run.set()

    def _watch(self) -> None:
        while not self.finished_run.wait(min(5.0, self.limit / 4)):
            quiet = self.clock() - self.last
            if quiet > self.limit:
                self.end(quiet)
                return

    def scheduler_state(self) -> list[str]:
        """What the controller thinks each worker still has to run (the scheduler's own books)."""
        dsession = self.config.pluginmanager.getplugin("dsession")
        sched = getattr(dsession, "sched", None)
        if sched is None:
            return ["scheduler: none yet"]
        waiting = getattr(sched, "workqueue", None)  # the scope and group schedulers; the load one keeps a list
        waiting = getattr(sched, "pending", ()) if waiting is None else waiting
        lines = [f"scheduler {type(sched).__name__}: {len(waiting)} not yet given out"]
        for node, units in getattr(sched, "assigned_work", {}).items():
            pending = [nodeid for unit in units.values() for nodeid, is_done in unit.items() if not is_done]
            lines.append(pending_line(node.gateway.id, pending))
        collection = getattr(sched, "collection", None) or []
        for node, indexes in getattr(sched, "node2pending", {}).items():
            lines.append(pending_line(node.gateway.id, [collection[i] for i in indexes if i < len(collection)]))
        return lines

    def diagnosis(self, quiet: float, stacks: bool = True) -> str:
        now = self.clock()
        out = [f"STALL: no worker event for {quiet:.0f} s (limit {self.limit:g} s, ANNO_TEST_STALL)"]
        out.append(f"tests reported finished: {self.done} of {self.collected}")
        out += self.scheduler_state()
        out.append("workers (age of the last report, what it was):")
        for name in sorted(set(self.nodes) | set(self.last_event)):
            seen = self.last_event.get(name)
            out.append(f"  {name}: " + (f"{now - seen[0]:.0f} s ago, {seen[1]}" if seen else "no report yet"))
        out.append("started and not finished (no worker named by pytest's report):")
        out += [f"  {now - when:.0f} s: {nodeid}" for nodeid, when in sorted(self.started.items(), key=lambda i: i[1])]
        text = "\n".join(out)
        if not stacks:
            return text
        buffer = io.StringIO()
        with tempfile.TemporaryFile("w+", encoding="utf-8") as handle:  # faulthandler needs a file descriptor
            faulthandler.dump_traceback(file=handle, all_threads=True)
            handle.seek(0)
            buffer.write(f"\n\n--- the controller's stacks (faulthandler)\n{handle.read()}")
        buffer.write(f"\n--- py-spy of the controller (pid {os.getpid()})\n{stacks_of(os.getpid())}\n")
        for name in sorted(self.nodes):
            pid = self.pids.get(name)  # a worker that has reported; the launcher (venv shim) is no Python process
            if pid is not None:
                buffer.write(f"\n--- py-spy of {name}, pid {pid}\n{stacks_of(pid)}\n")
            else:
                buffer.write(f"\n--- py-spy of {name}: it has sent no report, so its process id is not known\n")
        return text + buffer.getvalue()

    def launched(self) -> dict[str, int]:
        """The process each worker was started as (ended with everything it started)."""
        found: dict[str, int] = {}
        for name, node in self.nodes.items():
            pid = getattr(getattr(getattr(node.gateway, "_io", None), "popen", None), "pid", None)  # type: ignore[attr-defined]
            if pid:
                found[name] = pid
        return found

    def end_workers(self) -> None:
        for pid in self.launched().values():
            try:
                end_process_tree(pid)
            except (OSError, subprocess.SubprocessError):
                pass

    def end(self, quiet: float) -> None:
        """The diagnosis to stderr and ``out/``, the workers ended, then this process with ``EXIT_CODE``."""
        text = self.diagnosis(quiet)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        path = self.out_dir / f"stall-{stamp}-{os.getpid()}.txt"
        try:
            self.out_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(text + "\n", encoding="utf-8", newline="\n")
        except OSError:
            path = self.out_dir / "(not written)"
        capture = self.config.pluginmanager.getplugin("capturemanager")
        if capture is not None:
            capture.suspend_global_capture()
        shown = path.relative_to(self.config.rootpath) if path.is_relative_to(self.config.rootpath) else path
        sys.stderr.write(f"\n{text}\n\npytest: no worker reported for {quiet:.0f} s - deadlock; diagnosis in {shown}\n")
        sys.stderr.flush()
        self.end_workers()
        self.fired.set()
        self.exit_run(EXIT_CODE)


def install(config: pytest.Config) -> StallPlugin | None:
    """Register the watchdog on the controller of a parallel run; None in a worker or a serial run."""
    if hasattr(config, "workerinput"):
        config.pluginmanager.register(WorkerPid(), "stallguard-pid")
        return None
    if not getattr(config.option, "numprocesses", None):
        return None
    import xdist

    if too_old(xdist.__version__):
        raise pytest.UsageError(f"pytest-xdist {xdist.__version__} hangs after a worker crash: install >=3.9")
    out_dir = Path(os.environ.get("ANNO_TEST_STALL_DIR") or config.rootpath / "out")
    plugin = StallPlugin(config, seconds(), out_dir)
    config.pluginmanager.register(plugin, "stallguard")
    return plugin
