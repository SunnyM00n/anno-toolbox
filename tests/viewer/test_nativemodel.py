"""The viewer's native groups (``viewer.nativemodel``): which groups the module claims, how a group becomes ready, how a
frame takes the claimed groups out of the earlier path's list, and that every failure sends a group to the earlier path
alone, said once. The module is faked: no device is made."""

from types import SimpleNamespace

import numpy as np
import pytest

from annotoolbox.render.camera import MIRROR
from annotoolbox.render.nativepartshaders import SPartShaders
from annotoolbox.viewer import nativemodel, ownpass


class FakePart:
    def __init__(self) -> None:
        self.ready, self.filled, self.released, self.shots = True, True, False, []

    def prepare(self, is_background) -> None:
        pass

    def is_ready(self) -> bool:
        return self.ready

    def fill_maps(self) -> bool:
        return self.filled

    @property
    def m_is_filled(self) -> bool:
        return self.filled

    def models(self, level, drawn, has_shadows, mask=None) -> tuple:
        self.shots.append((level, drawn.count, has_shadows))
        return [f"draw{level}"], ([f"cast{level}"] if has_shadows else [])

    def release(self) -> None:
        self.released = True


class FakeObjects:
    def __init__(self, device, natives, has_stencil, dropped) -> None:
        self.args = (device, natives, has_stencil, dropped)
        self.m_error, self.m_failed, self.parts, self.m_cull = "", [], [], None
        self.uploads, self.ends, self.submits, self.released = 0, 0, 0, False

    def part(self, draws, shaders, instances, states) -> FakePart:
        made = FakePart()
        made.args = (draws, shaders, instances, states)
        self.parts.append(made)
        return made

    def upload(self, instances) -> None:
        self.uploads += 1

    def end_frame(self) -> None:
        self.ends += 1

    def submit(self) -> None:
        self.submits += 1

    def release(self) -> None:
        self.released = True


class FakeLoader:
    """A loader whose jobs finish when ``finish`` says so."""

    def __init__(self) -> None:
        self.is_done, self.jobs = False, {}

    def get(self, job, work):
        if not self.is_done:
            return None
        if job not in self.jobs:
            try:
                self.jobs[job] = work()
            except Exception as exc:  # as ``CLoader``: the job's error is its result
                self.jobs[job] = exc
        return self.jobs[job]


def _shaders(is_transparent: bool = False) -> SPartShaders:
    flags = SimpleNamespace(refs=(), prepass=False, is_transparent=is_transparent, state=None)
    return SPartShaders("variant", {}, {}, is_transparent, flags)


def _owner(monkeypatch, load=None):
    said, device = [], SimpleNamespace(ended=0)
    device.end_frame = lambda: setattr(device, "ended", device.ended + 1)
    holder = SimpleNamespace(m_device=device, m_natives="natives", m_objects=None, m_model=None, m_shading=None,
                             m_failed="")  # fmt: skip
    renderer = SimpleNamespace(m_game_loader=FakeLoader(), say=said.append, m_ctx=SimpleNamespace(m_rhi=None))
    owner = SimpleNamespace(m_is_native_wanted=True, m_native=holder, m_renderer=renderer, m_models={}, m_sorted="kept",
                            m_switches={}, m_waiting=0, m_quality=SimpleNamespace(dropped_levels=1), said=said,
                            _native=lambda: holder, _ready=lambda: "source", _key=lambda k, item: (k, 0, item["key"]))  # fmt: skip
    monkeypatch.setattr(nativemodel, "CNativeObjects", FakeObjects)
    monkeypatch.setattr(nativemodel.nativegpu, "keep_pipelines", lambda device, now: None)
    got = load or (
        lambda natives, source, view_part, item: nativemodel.SGroupLoad(
            nativemodel.SGroupDraws([["mesh"]], "m"), _shaders()
        )
    )
    monkeypatch.setattr(nativemodel, "_load", got)
    return owner, holder, renderer.m_game_loader


def _part(**changes):
    return SimpleNamespace(**{"cloth": None, "banner": None, "node": "Node", **changes})


def _item(**changes):
    return {"key": "mat", "skinned": None, **changes}


def _claim(owner, k=0):
    return nativemodel.claim(owner, k, _part(), _item())


def test_only_a_rigid_opaque_group_of_a_pass_with_the_switch_on_is_claimed(monkeypatch):
    owner, _holder, loader = _owner(monkeypatch)
    loader.is_done = True
    for view_part, item in ((_part(cloth=object()), _item()), (_part(), _item(skinned=object())),
                            (SimpleNamespace(cloth=None, banner=object(), node="n"), _item())):  # fmt: skip
        assert nativemodel.claim(owner, 0, view_part, item) is None
    owner.m_is_native_wanted = False
    assert _claim(owner) is None
    assert owner.m_native.m_model is None  # nothing made for what it does not draw


def test_a_group_waits_while_the_native_path_is_not_ready_and_is_the_earlier_paths_once_it_failed(monkeypatch):
    owner, holder, _loader = _owner(monkeypatch)
    owner._native = lambda: None
    assert _claim(owner) is nativemodel.PENDING
    holder.m_failed = "no tier 2"
    assert _claim(owner) is None


