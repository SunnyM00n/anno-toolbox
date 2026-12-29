"""When the game look reuses its kept opaque frame (``render.island.desktopgamestill.reuse_of``)."""

from types import SimpleNamespace

import numpy as np

from annotoolbox.render import gamestill
from annotoolbox.render.island import desktopgamestill


def _island(is_sky_running: bool) -> SimpleNamespace:
    sky = SimpleNamespace(is_running=is_sky_running)
    return SimpleNamespace(m_frame=SimpleNamespace(m_still=gamestill.CStill()), m_pages=None, _m_unbaked=False,
                           _m_is_late=False, m_edits=0, m_native_shading=SimpleNamespace(m_sky=sky))  # fmt: skip


def _decisions(island, count: int) -> list:
    view_frame = SimpleNamespace(view=np.identity(4), view_proj=np.identity(4), lt={"sunDir": (0.0, 1.0, 0.0)})
    options = SimpleNamespace(still_frame=True)
    return [
        desktopgamestill.reuse_of(island, view_frame, (8, 8), options, [], [], None, True, False) for _ in range(count)
    ]


def test_a_standing_view_keeps_its_frame_once_it_was_drawn_in_full():
    assert _decisions(_island(False), 4) == [None, False, True, True]


def test_a_new_object_at_a_freed_objects_address_is_not_taken_for_it():
    """The key holds ``id``s: the still keeps the objects, so a freed model's address is never reused while it stands."""
    import gc
    import weakref

    class Model:
        pass

    island, first = _island(False), Model()
    view_frame = SimpleNamespace(view=np.identity(4), view_proj=np.identity(4), lt={})
    options, watch = SimpleNamespace(still_frame=True), weakref.ref(first)
    args = ((8, 8), options)
    desktopgamestill.reuse_of(island, view_frame, *args, [first], [], None, True, False)
    del first
    gc.collect()
    assert watch() is not None  # held by the still
    second = Model()
    assert id(second) != id(watch())
    assert desktopgamestill.reuse_of(island, view_frame, *args, [second], [], None, True, False) is None


def test_the_nodes_kept_for_a_frame_hold_the_terrain_their_key_names_by_id():
    """A replaced terrain must not get a freed one's address (and so its nodes): the kept entry holds the objects."""
    import gc
    import weakref

    class Terrain:
        def __init__(self):
            self.m_source = object()

        def nodes(self, eye, visible):
            return ["nodes"]

    island = _island(False)
    island.m_terrain, island.m_nodes = Terrain(), None
    island._visible = lambda planes: []
    watch = weakref.ref(island.m_terrain)
    view_frame = SimpleNamespace(view_proj=np.identity(4), planes=None)
    desktopgamestill.nodes_of(island, view_frame, (0, 0), SimpleNamespace(still_frame=True))
    island.m_terrain = Terrain()
    gc.collect()
    assert watch() is not None and island.m_nodes[2] is watch()


def test_the_frame_is_drawn_in_full_while_the_skys_chain_runs_over_frames():
    """A kept frame dispatches no shading, so the sky's chain took a step only when the kept frame was drawn anew
    (once a second): its steps came a second apart, and the frame kept showed the sky half made."""
    assert _decisions(_island(True), 4) == [None] * 4
    island = _island(False)
    island.m_native_shading = None  # the shading by the current path: no sky chain of the native backend
    assert _decisions(island, 3) == [None, False, True]


def test_the_scene_key_is_on_unless_zero_and_holds_what_the_depth_is_made_of(monkeypatch):
    monkeypatch.delenv(desktopgamestill.SCENE_KEY_ENV, raising=False)
    island, node, objects = _island(False), object(), object()
    monkeypatch.setenv(desktopgamestill.SCENE_KEY_ENV, "0")
    assert desktopgamestill.scene_of(island, [node], [], objects, 1.0) is None
    monkeypatch.delenv(desktopgamestill.SCENE_KEY_ENV)
    key = desktopgamestill.scene_of(island, [node], [], objects, 1.0)
    assert key == desktopgamestill.scene_of(island, [node], [], objects, 1.0)  # a new list of the same nodes
    for changed in (desktopgamestill.scene_of(island, [object()], [], objects, 1.0),
                    desktopgamestill.scene_of(island, [node], [], object(), 1.0),
                    desktopgamestill.scene_of(island, [node], [], objects, 2.0)):  # fmt: skip
        assert changed != key
    island.m_edits += 1
    assert desktopgamestill.scene_of(island, [node], [], objects, 1.0) != key


def test_the_scene_key_compares_two_frames_of_objects_without_comparing_their_arrays():
    """``SDrawn`` and the clusters it holds carry numpy arrays: a key that compared them by value raised on two empty
    frames. The frames are the same only when they are one object (the key holds it)."""
    from annotoolbox.render.island import desktopgameobjects

    island = _island(False)
    first, second = desktopgameobjects.SDrawn(), desktopgameobjects.SDrawn()
    key = desktopgamestill.scene_of(island, [], [], first, 1.0)
    assert key == desktopgamestill.scene_of(island, [], [], first, 1.0)
    assert key != desktopgamestill.scene_of(island, [], [], second, 1.0)
    assert desktopgameobjects.SDrawn().clusters != desktopgameobjects.SDrawn().clusters
