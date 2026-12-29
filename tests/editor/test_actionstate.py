"""Which toggle actions of the island editor are on (editor/actionstate.py), without a window."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.editor import actionstate


def _view(mode="move", can_tilt=False, layers=None, **opts):
    return SimpleNamespace(
        m_gizmo=SimpleNamespace(m_mode=mode, m_can_tilt=can_tilt),
        m_opts=SimpleNamespace(layers=layers or {}, **opts),
    )


def test_the_gizmo_mode_names_its_ribbon_button():
    assert actionstate.gizmo_action(SimpleNamespace(m_mode="rotate", m_can_tilt=True)) == "gizmo_tilt"
    assert actionstate.gizmo_action(SimpleNamespace(m_mode="rotate", m_can_tilt=False)) == "gizmo_turn"
    assert actionstate.gizmo_action(SimpleNamespace(m_mode="scale", m_can_tilt=False)) == "gizmo_scale"
    assert actionstate.gizmo_action(SimpleNamespace(m_mode="move", m_can_tilt=False)) == "gizmo_move"


def test_an_open_island_checks_its_tool_gizmo_layers_and_switches():
    view = _view(mode="scale", layers={"trees": False}, shadows=False)
    ids = [
        "tool_a",
        "tool_b",
        "gizmo_scale",
        "gizmo_move",
        "layer_trees",
        "layer_rocks",
        "perf_shadows",
        "perf_fog",
        "other",
    ]
    view.m_opts.fog = True
    got = actionstate.checked_states(ids, object(), view, "tool_b")
    assert got == {
        "tool_a": False,
        "tool_b": True,
        "gizmo_scale": True,
        "gizmo_move": False,
        "layer_trees": False,
        "layer_rocks": True,
        "perf_shadows": False,
        "perf_fog": True,
    }


def test_without_an_island_no_tool_or_gizmo_is_on_and_the_layers_and_switches_read_as_on():
    got = actionstate.checked_states(["tool_a", "gizmo_move", "layer_x", "perf_y"], None, None, None)
    assert got == {"tool_a": False, "gizmo_move": False, "layer_x": True, "perf_y": True}
