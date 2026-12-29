"""The view's frame passes (``islandkit.view.desktopframe``): what is kept from one frame to the next."""

from types import SimpleNamespace

import numpy as np
from tests.islandkit.islandkitfakes import edit_island

from annotoolbox.islandkit.editsession import CEditSession
from annotoolbox.islandkit.view.desktopframe import CFramePasses


def _view_of_a_session() -> tuple[SimpleNamespace, bytes]:
    session = CEditSession(edit_island())
    session.finish_loading()
    width = session.m_width_samples
    game = np.full((width, width), 3.0, "<f4").tobytes()
    return SimpleNamespace(_m_game_heights=None, m_session=session), game


def _sync(view, game: bytes, *, heights_edited: bool, game_terrain: bool = True):
    """One frame's ``_sync_scene`` of ``view`` with the game's heights file ``game`` loaded."""
    change = SimpleNamespace(heights=view.m_session.m_heights if heights_edited else None)
    view._take_pending = lambda: change
    view.m_editor, view.m_loader = SimpleNamespace(game_heights=None), SimpleNamespace(get=lambda key, read: game)
    view._m_is_shown_game_terrain, view._m_ground_version = False, 0
    view._update_terrain = view._sync_batches = view._sync_ground = lambda *args: None
    view._game_heights_of = lambda got: CFramePasses._game_heights_of(view, got)
    return CFramePasses._sync_scene(view, SimpleNamespace(game_terrain=game_terrain))


def test_the_games_heights_with_the_edits_are_kept_until_an_edit_or_a_new_file():
    view, game = _view_of_a_session()
    first = _sync(view, game, heights_edited=False)
    assert first.shape == view.m_session.m_heights.shape
    assert _sync(view, game, heights_edited=False) is first  # a still frame: not added up again
    view.m_session.m_heights[2, 2] += 1.5  # an edit of the heights announces itself in the frame's change
    edited = _sync(view, game, heights_edited=True)
    assert edited is not first and edited[2, 2] == first[2, 2] + 1.5
    other = bytes(bytearray(game))  # the game's file read again: another object
    assert _sync(view, other, heights_edited=False) is not edited


def test_an_edit_of_the_heights_while_the_game_terrain_is_off_is_in_its_heights_when_it_is_on_again():
    view, game = _view_of_a_session()
    first = _sync(view, game, heights_edited=False)
    view.m_session.m_heights[2, 2] += 1.5
    assert _sync(view, game, heights_edited=True, game_terrain=False) is None
    again = _sync(view, game, heights_edited=False)
    assert again[2, 2] == first[2, 2] + 1.5


def test_a_laying_of_the_decals_begun_before_the_games_decals_draw_is_given_up(monkeypatch):
    """The view's own decals are laid over several frames; once the game's decal shader draws them the view stops
    laying, so ``busy`` does not wait for a laying no frame goes on with (a parallel test run waited 800 s)."""
    from annotoolbox.islandkit.view import desktopdecals

    monkeypatch.setattr(desktopdecals, "DECAL_BUDGET", -1.0)  # every frame's share of the laying is used up at once
    layer = desktopdecals.CDecalLayer(SimpleNamespace(buffer=lambda data: object()))
    decal = {"kind": "Terrain", "on_streets": False, "diffuse": "", "normal": "", "color": (1.0, 1.0, 1.0), "opacity": 1.0,
             "extents": (1.0, 1.0), "matrix": np.identity(4)}  # fmt: skip
    batch = SimpleNamespace(m_count=1, m_parts=["part"], m_mats=np.array([np.identity(4)] * 3), m_key=("objects", "a.cfg"),
                            m_version=1)  # fmt: skip
    session = SimpleNamespace(m_heights=np.zeros((3, 3)), m_step_tiles=1.0, m_width_samples=3)
    view = SimpleNamespace(m_library=SimpleNamespace(decals=lambda cfg: [decal]), _all_batches=lambda: [batch],
                           _street_cells=lambda: [], _layer_on=lambda b, opts: True, _m_ground_version=0,
                           m_decals=layer, m_prog={"model": 0}, m_session=session, m_did_draw_game_decals=False)  # fmt: skip
    frame = SimpleNamespace(game_heights=None)
    CFramePasses._lay_decals(view, frame, None)
    assert layer.is_laying()  # three objects: more frames to come
    view.m_did_draw_game_decals = True  # the game's decals compiled: the view's own are neither laid nor drawn
    CFramePasses._lay_decals(view, frame, None)
    assert not layer.is_laying()