def test_a_group_is_ready_when_its_shaders_are_found_its_pipelines_made_and_its_maps_up(monkeypatch):
    owner, holder, loader = _owner(monkeypatch)
    assert _claim(owner) is nativemodel.PENDING  # the background job runs
    loader.is_done = True
    model = holder.m_model
    first = _claim(owner)
    assert isinstance(first, nativemodel.CModelGroup) and first is model.m_groups[(0, 0, "mat")]
    assert holder.m_objects is model.m_objects
    assert model.m_objects.args == (holder.m_device, "natives", False, 1)  # the preset's levels
    part = first.m_part
    part.ready = False
    assert _claim(owner) is nativemodel.PENDING  # pipelines still being made
    part.ready, part.filled = True, False
    assert _claim(owner) is nativemodel.PENDING  # maps go up over frames
    part.filled = True
    assert _claim(owner) is first
    assert part.args[3]["main"] is not None and set(part.args[3]) == {"main", "prepass", "shadow"}


@pytest.mark.parametrize(
    ("load", "is_said"),
    [
        (
            lambda natives, source, view_part, item: nativemodel.SGroupRefusal("a transparent part", is_quiet=True),
            False,
        ),
        (lambda natives, source, view_part, item: nativemodel.SGroupRefusal("CNativeError: no technique"), True),
        (lambda natives, source, view_part, item: (_ for _ in ()).throw(OSError("mesh")), True),
    ],
)
def test_a_group_the_module_does_not_draw_goes_to_the_earlier_path_and_is_not_asked_again(monkeypatch, load, is_said):
    owner, holder, loader = _owner(monkeypatch, load)
    loader.is_done = True
    owner.m_models[(0, 0, "mat")] = "stale"
    assert _claim(owner) is None
    assert (0, 0, "mat") in holder.m_model.m_off and (0, 0, "mat") not in owner.m_models
    assert owner.m_sorted is None  # its sorting made again: the earlier path compiles it
    assert len(owner.said) == int(is_said)
    assert _claim(owner) is None and len(owner.said) == int(is_said)  # off for the scene


def test_a_part_that_does_not_make_goes_to_the_earlier_path_with_its_device_side_let_go(monkeypatch):
    owner, holder, loader = _owner(monkeypatch)
    loader.is_done = True
    _claim(owner)  # makes the feeder
    broken = FakePart()
    broken.prepare = lambda is_background: (_ for _ in ()).throw(RuntimeError("no pipeline"))
    holder.m_model.m_objects.part = lambda *a: broken
    owner.m_sorted = "kept"
    holder.m_model.forget(holder.m_model.m_groups[(0, 0, "mat")])
    assert _claim(owner) is None and broken.released
    assert "no pipeline" in owner.said[0]


def _ready_group(monkeypatch):
    owner, holder, loader = _owner(monkeypatch)
    loader.is_done = True
    _claim(owner)
    group = _claim(owner)
    assert isinstance(group, nativemodel.CModelGroup)
    return owner, holder, group


