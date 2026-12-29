"""The model view's tick asks for a frame only when something arrived, not on every tick while files load."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.modelkit import modelrender
from annotoolbox.modelkit.modelrender import CModelRenderer


class FakeRenderer:
    """What the tick reads of a renderer, with the loading state as a test sets it."""

    def __init__(self) -> None:
        self.m_busy, self.m_arrived = 3, False
        self.m_box, self.m_longest_fade, self.m_has_clock_parts = None, 0.0, []

    def busy(self) -> int:
        return self.m_busy

    def wants_frame(self) -> bool:
        arrived, self.m_arrived = self.m_arrived, False
        return arrived


def _ticks(view, count: int) -> int:
    asked = []
    view.update = lambda: asked.append(1)
    for _ in range(count):
        view._tick()
    return len(asked)


def test_the_tick_draws_while_loading_only_when_something_arrived(qt):
    from annotoolbox.modelkit.widgets.modelview import CRhiModelView

    view = CRhiModelView("d3d12")
    view._m_timer.stop()
    view.m_renderer = FakeRenderer()
    assert _ticks(view, 10) == 0  # ten ticks of loading, nothing arrived: no frame
    view.m_renderer.m_arrived = True
    assert _ticks(view, 3) == 1  # one arrival, one frame
    view.m_is_playing = True
    assert _ticks(view, 3) == 3  # a playing model still moves on every tick
    view.m_renderer = None
    view.deleteLater()


def test_the_view_is_a_window_of_its_own_only_where_one_can_be_made(qt, monkeypatch):
    from annotoolbox.modelkit.widgets import modelview
    from annotoolbox.render import rhiwindow

    plain = modelview.make_view("d3d12", is_own_window=True)  # the tests' offscreen platform makes no native windows
    assert type(plain) is modelview.CRhiModelView
    plain.deleteLater()
    monkeypatch.setattr(rhiwindow, "is_possible", lambda backend: backend == "d3d12")
    own = modelview.make_view("d3d12", is_own_window=True)
    assert type(own) is modelview.CWindowModelView
    own.deleteLater()
    off = modelview.make_view("d3d12")  # the switch is off by default
    assert type(off) is modelview.CRhiModelView
    off.deleteLater()


def test_a_window_view_says_frame_swapped_after_each_frame_and_draws_when_asked(qt, monkeypatch):
    from annotoolbox.modelkit.widgets.modelview import CWindowModelView
    from annotoolbox.render import rhiwindow

    view = CWindowModelView("d3d12")
    view._m_timer.stop()
    swapped, frames = [], []
    monkeypatch.setattr(rhiwindow.CRhiWindowView, "frame_now", lambda self: frames.append(1))
    view.frameSwapped.connect(lambda: swapped.append(len(frames)))
    view.frame_now()
    assert frames == [1] and swapped == [1]  # the signal follows the frame
    view.m_renderer = FakeRenderer()
    assert _ticks(view, 3) == 0  # the tick asks as the widget's does: nothing arrived, no frame
    view.deleteLater()


def test_the_window_view_forgets_its_renderer_with_the_device_and_shows_the_scene_again(qt):
    from annotoolbox.modelkit.widgets.modelview import CWindowModelView

    view = CWindowModelView("d3d12")
    view._m_timer.stop()
    released, scene = [], object()
    view.m_scene, view.m_renderer = scene, SimpleNamespace(release=lambda: released.append(1))
    view.released(None)
    assert released == [1] and view.m_renderer is None and view._m_pending is scene
    view.deleteLater()


def test_the_viewer_makes_its_view_from_the_settings_switches(qt, monkeypatch):
    from annotoolbox.render import rhiwindow
    from annotoolbox.viewer import viewerwindow

    made = []
    monkeypatch.setattr(
        viewerwindow, "make_view", lambda backend, is_own_window=False: made.append(is_own_window) or None
    )
    for switches, expected in (
        ({}, True),
        ({rhiwindow.OWN_WINDOW: False}, False),
        ({rhiwindow.OWN_WINDOW: True}, True),
    ):
        host = SimpleNamespace(m_settings=SimpleNamespace(view_switches=switches))
        viewerwindow.CViewerWindow._new_view(host, "d3d12")
        assert made[-1] is expected  # on by default

    pacing = []
    view = viewerwindow.CWindowModelView("d3d12")
    view._m_timer.stop()
    monkeypatch.setattr(view, "set_pacing", lambda *args: pacing.append(args))
    monkeypatch.setattr(viewerwindow, "make_view", lambda backend, is_own_window=False: view)
    switches = {rhiwindow.VSYNC_OFF: True, rhiwindow.FRAME_CAP: True}
    viewerwindow.CViewerWindow._new_view(SimpleNamespace(m_settings=SimpleNamespace(view_switches=switches)), "d3d12")
    assert pacing == [(True, rhiwindow.FRAME_CAP_FPS)]  # the bench's switches reach a window view
    view.deleteLater()


def _renderer(*, arrived: bool = False, game_arrived: bool = False, again: bool = False, left: int = 0):
    game = SimpleNamespace(changed=lambda: game_arrived, again=lambda: again)
    return SimpleNamespace(
        changed=lambda: arrived,
        m_game_pass=game,
        m_state=SimpleNamespace(look=modelrender.SHADERS),
        m_ctx=SimpleNamespace(m_make_left=left),
    )


def test_a_renderer_wants_a_frame_for_an_arrival_or_work_the_last_frame_left():
    wants = CModelRenderer.wants_frame
    assert not wants(_renderer())  # loading alone is no reason
    assert wants(_renderer(arrived=True))  # a file came in
    assert wants(_renderer(game_arrived=True))  # a shader compile or the install's source came in
    assert wants(_renderer(left=2))  # new parts waited for a later frame (the make budget)
    assert wants(_renderer(again=True))  # a read-back that moved
    plain = _renderer(again=True)
    plain.m_state.look = "editor"
    assert not wants(plain)  # the game's pass is not drawing
