"""The forward games' draws (``render.fxcdraw.CFxcDraw``): a stamped fill refills a buffer only where an input it reads
changed (as ``test_gamedraw`` tests for 117's), the pass's shared buffers keep their stamps, and the helpers that key
and write a frame's values give the bytes ``gameshader.set_values`` does."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("PySide6")
from annotoolbox.infra.dxc import SConstantBuffer, SVariable
from annotoolbox.render import fxcdraw
from annotoolbox.render import gameshader as gs


def _layouts() -> dict[str, SConstantBuffer]:
    """A buffer per input: the frame's, the material's, the place's, one that reads both of those, and one no part
    writes."""
    variables = {
        "cbPerFrame": [SVariable("cCamera", 0, 16, "float4", 1, 4)],
        "cbMaterial": [SVariable("cTint", 0, 16, "float4", 1, 4)],
        "cbPlace": [SVariable("cPlace", 0, 16, "float4", 1, 4)],
        "cbBoth": [SVariable("cTint", 0, 16, "float4", 1, 4), SVariable("cCamera", 16, 16, "float4", 1, 4)],
        "cbNone": [SVariable("cUnused", 0, 16, "float4", 1, 4)],
    }
    return {name: SConstantBuffer(name, 32, found) for name, found in variables.items()}


class FakeWrites:
    """The parts of a fill: what each part wrote, and into which buffers."""

    def __init__(self) -> None:
        self.m_calls: list[tuple[str, list[str]]] = []
        self.m_values = {"frame": 1.0, "model": 2.0}

    def part(self, tag: str, names: set[str], key: tuple, member_of: dict[str, str]) -> fxcdraw.SPart:
        def write(buffers: dict) -> None:
            self.m_calls.append((tag, sorted(buffers)))
            for buffer in buffers.values():
                for member, kind in member_of.items():
                    buffer.set(member, [self.m_values[kind]] * 4)

        return fxcdraw.SPart(tag, frozenset(names), key, write)


def _draw(shared=None) -> fxcdraw.CFxcDraw:
    layouts = _layouts()
    draw = fxcdraw.CFxcDraw.__new__(fxcdraw.CFxcDraw)
    draw.m_program, draw.m_shared = SimpleNamespace(m_cbuffers=layouts), shared
    draw.m_constants = {name: gs.CConstants(layout) for name, layout in layouts.items()}
    draw.m_buffers, draw.m_rhi = {name: name for name in layouts}, None
    draw._m_filled, draw._m_names = {}, {}
    return draw


def _parts(writes: FakeWrites, frame=("camera 1",), model=("model 1",)) -> tuple:
    members = {"cCamera": "frame", "cTint": "model", "cPlace": "model"}
    return (
        writes.part("frame", {"cCamera"}, frame, {"cCamera": "frame"}),
        writes.part("model", {"cTint", "cPlace"}, model, {k: v for k, v in members.items() if v == "model"}),
    )


def _prepare(draw: fxcdraw.CFxcDraw, parts: tuple, due: dict | None = None) -> set[str]:
    """The buffers a ``prepare`` of ``parts`` sends."""
    return set(draw._fill_parts(parts, {**(due or {}), **draw.m_constants}, due or {}))


def test_a_buffer_is_filled_once_and_again_only_when_an_input_it_reads_changed():
    writes, draw = FakeWrites(), _draw()
    everything = set(draw.m_constants)
    assert _prepare(draw, _parts(writes)) == everything  # the first frame fills and sends every buffer
    assert _prepare(draw, _parts(writes)) == set()  # the same keys, new parts: nothing
    assert _prepare(draw, _parts(writes, frame=("camera 9",))) == set()  # refilled to the same bytes: nothing sent
    writes.m_values["frame"] = 5.0
    assert _prepare(draw, _parts(writes, frame=("camera 2",))) == {"cbPerFrame", "cbBoth"}
    writes.m_values["model"] = 7.0
    assert _prepare(draw, _parts(writes, frame=("camera 2",), model=("model 2",))) == {
        "cbMaterial",
        "cbPlace",
        "cbBoth",
    }
    assert _prepare(draw, _parts(writes, frame=("camera 2",), model=("model 2",))) == set()


def test_a_changed_input_runs_its_part_for_the_buffers_that_read_it_and_those_after_it_in_order():
    writes, draw = FakeWrites(), _draw()
    _prepare(draw, _parts(writes))
    writes.m_calls.clear()
    _prepare(draw, _parts(writes, frame=("camera 2",)))
    # the frame part ran for the buffers that read it; the model part (after it) for the buffer that reads both
    assert writes.m_calls == [("frame", ["cbBoth", "cbPerFrame"]), ("model", ["cbBoth"])]
    writes.m_calls.clear()
    _prepare(draw, _parts(writes, frame=("camera 2",), model=("model 2",)))
    assert writes.m_calls == [("model", ["cbBoth", "cbMaterial", "cbPlace"])]  # the frame part's buffers stand


def test_the_bytes_of_a_buffer_filled_in_steps_are_those_of_a_full_fill():
    writes, draw = FakeWrites(), _draw()
    _prepare(draw, _parts(writes))
    writes.m_values["frame"] = 5.0
    _prepare(draw, _parts(writes, frame=("camera 2",)))
    writes.m_values["model"] = 7.0
    _prepare(draw, _parts(writes, frame=("camera 2",), model=("model 2",)))
    fresh = _draw()
    _prepare(fresh, _parts(writes, frame=("camera 2",), model=("model 2",)))
    for name, constants in draw.m_constants.items():
        assert bytes(constants.m_data) == bytes(fresh.m_constants[name].m_data), name


def test_a_buffer_another_writer_changed_is_filled_again_and_a_new_buffer_object_too():
    writes, draw = FakeWrites(), _draw()
    _prepare(draw, _parts(writes))
    draw.m_constants["cbMaterial"].set("cTint", [9.0] * 4)  # not by a stamped fill
    assert _prepare(draw, _parts(writes)) == {"cbMaterial"}
    assert np.frombuffer(bytes(draw.m_constants["cbMaterial"].m_data[:16]), np.float32).tolist() == [2.0] * 4
    draw.m_constants["cbPlace"] = gs.CConstants(draw.m_constants["cbPlace"].m_reflection)  # made again
    assert _prepare(draw, _parts(writes)) == {"cbPlace"}
    draw._m_filled = {}  # a released draw
    assert _prepare(draw, _parts(writes)) == set(draw.m_constants)


def test_a_plain_fill_writes_and_sends_every_buffer_every_time(monkeypatch):
    sent = []
    batch = SimpleNamespace(updateDynamicBuffer=lambda buffer, offset, data: sent.append(buffer))
    draw = _draw()
    draw.m_srb, draw.m_pipeline, draw.m_keep, draw.m_mesh = object(), object(), [object()], SimpleNamespace(m_version=0)
    draw.m_uploaded, draw.m_error, draw._m_bound_buffers, draw._m_bound = 0, "", list(draw.m_buffers.values()), {}
    draw.m_program.m_numbers = {}
    monkeypatch.setattr(draw, "_shared_due", lambda: {})

    def plain(constants: dict) -> None:
        constants["cbMaterial"].set("cTint", [1.0] * 4)

    for _ in range(2):
        draw.prepare(None, None, batch, {}, plain)
    assert sorted(sent) == sorted(list(draw.m_constants) * 2)


def test_the_passs_shared_buffers_keep_their_stamps_across_draws_and_frames(monkeypatch):
    monkeypatch.setattr(fxcdraw, "uniform_buffer", lambda rhi, size: object())
    shared = fxcdraw.CSharedBuffers(SimpleNamespace(m_rhi=None, later=lambda resource: None))
    writes = FakeWrites()
    first, second = _draw(shared), _draw(shared)
    # the frame's buffer is the pass's: one constants object per layout, taken by the draw that binds it first
    for draw in (first, second):
        draw.m_constants.pop("cbPerFrame")
    shared.begin()
    due_first = first._shared_due()
    assert set(due_first) == {"cbPerFrame"} and second._shared_due() == {}
    assert set(first._fill_parts(_parts(writes), {**due_first, **first.m_constants}, due_first)) >= {"cbPerFrame"}
    shared.begin()
    due_second = second._shared_due()  # another draw is first now: the buffer's stamp is the pass's, not the draw's
    assert (
        set(second._fill_parts(_parts(writes), {**due_second, **second.m_constants}, due_second)) & {"cbPerFrame"}
        == set()
    )
    shared.begin()
    due_again = first._shared_due()
    changed = _parts(writes, frame=("camera 2",))
    writes.m_values["frame"] = 3.0
    assert "cbPerFrame" in first._fill_parts(changed, {**due_again, **first.m_constants}, due_again)
    shared.begin()
    due_last = second._shared_due()
    assert "cbPerFrame" not in second._fill_parts(changed, {**due_last, **second.m_constants}, due_last)
    shared.release()
    assert shared.filled(_layouts()["cbPerFrame"]) is None


def test_a_pass_shares_the_buffers_its_game_names_and_no_others(monkeypatch):
    monkeypatch.setattr(fxcdraw, "uniform_buffer", lambda rhi, size: object())
    context = SimpleNamespace(m_rhi=None, later=lambda resource: None)
    assert fxcdraw.CSharedBuffers(context).m_names is fxcdraw.FRAME_BUFFERS  # the forward games'
    shared = fxcdraw.CSharedBuffers(context, frozenset({"cbPlace", "cbBoth"}))
    first, second = _draw(shared), _draw(shared)
    for draw in (first, second):
        draw.m_constants.pop("cbPlace")
        draw.m_constants.pop("cbBoth")
        assert "cbPerFrame" in draw.m_constants  # a name the game did not give stays the draw's own
    shared.begin()
    assert set(first._shared_due()) == {"cbPlace", "cbBoth"} and second._shared_due() == {}
    assert first.m_buffers["cbPlace"] is second.m_buffers["cbPlace"]
    assert first.m_buffers["cbPerFrame"] == "cbPerFrame"


def test_a_frames_values_are_keyed_once_by_content_and_an_equal_frame_gets_the_same_key_object():
    fxcdraw.reset_keys()
    camera = gs.direct_camera((64, 32), (0.0, 5.0, 10.0), (0.0, 0.0, 0.0), 1.0, 0.5, 100.0)
    light = {"cLgtDirection": [0.0, 1.0, 0.0, 0.0], "cMtx": np.identity(4), "cRows": [[0, 1]] * 5000}
    names, key = fxcdraw.values_key(light, camera)
    assert names == {"cLgtDirection", "cMtx", "cRows"} and fxcdraw.values_key(light, camera)[1] is key
    again = {"cLgtDirection": [0.0, 1.0, 0.0, 0.0], "cMtx": np.identity(4), "cRows": [[0, 1]] * 5000}
    assert fxcdraw.values_key(again, camera)[1] is key  # a new dictionary of the same content: the same key
    moved = {**again, "cLgtDirection": [1.0, 0.0, 0.0, 0.0]}
    assert fxcdraw.values_key(moved, camera)[1] != key
    other = gs.direct_camera((64, 32), (1.0, 5.0, 10.0), (0.0, 0.0, 0.0), 1.0, 0.5, 100.0)
    assert fxcdraw.values_key(again, other)[1] != key
    distinct = {"cRows": [[i, 1] for i in range(40)]}
    assert fxcdraw.values_key(distinct)[1] != fxcdraw.values_key({"cRows": [[i, 2] for i in range(40)]})[1]
    fxcdraw.reset_keys()


def test_set_present_writes_the_bytes_set_values_does_and_visits_only_the_members_a_buffer_has():
    fxcdraw.reset_keys()
    layout = SConstantBuffer(
        "cb", 80, [SVariable("cA", 0, 16, "float4", 1, 4), SVariable("cRows", 16, 64, "float4", 1, 4, 4)]
    )
    values = {"cA": [1.0, 2.0, 3.0, 4.0], "cMissing": 3.0, "cRows": [[1.0] * 4, [2.0] * 4, [3.0] * 4], "cA.x": 5.0}
    reference, present = gs.CConstants(layout), gs.CConstants(layout)
    gs.set_values([reference], values, ("cRows",))
    fxcdraw.set_present([present], values, ("cRows",))
    assert bytes(present.m_data) == bytes(reference.m_data) and bytes(present.m_data) != bytes(len(present.m_data))
    assert fxcdraw.member_names(layout) == {"cA", "cRows"}
    fxcdraw.reset_keys()
