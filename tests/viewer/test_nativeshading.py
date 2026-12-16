"""The viewer's frame parts through the module (``viewer.nativeshading``): each part made once, a part that fails
alone is QRhi's from then on and said once, the post's fallbacks, the GPU culling and the bench's pin."""

from types import SimpleNamespace

from annotoolbox.render import atmospherenative, nativegpu, postnative, shadingnative, shadowcullnative
from annotoolbox.render.nativeforeign import CNativeError
from annotoolbox.viewer import nativeshading
from annotoolbox.viewer.gamepass import CGamePass


class _Part:
    """What ``CNativeShading`` and ``CNativePost`` offer the look: an error, a release and a frame's end."""

    def __init__(self, *args, **kwargs) -> None:
        self.args, self.m_error, self.released, self.frames = args, "", 0, 0
        self.m_tables, self.m_fit = {"cBlueNoiseTex": "module noise"}, object()
        self.m_atmosphere_part = SimpleNamespace(m_history=SimpleNamespace(release=lambda: None))
        self.steady_with, self.restarts, self.ran = [], 0, []

    def release(self) -> None:
        self.released += 1

    def end_frame(self) -> None:
        self.frames += 1

    def settling(self) -> bool:
        return True

    def steady(self, step: float) -> None:
        self.steady_with.append(step)

    def restart(self) -> None:
        self.restarts += 1

    def run(self, ctx, image, size_px, framebuffer, view, maps) -> None:
        self.ran.append((image, size_px, framebuffer, view, maps))


def _look(monkeypatch, shading=_Part, post=_Part):
    monkeypatch.setattr(shadingnative, "CNativeShading", shading)
    monkeypatch.setattr(postnative, "CNativePost", post)
    monkeypatch.setattr(shadingnative, "is_enabled", lambda: True)
    monkeypatch.setattr(postnative, "is_enabled", lambda: True)
    monkeypatch.setattr(nativeshading.gamesky, "read_atmosphere", lambda text: {"text": text})
    monkeypatch.setattr(nativegpu, "keep_pipelines", lambda device, now: None)
    said, device = [], SimpleNamespace(ended=0)
    device.end_frame = lambda: setattr(device, "ended", device.ended + 1)
    renderer = SimpleNamespace(m_ctx=SimpleNamespace(m_rhi="rhi"), say=said.append)
    holder = SimpleNamespace(m_device=device, m_natives="natives", m_handover="handover")
    return nativeshading.CNativeLook(SimpleNamespace(m_renderer=renderer), holder), said, device


def test_the_shading_is_made_once_from_the_ambient_and_the_engines_tables(monkeypatch):
    look, _said, device = _look(monkeypatch)
    part = look.shading("tables", "ambient text")
    assert part is look.shading("tables", "ambient text")
    assert part.args == (device, "natives", "handover", "rhi", "tables", {"text": "ambient text"})


def test_a_shading_that_does_not_bind_is_qrhis_alone_and_said_once(monkeypatch):
    def refused(*_args):
        raise KeyError("csDeferredShading")

    look, said, _device = _look(monkeypatch, shading=refused)
    assert look.shading("tables", "") is None and look.shading("tables", "") is None
    assert len(said) == 1 and "csDeferredShading" in said[0]
    assert look.post_into(None, "image", (4, 4), None, "fbo") is True  # the post is its own part: still native


def test_the_switch_of_the_shading_leaves_it_out_without_a_word(monkeypatch):
    look, said, _device = _look(monkeypatch)
    monkeypatch.setattr(shadingnative, "is_enabled", lambda: False)
    assert look.shading("tables", "") is None and said == []


def test_a_part_that_raised_while_recording_is_let_go_and_not_made_again(monkeypatch):
    look, said, _device = _look(monkeypatch)
    part = look.shading("tables", "")
    part.m_error = "dispatch refused"
    look.take_failures()
    assert part.released == 1 and look.m_shading is None and len(said) == 1
    assert look.shading("tables", "") is None  # QRhi's shading from now on
    look.take_failures()
    assert len(said) == 1