class FakeResource:
    """A device resource that counts its releases."""

    def __init__(self) -> None:
        self.released = 0

    def release(self) -> None:
        self.released += 1


def test_a_renderer_lets_go_of_what_it_made_on_the_device_once_each():
    """Its programs kept their pipelines and resource sets on the view's device, island after island (20 pipelines and
    some 100 resource sets each), and the batches' buffers waited for the garbage collector."""
    shared, mesh_buffer, texture = FakeResource(), FakeResource(), FakeResource()
    batch, ghost = SimpleNamespace(m_inst=FakeResource(), released=0), SimpleNamespace(m_inst=None, released=0)
    for each in (batch, ghost):
        each.release_draws = lambda each=each: setattr(each, "released", each.released + 1)
    programs = [FakeResource(), FakeResource()]
    view = SimpleNamespace(
        m_batches={("objects", "a"): batch}, m_ghost=ghost,
        m_meshes={"a": {0: (shared, shared, 1), 1: (shared, mesh_buffer, 2)}},
        m_textures={"d:x": texture, "missing": texture, "n:y": None}, m_prog=dict(zip("ab", programs, strict=True)),
    )  # fmt: skip
    CFramePasses.release_device(view)
    assert batch.released == ghost.released == 1 and batch.m_inst.released == 1
    assert shared.released == mesh_buffer.released == 1  # shared by two meshes: once
    assert texture.released == 1  # shared by two keys: once
    assert [program.released for program in programs] == [1, 1]
    assert view.m_batches == {} and view.m_ghost is None and view.m_meshes == {} and view.m_textures == {}


def test_a_renderer_lets_go_of_its_cell_table_and_dots_so_a_holder_left_keeps_no_island():
    """The cell table's key holds every batch with its cells, the dots' rows every matrix: a closure or a traceback
    that kept the renderer alive kept Egypt's 426 batches with it (performance 6.14)."""
    dots = FakeResource()
    view = SimpleNamespace(m_batches={}, m_ghost=None, m_meshes={}, m_textures={}, m_prog={}, _m_dots=dots,
                           _m_table=(("key",), object(), {1: 0}), _m_frame_codes={"model": (1, 2, 3)},
                           _m_dot_rows={("objects", "a"): (object(), object())})  # fmt: skip
    CFramePasses.release_device(view)
    assert view._m_table is None and view._m_frame_codes == {} and view._m_dot_rows == {}
    assert view._m_dots is None and dots.released == 1


def test_a_renderer_also_lets_go_of_its_terrain_targets_ground_dummies_and_water_once_each():
    """Past the batches and models, what it made at its start stayed on the device island after island: the terrain's
    buffers, the frame's, shadow and select targets, the ground's textures, the dummies, the sky and final arrays and the
    water's meshes. One shared by two names (a texture used as two dummies) goes once; a plain value in the ground's
    record is not a resource."""
    names = ("m_terrain_vbo", "m_terrain_ibo", "m_terrain_vao", "_m_weights_tex", "_m_dummy", "_m_dummy_array",
             "_m_dummy_u", "_m_dummy_3d", "_m_dummy_shadow")  # fmt: skip
    made = {name: FakeResource() for name in names}
    shadow, pick = (FakeResource(), FakeResource()), (FakeResource(), FakeResource())
    targets = {"size": (8, 8), "samples": 1, **{name: FakeResource() for name in ("color", "depth", "msaa")}}
    ground = {"ids": (1, 2), "size": 4, "diffuse": FakeResource(), "alpha2070": None}
    fullscreen = {"sky": FakeResource(), "final": FakeResource()}
    sea, bed, inner = FakeResource(), FakeResource(), (FakeResource(), FakeResource())
    water = {"sea": sea, "bed": bed, "inner": [("river", *inner)], "vaos": {1: inner[0], 2: FakeResource()}}
    view = SimpleNamespace(m_batches={}, m_ghost=None, m_meshes={}, m_textures={}, m_prog={}, **made, _m_shadow=shadow,
                           _m_pick=pick, m_targets=targets, m_ground=ground, m_fullscreen=fullscreen,
                           _m_water_meshes=water)  # fmt: skip
    view._m_dummy_3d = view._m_dummy  # shared by two names
    CFramePasses.release_device(view)
    resources = [*(v for k, v in made.items() if k != "_m_dummy_3d"), *shadow, *pick, *(v for k, v in targets.items() if k not in ("size", "samples")),
                 ground["diffuse"], *fullscreen.values(), sea, bed, *inner, water["vaos"][2]]  # fmt: skip
    assert all(resource.released == 1 for resource in resources), [r.released for r in resources]
