"""The viewer's own sun shadow map: kept for the maps of its groups, and made late in the game's look."""

from types import SimpleNamespace as N

import numpy as np

from annotoolbox.modelkit.modelshadow import CModelShadow


class FakeShadowOwner(CModelShadow):
    """What the shadow mixin reads of its renderer."""

    def __init__(self, *, is_lazy: bool = False, decals: tuple = ()) -> None:
        self.m_textures: dict = {}
        self._m_lazy_maps = is_lazy
        self.m_scene = N(m_decals=list(decals))

    @staticmethod
    def _texture_key(path: str, is_srgb: bool) -> tuple:
        return path, is_srgb


def test_the_shadow_map_is_drawn_again_only_for_the_maps_of_its_groups():
    """The key held the count of every texture loaded, so a map no shadow caster uses redrew it."""
    r = FakeShadowOwner()

    def group(path: str):
        material = N(shader=0, diffuse=path)
        return N(node=path, cloth=None, material=lambda key: material), {"key": 0, "pose": None}, np.identity(4)

    drawn = [group("maps/a.dds")]
    before = r._shadow_key(drawn, np.identity(4))
    r.m_textures[r._texture_key("maps/elsewhere.dds", True)] = object()
    assert r._shadow_key(drawn, np.identity(4)) == before
    r.m_textures[r._texture_key("maps/a.dds", True)] = object()
    assert r._shadow_key(drawn, np.identity(4)) != before


def test_a_cloth_in_the_scene_draws_the_shadow_map_again_only_when_its_vertices_changed():
    r = FakeShadowOwner()
    material = N(shader=0, diffuse="maps/flag.dds")
    part = N(node="flag", cloth=object(), material=lambda key: material)
    item = {"key": 0, "pose": None}
    place = np.identity(4)
    before = r._shadow_key([(part, item, place)], np.identity(4))
    assert before is not None and r._shadow_key([(part, item, place.copy())], np.identity(4)) == before
    item["cloth_version"] = 1  # the simulation wrote new vertices
    assert r._shadow_key([(part, item, place)], np.identity(4)) != before


def test_our_shadow_map_waits_in_the_games_look_unless_our_ground_is_drawn_first():
    r = FakeShadowOwner(is_lazy=True)  # the game's pass draws this frame
    assert r._is_shadow_late(False) and not r._is_shadow_late(True)
    r._m_lazy_maps = False  # the plain look draws everything: the map first, as before
    assert not r._is_shadow_late(False)


def test_a_shadow_map_made_in_the_middle_of_a_frame_leaves_the_frames_target_in_use():
    r = FakeShadowOwner()
    calls, enabled = [], []
    r._shadow_pass = lambda drawn, light_values: calls.append("shadow") or "the map"
    r.m_ctx = N(viewport=None, DEPTH_TEST=7, enable=enabled.append)
    assert r._late_shadow([], {}, N(use=lambda: calls.append("target")), (64, 32)) == "the map"
    assert calls == ["shadow", "target"] and r.m_ctx.viewport == (0, 0, 64, 32) and enabled == [7]


def test_decals_in_the_scene_are_a_reason_for_the_map():
    assert not FakeShadowOwner()._has_decals()
    assert FakeShadowOwner(decals=(object(),))._has_decals()
    owner = FakeShadowOwner()
    owner.m_scene = None
    assert not owner._has_decals()
