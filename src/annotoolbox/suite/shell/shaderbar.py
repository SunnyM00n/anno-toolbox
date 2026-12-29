"""The shader progress bar of the window's status bar, beside the live link: the game look's shader compiles in flight
(``infra.shadertrack``: any thread reports, the bar changes on the window's thread through a signal). A part of the
start-up stage shows "done of total" (``render.shaderstart.run``); compiles of an island opened meanwhile show as a
bar that only moves. The current compile is the tooltip; nothing compiles, no bar.

``attach(window)`` makes the bar and puts it into the window's status bar; the window keeps it as ``shader_bar``.
docs/start/suite.md "The shader progress bar".
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMainWindow

from ...infra import shadertrack
from ...infra.i18n import tr
from ..background import emit_named
from ..widgets import windowkit


class CShaderBar(QObject):
    """The feed of the compiles into the window's running jobs; ``changed`` carries the snapshot from the thread that
    reports to the window's. ``m_task`` is the job while something compiles."""

    changed = Signal(object)

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self.m_tasks = windowkit.tasks_of(window)
        self.m_task: int | None = None
        self.changed.connect(self.show_state)
        self._m_remove = shadertrack.on_change(self._emit)
        self.show_state(shadertrack.snapshot())

    def _emit(self, state: shadertrack.SSnapshot) -> None:
        # queued when it comes from another thread: the UI thread is never waited for
        if not emit_named(self, "changed", state):  # the window closed meanwhile
            self.close()

    def show_state(self, state: shadertrack.SSnapshot) -> None:
        if not state.busy:
            if self.m_task is not None:
                self.m_tasks.end(self.m_task)
                self.m_task = None
            return
        paused = state.is_paused
        pause = (tr("common.shader_resume") if paused else tr("common.shader_pause")), self._toggle_pause
        if state.total:  # a part of the start-up stage: n of m; an island's own compiles are not the stage's to hold
            text = tr("common.shader_progress_format").replace("%v", str(state.done)).replace("%m", str(state.total))
            fraction: float | None = state.done / state.total
        else:  # compiles of the island's own: no total to count to
            text = tr("common.shader_compiling_format", count=len(state.active))
            fraction = None
        current = state.active[-1] if state.active else ""
        tip = tr("common.shader_progress_tip_now", what=current) if current else tr("common.shader_progress_tip")
        if self.m_task is None:
            self.m_task = self.m_tasks.begin(text, extra=pause if state.total else None, in_place_s=0.0, tip=tip)
        self.m_tasks.update(self.m_task, fraction, text, pause if state.total else None, tip)  # None: no Pause left

    @staticmethod
    def _toggle_pause() -> None:
        shadertrack.pause(not shadertrack.paused())

    def close(self) -> None:
        self._m_remove()


def attach(window: QMainWindow) -> CShaderBar:
    """The feed for ``window``'s running jobs (its status bar shows them, right of the other jobs)."""
    shader = CShaderBar(window)
    window.destroyed.connect(lambda *_: shader.close())
    return shader
