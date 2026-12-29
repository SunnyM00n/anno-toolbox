"""What the island editor's properties panel decides (editor/propedits.py) and the view's maths (islandkit/view/viewmath.py),
without a window: the water panel, an edited field as one change, the brush ring and the pick through a crown."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from annotoolbox.editor import propedits
from annotoolbox.islandkit.view import viewmath


def fake_tr(key, **values):
    return key + "".join(f" {k}={v}" for k, v in values.items())


class _Session:
    def __init__(self) -> None:
        self.m_water_net = {"rivers": [{}]}
        self.m_size_tiles = 100
        self.m_path = SimpleNamespace(
            coast=lambda name: {"points": [0, 1, 2]}, shapes=lambda kind: {"a": {"points": [0, 1]}}
        )
        self.calls: list[tuple] = []
        self.levels = {"L": 5.0}
        self.rivers = [{"points": [(0, 1.5), (1, 2.5)], "widths": [3.0, 4.0]}]

    def lake_level(self, name):
        return self.levels[name]

    def lake_outline(self, name):
        return [0, 1, 2, 3]

    def river(self, index):
        return self.rivers[index]

    def water_snapshot(self):
        return "snap"

    def set_lake_level(self, name, value):
        self.calls.append(("lake", name, value))

    def set_river_width(self, river, point, value):
        self.calls.append(("width", river, point, value))

    def end_water(self, before, label):
        self.calls.append(("end", before))

    def transform(self, entry, label, **kwargs):
        self.calls.append(("transform", kwargs))

    def height_at(self, x, z):
        return 2.0


def _entry(**kwargs):
    base = {
        "position": [1.0, 2.0, 3.0],
        "rotation": [0.0, 0.0, 0.0, 1.0],
        "scale": 1.5,
        "is_alive": True,
        "kind": "model",
    }
    return SimpleNamespace(**(base | kwargs))


def test_nothing_selected_says_what_to_click_or_that_the_island_has_no_water(monkeypatch):
    monkeypatch.setattr(propedits, "tr", fake_tr)
    session = _Session()
    assert propedits.water_panel(session, None) == propedits.SWaterPanel("islands.click_river_coast_point_lake")
    session.m_water_net = None
    assert propedits.water_panel(session, None).title == "islands.island_no_river_network_water"


def test_a_lake_shows_its_level_a_river_point_its_width_and_the_rest_no_fields(monkeypatch):
    monkeypatch.setattr(propedits, "tr", fake_tr)
    session = _Session()
    lake = propedits.water_panel(session, {"lake": "L"})
    assert (lake.visible, lake.values) == (("level",), {"level": 5.0})
    river = propedits.water_panel(session, {"river": 0, "point": 1})
    assert (river.visible, river.values) == (("width",), {"width": 4.0}) and "level=2.50" in river.title
    for water in ({"outline": "L", "point": 0}, {"coast": "c", "point": 2}, {"shape": "camera", "k": "a", "point": 0}):
        panel = propedits.water_panel(session, water)
        assert panel.visible == () and panel.values == {} and panel.title
    assert "n=3" in propedits.water_panel(session, {"coast": "c", "point": 2}).title


def test_a_point_an_undo_took_away_falls_back_to_the_empty_panel(monkeypatch):
    monkeypatch.setattr(propedits, "tr", fake_tr)
    session = _Session()
    assert propedits.water_panel(session, {"river": 0, "point": 9}).title == "islands.click_river_coast_point_lake"
    assert propedits.water_panel(session, {"river": 4, "point": 0}).visible == ()


def test_an_edited_water_field_is_one_change_and_an_unchanged_or_foreign_one_is_none():
    session = _Session()
    assert propedits.edit_water(session, "level", 7.0, {"lake": "L"}, lambda now: False) is True
    assert session.calls == [("lake", "L", 7.0), ("end", "snap")] or session.calls[0] == ("lake", "L", 7.0)
    session.calls.clear()
    assert propedits.edit_water(session, "width", 9.0, {"river": 0, "point": 1}, lambda now: now == 4.0) is False
    assert propedits.edit_water(session, "width", 9.0, {"river": 0, "point": 0}, lambda now: now == 4.0) is True
    assert session.calls[0] == ("width", 0, 0, 9.0)
    session.calls.clear()
    assert propedits.edit_water(session, "level", 1.0, {"river": 0, "point": 0}, lambda now: False) is False
    assert propedits.edit_water(session, "level", 1.0, None, lambda now: False) is False
    assert session.calls == []


def test_an_object_field_changes_only_what_it_names_and_keeps_the_other_values_exact():
    session = _Session()
    entry = _entry(position=[1.0000001, 2.0, 3.0])
    assert propedits.edit_entry(session, entry, "y", 5.0, lambda now: False) is True
    assert session.calls[-1] == ("transform", {"position": [1.0000001, 5.0, 3.0]})
    assert propedits.edit_entry(session, entry, "s", 2.0, lambda now: False) is True
    assert session.calls[-1] == ("transform", {"scale": 2.0})
    assert propedits.edit_entry(session, entry, "yaw", 90.0, lambda now: False) is True
    assert list(session.calls[-1][1]) == ["rotation"]
    session.calls.clear()
    assert propedits.edit_entry(session, entry, "x", 1.0, lambda now: True) is False  # a field only left
    assert propedits.edit_entry(session, entry, "sx", 1.0, lambda now: False) is False  # one scale: no per-axis field
    assert propedits.edit_entry(session, _entry(kind="tree"), "x", 9.0, lambda now: False) is False
    assert propedits.edit_entry(session, _entry(is_alive=False), "x", 9.0, lambda now: False) is False
    assert propedits.edit_entry(session, None, "x", 9.0, lambda now: False) is False
    assert session.calls == []
    stretched = _entry(scale=[1.0, 2.0, 3.0])
    assert propedits.edit_entry(session, stretched, "sy", 4.0, lambda now: False) is True
    assert session.calls[-1] == ("transform", {"scale": [1.0, 4.0, 3.0]})


def test_the_brush_ring_is_a_closed_loop_of_segments_lifted_over_the_ground():
    ring = viewmath.brush_ring(_Session(), (10.0, 0.0, 20.0), 4.0, (1, 0, 0, 1))
    assert ring.shape == (viewmath.RING_SEGMENTS * 2, 7) and ring.dtype == np.float32
    assert np.allclose(ring[:, 1], 2.0 + viewmath.RING_LIFT)
    assert np.allclose(np.hypot(ring[:, 0] - 10.0, ring[:, 2] - 20.0), 4.0, atol=1e-4)
    assert np.allclose(ring[0, :3], ring[-1, :3], atol=1e-4) and tuple(ring[0, 3:]) == (1, 0, 0, 1)


def _tree(position, shown=True, layer="a", template="Tree"):
    return SimpleNamespace(base={"template": template}, shown=shown, layer=layer, position=position)


def test_a_ray_hits_the_nearest_crown_that_is_nearer_than_the_picture_hit():
    origin, direction = np.zeros(3), np.array([0.0, 0.0, 1.0])
    near, far = _tree([0, -1, 10]), _tree([0, -1, 30])
    args = {"to_view": lambda p: np.array(p, float), "radius_of": lambda e: 4.0, "layers": {}, "is_gpu_pick": False}
    # the crown sphere sits over the position and has half the radius: the ray along z passes inside it
    assert viewmath.crown_pick([far, near], origin, direction, None, np.inf, **args) is near
    assert viewmath.crown_pick([far, near], origin, direction, "picture", 5.0, **args) == "picture"
    assert viewmath.crown_pick([far], origin, direction, "picture", 50.0, **args) is far


def test_a_hidden_or_switched_off_entry_and_with_a_picture_a_non_tree_is_skipped():
    origin, direction = np.zeros(3), np.array([0.0, 0.0, 1.0])
    args = {"to_view": lambda p: np.array(p, float), "radius_of": lambda e: 4.0}
    hidden, off, model = (
        _tree([0, -1, 10], shown=False),
        _tree([0, -1, 10], layer="b"),
        _tree([0, -1, 10], template="X"),
    )
    assert viewmath.crown_pick([hidden], origin, direction, None, np.inf, layers={}, is_gpu_pick=False, **args) is None
    assert (
        viewmath.crown_pick([off], origin, direction, None, np.inf, layers={"b": False}, is_gpu_pick=False, **args)
        is None
    )
    assert viewmath.crown_pick([model], origin, direction, None, np.inf, layers={}, is_gpu_pick=False, **args) is model
    assert viewmath.crown_pick([model], origin, direction, None, np.inf, layers={}, is_gpu_pick=True, **args) is None
