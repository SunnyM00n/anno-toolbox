"""The own-shader passes' base: a frame's groups are looked up once while the groups and their models stand, and a cloth
group's draws follow its vertices only when those, the place or the draws changed."""

from types import SimpleNamespace as N

import numpy as np
import pytest

from annotoolbox.viewer import ownpass
from annotoolbox.viewer.ownpass import COwnPass


class FakePass(COwnPass):
    """A pass whose models are the test's: ``asked`` records the groups it was asked a model for."""

    def __init__(self, models: dict) -> None:
        self.m_models, self.m_waiting = models, 0
        self.m_renderer = N(m_scene=N(m_parts=[]), m_ctx=N())
        self.asked: list[tuple] = []
        self.logo: object = False

    def _model(self, k, part, item):
        self.asked.append(self._key(k, item))
        return self.m_models.get(self._key(k, item))

    def _logo(self):
        return self.logo


def group(pass_: FakePass, node: str, model, *, is_cloth: bool = False):
    """A part with one item, its model (or the error) entered under its key; (part, item, place)."""
    part = N(node=node, banner=None, cloth=object() if is_cloth else None)
    item = {"key": node, "mesh": 0, "cloth_version": 0}
    pass_.m_renderer.m_scene.m_parts.append(part)
    if model is not None:
        pass_.m_models[(len(pass_.m_renderer.m_scene.m_parts) - 1, 0, node)] = model
    return part, item, np.identity(4)


def test_the_sorting_is_kept_while_the_groups_and_their_models_stand():
    base = FakePass({})
    good, bad = N(), ValueError("not drawn by the game's shaders")
    drawn = [group(base, "a", good), group(base, "b", bad)]
    ready, rest, waiting = base._split(drawn)
    assert [r[4] for r in ready] == [good] and [r[0] for r in rest] == [drawn[1][0]] and waiting == 0
    assert len(base.asked) == 2
    moved = [(part, item, np.identity(4) * 2.0) for part, item, _place in drawn]  # a new pose: only the places differ
    ready, rest, _waiting = base._split(moved)
    assert len(base.asked) == 2 and ready[0][3][0, 0] == 2.0 and rest[0][2][0, 0] == 2.0
    rest.append("a pass appends to what it gets")
    assert len(base._split(moved)[1]) == 1  # the kept sorting is not the pass's to change
    base.m_models[(1, 0, "b")] = N()  # a group that fell back or was built again: sorted again
    ready, rest, _waiting = base._split(moved)
    assert len(base.asked) == 4 and len(ready) == 2 and not rest
    ready, rest, _waiting = base._split(moved[:1])  # another group list
    assert len(base.asked) == 5 and len(ready) == 1


def test_a_group_that_still_compiles_is_asked_again_each_frame():
    base = FakePass({})
    drawn = [group(base, "a", N()), group(base, "b", None)]
    assert base._split(drawn)[2] == 1 and base.m_waiting == 1
    assert base._split(drawn)[2] == 1 and len(base.asked) == 4
    base.m_models[(1, 0, "b")] = N()
    assert base._split(drawn)[2] == 0 and base.m_waiting == 0
    assert len(base.asked) == 6
    base._split(drawn)
    assert len(base.asked) == 6  # done: kept


def test_a_groups_that_are_no_model_stay_with_our_look():
    base = FakePass({})
    banner = group(base, "flag", None)
    banner[0].banner = object()
    stray = (N(node="x", banner=None, cloth=None), {"key": "x", "mesh": 0}, np.identity(4))  # not in the scene
    ready, rest, waiting = base._split([banner, stray])
    assert not ready and len(rest) == 2 and waiting == 0 and not base.asked
    assert len(base._split([banner, stray])[1]) == 2


def test_a_cloths_draws_follow_its_vertices_only_when_they_changed(monkeypatch):
    followed = []
    monkeypatch.setattr(ownpass.clothmesh, "follow", lambda item, piece, *rest: followed.append(piece))
    base = FakePass({})
    model = N(m_shadow=N())
    cloth = group(base, "cloth", model, is_cloth=True)
    part, item, place = cloth
    base._split([cloth])
    assert len(followed) == 2  # the model and its caster
    base._split([cloth])
    assert len(followed) == 2  # the same vertices, place and draws: nothing to do
    item["cloth_version"] = 1
    base._split([cloth])
    assert len(followed) == 4
    base._split([(part, item, np.identity(4) * 3.0)])  # the part moved
    assert len(followed) == 6
    model.m_shadow = N()  # a draw made anew
    base._split([(part, item, np.identity(4) * 3.0)])
    assert len(followed) == 8
    base.logo = None  # the player logo still reads: the cloth waits
    base.m_sorted = None
    assert base._split([cloth])[2] == 1 and len(followed) == 8


def test_a_scene_released_forgets_the_sorting():
    base = FakePass({})
    base.m_cubes = {}
    base.m_renderer.m_ctx = N(later=lambda cube: None)
    base._split([group(base, "a", N(release=lambda: None))])
    assert base.m_sorted is not None
    base.release_scene()
    assert base.m_sorted is None


def test_the_sorting_record_holds_only_the_same_groups():
    part, item = N(), {}
    kept = ownpass._SSorted(((part, item),), (("k", "model", False),), 0, False)
    assert kept.holds([(part, item, None)], {"k": "model"})
    assert not kept.holds([(part, item, None)], {"k": "other"})
    assert not kept.holds([(part, {}, None)], {"k": "model"})
    assert not kept.holds([], {"k": "model"})


@pytest.mark.parametrize("same", [True, False])
def test_the_same_objects_in_the_same_order(same):
    a, b = N(), N()
    assert ownpass._same((a, b), (a, b if same else N())) is same
    assert not ownpass._same((a,), (a, b))