def test_the_post_reads_the_modules_noise_and_composes_into_the_target(monkeypatch):
    look, _said, _device = _look(monkeypatch)
    look.shading("tables", "")
    assert look.post_into("ctx", "image", (8, 6), "lut", "fbo", noise="qrhi noise") is True
    image, size_px, framebuffer, view, maps = look.m_post.ran[0]
    assert (image, size_px, framebuffer, view) == ("image", (8, 6), "fbo", (8, 6))
    assert maps.lut == "lut" and maps.noise == "module noise"
    fresh, _said2, _device2 = _look(monkeypatch)
    fresh.post_into("ctx", "image", (8, 6), None, "fbo", noise="qrhi noise")
    assert fresh.m_post.ran[0][4].noise == "qrhi noise"  # no native shading: the engine's own


def test_a_target_the_module_has_no_format_for_sends_the_post_to_qrhi_once(monkeypatch):
    class NoFormat(_Part):
        def run(self, *_args) -> None:
            raise CNativeError("no native format for the view's 99")

    look, _said, _device = _look(monkeypatch, post=NoFormat)
    assert look.post_into("ctx", "image", (8, 6), None, "fbo") is False
    assert look.m_post.m_error and look.post_into("ctx", "image", (8, 6), None, "fbo") is False


def test_the_casters_are_culled_on_the_gpu_once_the_native_fit_runs(monkeypatch):
    made = []

    class Cull:
        m_error = ""

        def __init__(self, device, natives) -> None:
            made.append((device, natives))

        def release(self) -> None:
            pass

    monkeypatch.setattr(shadowcullnative, "CShadowCull", Cull)
    look, said, device = _look(monkeypatch)
    objects = SimpleNamespace(m_error="", m_cull=None)
    assert look.cull(objects) is False  # no native shading, no native fit: the CPU culls
    look.shading("tables", "")
    assert look.cull(objects) is True and look.cull(objects) is True
    assert made == [(device, "natives")] and said == []
    assert look.cull(objects, options_wanted=False) is False and objects.m_cull is None
    assert look.cull(None) is False


def test_a_culling_that_does_not_bind_is_said_once_and_the_cpu_culls(monkeypatch):
    def refused(*_args):
        raise KeyError("model_culler")

    monkeypatch.setattr(shadowcullnative, "CShadowCull", refused)
    look, said, _device = _look(monkeypatch)
    look.shading("tables", "")
    objects = SimpleNamespace(m_error="", m_cull=None)
    assert look.cull(objects) is False and look.cull(objects) is False
    assert len(said) == 1 and "model_culler" in said[0]


def test_the_pin_makes_the_accumulation_anew_and_starts_the_eye_at_its_target_on_fixed_steps(monkeypatch):
    class History:
        released = 0

        def __init__(self, owner) -> None:
            self.owner = owner

        def release(self) -> None:
            History.released += 1

    monkeypatch.setattr(atmospherenative, "CScatteringHistory", History)
    look, _said, _device = _look(monkeypatch)
    shading = look.shading("tables", "")
    old = shading.m_atmosphere_part.m_history = History(shading)
    look.post_into("ctx", "image", (8, 6), None, "fbo")
    look.pin(0.033)
    assert History.released == 1 and shading.m_atmosphere_part.m_history is not old
    assert shading.m_atmosphere_part.m_history.owner is shading
    assert look.m_post.steady_with == [0.033] and look.m_post.restarts == 1


def test_a_frames_end_counts_in_every_part_and_the_device_once(monkeypatch):
    look, _said, device = _look(monkeypatch)
    kept = []
    monkeypatch.setattr(nativegpu, "keep_pipelines", lambda device, now: kept.append(device))
    look.shading("tables", "")
    look.post_into("ctx", "image", (8, 6), None, "fbo")
    look.end_frame()
    assert (look.m_shading.frames, look.m_post.frames, device.ended, kept) == (1, 1, 1, [device])
    look.release()
    assert look.m_shading is None and look.m_post is None


