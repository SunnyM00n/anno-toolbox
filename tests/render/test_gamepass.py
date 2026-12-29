"""The game's-shaders pass keeps what its parts failed to compile: a ground that did not compile stays False."""

from types import SimpleNamespace

import numpy as np

from annotoolbox.render.gamepass import CGamePass


def test_a_ground_that_fails_to_compile_stays_false_and_is_not_asked_again():
    asked = []

    def failing_part(self, key, compile_, make, what, instead, on_error=lambda: None):
        asked.append(key)
        on_error()
        return None

    gate = object.__new__(CGamePass)
    gate.m_ground = None
    gate._part = failing_part.__get__(gate)  # the compile error path of ``ownpass.COwnPass._part``
    assert gate._ground(np.eye(4)) is None
    assert gate.m_ground is False
    assert gate._ground(np.eye(4)) is None
    assert asked == ["ground"]


def test_the_view_draws_on_while_the_clouds_and_fog_settle(monkeypatch):
    """The clouds and fog accumulate over frames (``gameatmosphere.CAccumulation``): after the camera stops, the
    pass is busy until each pixel was marched again, then the view rests as before."""
    from annotoolbox.render import ownpass

    monkeypatch.setattr(ownpass.COwnPass, "busy", lambda self: 0)
    gate = object.__new__(CGamePass)
    gate.m_is_settling = True
    assert gate.busy() == 1
    gate.m_is_settling = False
    assert gate.busy() == 0


def test_the_view_is_busy_while_the_modules_workers_still_make_pipelines(monkeypatch):
    """A frame leaves the parts of an unmade pipeline out: it is no quiet frame for a picture."""
    from annotoolbox.render import ownpass

    monkeypatch.setattr(ownpass.COwnPass, "busy", lambda self: 0)
    stats = {"pending": 2}
    gate = object.__new__(CGamePass)
    gate.m_is_settling = False
    gate.m_native = SimpleNamespace(m_device=SimpleNamespace(pipeline_stats=stats))
    assert gate.busy() == 2
    stats["pending"] = 0
    assert gate.busy() == 0
    gate.m_native = SimpleNamespace(m_device=None)  # the device is not made yet
    assert gate.busy() == 0


def test_the_native_path_is_not_made_with_the_switch_off_and_leaves_the_frame_as_it_is():
    gate = object.__new__(CGamePass)
    gate.m_is_native_wanted, gate.m_native = False, None
    assert gate._native() is None and gate.m_native is None  # no holder made
    ready = [("k", "part", {}, np.eye(4), object())]
    assert gate._native_objects(None, ready) == (ready, None)  # N1's seam: nothing taken out
    assert gate._native_shading(None, SimpleNamespace(), None, None, None) is None  # N2's seam


def test_a_viewer_whose_native_path_failed_draws_by_qrhi_and_its_holder_is_let_go_with_the_frame(monkeypatch):
    from annotoolbox.render import nativeholder

    class Failed:
        m_failed = "no tier 2"
        released = False

        def __init__(self, owner) -> None:
            pass

        def ready(self) -> bool:
            return False

        def release(self) -> None:
            Failed.released = True

    monkeypatch.setattr(nativeholder, "CNativeHolder", Failed)
    gate = object.__new__(CGamePass)
    gate.m_is_native_wanted, gate.m_native = True, None
    assert gate._native() is None and isinstance(gate.m_native, Failed)  # kept: asked once, failed for good
    gate.m_native.release()
    assert Failed.released


def test_the_scene_key_follows_the_clock_and_each_models_place_pose_values_and_raw_bytes():
    """``SPasses.scene``: the clouds' shadow is kept while every drawn model and the clock stand."""
    from types import SimpleNamespace

    from annotoolbox.render.gamepass import _scene_key

    def model(**changes):
        fields = {"m_world": np.eye(4), "m_palette": None, "m_values": {"cbCloth.cWind": 1.0}, "m_raw": {"cb": b"ab"}}
        return SimpleNamespace(**{**fields, **changes})

    plain = SimpleNamespace(m_world=np.eye(4), m_palette=None, m_values={}, m_raw={})
    still = _scene_key(0.0, [("a", model()), ("b", plain)])
    assert _scene_key(0.0, [("a", model()), ("b", plain)]) == still  # made anew each frame, equal by content
    moved = np.eye(4)
    moved[3, 0] = 1.0
    for changed in ({"m_world": moved}, {"m_palette": np.ones((2, 4, 4))}, {"m_values": {"cbCloth.cWind": 2.0}},
                    {"m_raw": {"cb": b"ac"}}):  # fmt: skip
        assert _scene_key(0.0, [("a", model(**changed)), ("b", plain)]) != still
    assert _scene_key(1.0, [("a", model()), ("b", plain)]) != still  # the view's clock moved
    assert _scene_key(0.0, [("a", model())]) != still and _scene_key(0.0, []) == (0.0, (), b"", ())


def test_a_skins_bind_pose_reads_the_game_models_mesh():
    from annotoolbox.render.gamepass import _palette

    model = SimpleNamespace(m_mesh=SimpleNamespace(bone_count=lambda per_vertex: 3))  # as gamedraw.CGameModel
    palette = _palette({"skinned": True}, model)
    assert palette.shape == (3, 4, 4)