def test_a_frame_takes_the_claimed_groups_out_and_records_one_instance_each_at_the_mirrored_place(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    place = np.eye(4)
    place[:3, 3] = (1.0, 2.0, 3.0)
    other = ("k2", "part", {}, np.eye(4), "qrhi model")
    ready = [((0, 0, "mat"), "part", {}, place, group), other]
    rest, draws = nativemodel.frame(owner, holder, ready)
    assert rest == [other]
    assert draws.runs == ["draw0"] and draws.caster_runs == ["cast0"] and draws.casters  # shadows are on
    assert group.m_part.shots == [(0, 1, True)]
    assert np.allclose(group.m_world, MIRROR @ place)
    assert draws.scene == [(((0, 0, "mat"), True), group)]
    assert holder.m_model.m_objects.uploads == 1
    assert nativemodel.frame(owner, holder, [other]) == ([other], None)  # no group: nothing recorded


def test_a_group_keeps_its_record_while_it_stands_and_rewrites_it_in_place_when_it_moves(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    world = MIRROR @ np.eye(4)
    first = group.places(world)
    assert group.places(world.copy()) is first  # the same version: the store sends nothing
    moved = world.copy()
    moved[:3, 3] = 5.0
    second = group.places(moved)
    assert second is not first and second.owner is first.owner is group and second.version is not first.version
    store = holder.m_model.m_instances.m_store
    start = store.slab(first)[0]
    assert store.slab(second)[0] == start and store.m_records.m_top == 1  # in place: no second record


def test_a_frame_of_the_same_places_keeps_the_last_frames_draws_and_begins_no_instance_frame(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    place = np.eye(4)
    ready = [((0, 0, "mat"), "part", {}, place, group)]
    _rest, first = nativemodel.frame(owner, holder, ready)
    serial = holder.m_model.m_instances.m_serial
    _rest, again = nativemodel.frame(owner, holder, [((0, 0, "mat"), "part", {}, place.copy(), group)])
    assert again is first and group.m_part.shots == [(0, 1, True)]  # no new draws were made
    assert holder.m_model.m_instances.m_serial == serial  # the device keeps the words it has
    assert holder.m_model.m_objects.uploads == 2  # the materials are still looked at
    moved = place.copy()
    moved[:3, 3] = 4.0
    _rest, third = nativemodel.frame(owner, holder, [((0, 0, "mat"), "part", {}, moved, group)])
    assert third is not first and len(group.m_part.shots) == 2  # a moved group: made again
    owner.m_switches["shadows"] = False
    _rest, fourth = nativemodel.frame(owner, holder, [((0, 0, "mat"), "part", {}, moved, group)])
    assert fourth is not third and fourth.caster_runs == []  # the shadow switch is part of what a frame is made of
    holder.m_model.m_objects.m_cull = object()  # the GPU culling arrives: the casters are made another way
    assert nativemodel.frame(owner, holder, [((0, 0, "mat"), "part", {}, moved, group)])[1] is not fourth


def test_a_group_without_shadows_leaves_the_casters_out(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    owner.m_switches["shadows"] = False
    rest, draws = nativemodel.frame(owner, holder, [((0, 0, "mat"), "p", {}, np.eye(4), group)])
    assert draws.caster_runs == [] and not draws.casters and draws.scene[0][0][1] is False


def test_the_groups_of_a_native_path_that_is_gone_are_let_go_and_the_frame_has_none_of_them(monkeypatch):
    owner, _holder, group = _ready_group(monkeypatch)
    owner.m_models[(0, 0, "mat")] = group
    other = ("k2", "part", {}, np.eye(4), "qrhi model")
    rest, draws = nativemodel.frame(owner, None, [((0, 0, "mat"), "p", {}, np.eye(4), group), other])
    assert rest == [other] and draws is None
    assert group.m_part is None and (0, 0, "mat") not in owner.m_models and owner.m_sorted is None


def test_a_part_whose_draw_raised_goes_to_the_earlier_path_said_once(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    part = group.m_part
    owner.m_models[(0, 0, "mat")] = group
    holder.m_model.m_objects.m_failed.append((part, "the set"))
    nativemodel.take_failures(owner)
    assert part.released and (0, 0, "mat") in holder.m_model.m_off and (0, 0, "mat") not in owner.m_models
    assert holder.m_model.m_objects.m_failed == [] and len(owner.said) == 1 and "the set" in owner.said[0]
    assert owner.m_sorted is None


def test_objects_that_raised_turn_every_group_off_and_are_let_go(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    objects = holder.m_model.m_objects
    owner.m_models[(0, 0, "mat")] = group
    objects.m_error = "RuntimeError: device removed"
    nativemodel.take_failures(owner)
    assert objects.released and holder.m_objects is None and group.m_part is None
    assert owner.m_models == {} and len(owner.said) == 1 and "device removed" in owner.said[0]
    assert _claim(owner) is None  # off for good: the earlier path draws every group


def test_a_new_scene_lets_every_group_go_and_forgets_the_groups_the_earlier_path_draws(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    holder.m_model.m_off.add("old key")
    part = group.m_part
    nativemodel.release_scene(owner)
    assert part.released and holder.m_model.m_groups == {} and holder.m_model.m_off == set()
    nativemodel.release_scene(SimpleNamespace(m_native=None))  # no holder: nothing to do


def test_the_frame_end_counts_the_objects_and_ends_the_device_only_where_the_frame_parts_do_not(monkeypatch):
    owner, holder, _group = _ready_group(monkeypatch)
    model = holder.m_model
    model.begin_frame()  # the first frame has no previous one to end
    assert model.m_objects.ends == 0 and holder.m_device.ended == 0
    model.begin_frame()
    assert model.m_objects.ends == 1 and holder.m_device.ended == 1
    holder.m_shading = object()  # the frame parts end the device's frame after the post
    model.begin_frame()
    assert model.m_objects.ends == 2 and holder.m_device.ended == 1


def test_a_frame_that_is_not_drawn_sends_the_uploads_made_so_far(monkeypatch):
    owner, holder, group = _ready_group(monkeypatch)
    owner.m_waiting = 1
    nativemodel.frame(owner, holder, [((0, 0, "mat"), "p", {}, np.eye(4), group)])
    assert holder.m_model.m_objects.submits == 1


def test_ownpass_asks_the_native_module_before_it_compiles_a_group(monkeypatch):
    gate = object.__new__(ownpass.COwnPass)
    gate.m_models = {}
    key = gate._key(3, {"mesh": 1, "key": "mat"})
    monkeypatch.setattr(nativemodel, "claim", lambda *a: nativemodel.PENDING)
    assert gate._model(3, _part(), {"mesh": 1, "key": "mat"}) is None and gate.m_models == {}  # waits, nothing compiled
    group = object()
    monkeypatch.setattr(nativemodel, "claim", lambda *a: group)
    assert gate._model(3, _part(), {"mesh": 1, "key": "mat"}) is group and gate.m_models == {key: group}