def _gate(monkeypatch, **fields):
    look, said, device = _look(monkeypatch)
    gate = object.__new__(CGamePass)
    gate.m_switches = {}
    gate.m_shading = SimpleNamespace(m_error="", m_tables="tables", m_fixed={"cBlueNoiseTex": "qrhi noise"})
    gate._ready = lambda: SimpleNamespace(ambient_text=lambda: "ambient")
    gate.m_native = SimpleNamespace(m_shading=look, m_failed="", m_objects=None, m_device=device)
    gate.m_renderer = SimpleNamespace(m_ctx="ctx")
    for key, value in fields.items():
        setattr(gate, key, value)
    return gate, look


def test_the_frames_passes_take_the_native_shading_and_its_fit(monkeypatch):
    gate, look = _gate(monkeypatch)
    passes = SimpleNamespace(shading=None, fit=None)
    gate._native_shading(gate.m_native, passes, None, object(), None)
    assert passes.shading is look.m_shading and passes.fit is look.m_shading.m_fit


def test_without_a_sky_or_a_qrhi_shading_the_frame_keeps_the_qrhi_parts(monkeypatch):
    gate, _look_ = _gate(monkeypatch)
    passes = SimpleNamespace(shading=None, fit=None)
    gate._native_shading(gate.m_native, passes, None, None, None)  # no sky: the look's own light
    gate.m_shading.m_error = "did not compile"
    gate._native_shading(gate.m_native, passes, None, object(), None)
    assert passes.shading is None and passes.fit is None


def test_the_post_goes_through_the_module_and_ends_the_frame_either_way(monkeypatch):
    gate, look = _gate(monkeypatch)
    assert gate.post("image", (8, 6), "lut", "fbo") is True
    assert look.m_post.ran[0][4].noise == "qrhi noise" and look.m_post.frames == 1
    gate.m_switches["post"] = False  # the post chain switched off: the view's own finish, the frame still ends
    assert gate.post("image", (8, 6), "lut", "fbo") is False and look.m_post.frames == 2


def test_with_the_native_path_off_the_post_is_the_view_final_pass_as_before(monkeypatch):
    gate, _look_ = _gate(monkeypatch)
    gate.m_native = None
    assert gate.post("image", (8, 6), None, "fbo") is False
    gate.m_native = SimpleNamespace(m_shading=None, m_failed="no tier 2")
    assert gate.post("image", (8, 6), None, "fbo") is False  # no parts: ``nativemodel`` ends the device's frame


def test_the_devices_frame_ends_once_also_when_the_path_failed_or_the_post_is_off(monkeypatch):
    gate, look = _gate(monkeypatch)
    device = gate.m_native.m_device
    gate.post("image", (8, 6), None, "fbo")
    gate.m_native.m_failed = "device lost"
    assert gate.post("image", (8, 6), None, "fbo") is False
    gate.m_native.m_failed = ""
    gate.m_switches["post"] = False
    assert gate.post("image", (8, 6), None, "fbo") is False
    assert device.ended == 3  # once per frame, never twice


def test_a_new_model_starts_the_native_eye_adaptation_at_its_target(monkeypatch):
    gate, look = _gate(monkeypatch)
    look.post_into("ctx", "image", (8, 6), None, "fbo")
    gate._native_look(gate.m_native).restart()
    assert look.m_post.restarts == 1 and gate._native_look(None) is None


def test_the_view_draws_on_while_the_native_clouds_fill_in(monkeypatch):
    look, _said, _device = _look(monkeypatch)
    assert look.settling() is False  # nothing made yet
    look.shading("tables", "")
    assert look.settling() is True
    look.m_shading.m_error = "failed"
    assert look.settling() is False
