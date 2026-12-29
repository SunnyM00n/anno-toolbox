"""Which of the island editor's toggle actions are on, without a window: the tools, gizmo modes, layers and view
switches follow the open island's view. ``desktop.workbench.CMainWindow.sync`` checks the actions by what this returns."""

from __future__ import annotations

from .modes import palette_action


def gizmo_action(gizmo) -> str:
    """The tool-options button of the view's gizmo mode."""
    if gizmo.m_mode == "rotate":
        return "gizmo_tilt" if gizmo.m_can_tilt else "gizmo_turn"
    return "gizmo_scale" if gizmo.m_mode == "scale" else "gizmo_move"


def checked_states(ids, doc, view, tool_id: str | None) -> dict[str, bool]:
    """The checked state of each of the toggle actions among ``ids`` (palette, tool variant, gizmo, layer and performance
    switches); ``tool_id``: the variant action of the view's tool. Without an island (``doc`` None) the layers and
    switches read as on."""
    out: dict[str, bool] = {}
    for id in ids:
        if id.startswith("pick_"):
            out[id] = doc is not None and id == palette_action(view.m_tool)
        elif id.startswith("tool_"):
            out[id] = id == tool_id
        elif id.startswith("gizmo_"):
            out[id] = doc is not None and id == gizmo_action(view.m_gizmo)
        elif id.startswith("layer_"):
            out[id] = not doc or view.m_opts.layers.get(id[6:], True)
        elif id.startswith("perf_"):
            out[id] = not doc or getattr(view.m_opts, id[5:], True)
    return out
