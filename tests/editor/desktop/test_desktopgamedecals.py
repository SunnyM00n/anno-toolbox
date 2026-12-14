"""The game look's config decals (``editor.desktop.desktopgamedecals``): what a regroup keeps."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("PySide6")

from annotoolbox.editor.desktop import desktopgamedecals as decals


class FakeDraw:
    def __init__(self) -> None:
        self.m_is_released = False

    def release(self) -> None:
        self.m_is_released = True


class FakeLibrary:
    """The model library's side the decals read: configs resolved once ``resolve`` is called; every look counted."""

    def __init__(self) -> None:
        self.m_resolved: set[str] = set()
        self.m_looks = 0

    def request(self, cfgs) -> None:
        pass

    def parts(self, cfg: str):
        self.m_looks += 1
        return [{}] if cfg in self.m_resolved else None

    def decals(self, cfg: str) -> list:
        return []


def test_a_frame_with_the_same_resolved_batches_skips_the_placing(monkeypatch):
    """Each frame looked at every shown batch's configs twice and gathered the decal objects again (4 ms a frame on
    Egypt's quadrant, performance.md 6.10): with the same batches, all configs resolved and none waiting for its
    instances, a frame takes the looks as they stand."""
    batch = SimpleNamespace(m_count=1, m_parts=[{}], m_mats=np.identity(4)[None], m_key=("models", "a.cfg"),
                            m_version=1, m_is_dirty=False, m_entries=[])  # fmt: skip
    library = FakeLibrary()
    renderer = SimpleNamespace(m_batches={"a": batch}, m_library=library, m_editor=SimpleNamespace(m_files=None),
                               m_loader=SimpleNamespace(get=lambda job, make: None), _layer_on=lambda b, o: True)  # fmt: skip
    game = decals.CGameDecals(SimpleNamespace(m_renderer=renderer, m_source=object()))
    monkeypatch.setattr(decals.gamedecals, "decal_looks", lambda placed: {})
    game.frame(None, None)
    game.frame(None, None)
    assert library.m_looks == 4 and game.m_waiting == 1  # resolving: looked at every frame
    library.m_resolved.add("a.cfg")
    game.frame(None, None)
    looked = library.m_looks
    game.frame(None, None)
    assert library.m_looks == looked and game.m_waiting == 0 and game._m_key[1] == (False,)
    batch.m_is_dirty = True  # its rows changed, its instances not yet written
    game.frame(None, None)
    batch.m_is_dirty, batch.m_version = False, 2
    game.frame(None, None)
    assert library.m_looks == looked + 4 and game._m_key[0] == ((("models", "a.cfg"), 2),)
    game.frame(None, None)
    assert library.m_looks == looked + 4
    game.release()
    game.frame(None, None)
    assert library.m_looks == looked + 6


def test_a_regroup_keeps_the_looks_that_stayed_and_the_texture_arrays_of_those_that_changed():
    """Each cursor move of the Place tool, and each placement, made every decal look's draws and texture arrays again
    (performance.md 6, item 3): a look whose decals stayed keeps its draws, one whose decals changed its arrays."""
    place = np.identity(4)
    moved = place.copy()
    moved[0, 3] = 3.0
    shape = ((1.0, 1.0), (0.0, 0.0, 1.0, 1.0))
    island = SimpleNamespace(m_renderer=None)
    game = decals.CGameDecals(island)
    array = SimpleNamespace(destroy=lambda: None)
    for key in ("stays", "moves", "goes"):
        look = game.m_looks[key] = decals.CLook((decals.JOB, key), {}, {shape: [place]})
        look.m_draws, look.m_maps = [FakeDraw()], [array]
    stays, moves, goes = (game.m_looks[key] for key in ("stays", "moves", "goes"))
    kept_draw, moved_draw = stays.m_draws[0], moves.m_draws[0]
    game._regroup({"stays": {shape: [place.copy()]}, "moves": {shape: [moved]}})
    assert game.m_looks["stays"] is stays and stays.m_draws == [kept_draw] and not kept_draw.m_is_released
    assert (
        game.m_looks["moves"] is moves and moved_draw.m_is_released and moves.m_draws == [] and moves.m_maps == [array]
    )
    assert moves.m_shapes == {shape: [moved]} and "goes" not in game.m_looks and goes.m_maps == []
