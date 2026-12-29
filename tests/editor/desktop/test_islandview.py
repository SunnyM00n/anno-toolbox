"""The island view in two layers: ``islandview``'s base view (session, renderer, camera, frame, coordinates) and
``desktopview``'s tools on top. The views that only show an island build on the first and load no tool."""

import os
import subprocess
import sys
from pathlib import Path

from tests.islandkit.islandkitfakes import edit_island as island

from annotoolbox.editor.desktop import desktopgizmo, desktopoverlays, desktoprhiview, desktopview
from annotoolbox.islandkit.editsession import CEditSession
from annotoolbox.islandkit.widgets import islandrhiview, islandview


def test_the_editing_views_are_the_base_view_with_the_tools_on_top():
    assert issubclass(desktopview.CIslandControls, islandview.CIslandViewBase)
    assert issubclass(desktopview.CIslandControls, desktopgizmo.CGizmoControls)
    assert issubclass(desktopview.CIslandControls, desktopoverlays.COverlayDraw)
    assert issubclass(desktoprhiview.CRhiIslandControls, islandrhiview.CRhiViewBase)
    assert issubclass(desktoprhiview.CRhiIslandControls, desktopview.CIslandControls)
    assert issubclass(islandrhiview.CReadOnlyIslandView3D, islandview.CIslandViewBase)
    assert not issubclass(islandrhiview.CReadOnlyIslandView3D, desktopview.CIslandControls)
    shared = {"load", "unload", "_frame", "to_view", "from_view", "ray", "ground_at", "project", "go_to", "focus_on"}
    assert shared <= set(vars(islandview.CIslandViewBase))
    assert not shared - {"load", "unload"} & set(vars(desktopview.CIslandControls))  # defined once, in the base


def test_the_tools_attach_to_an_editing_view_and_leave_with_the_island(qt):
    view = desktopview.CIslandView3D()
    for tool in ("m_brushes", "m_group", "m_placer", "m_gizmo", "m_tool", "m_allowed"):
        assert hasattr(view, tool), tool
    session = CEditSession(island())
    session.finish_loading()
    view.m_tool = "height"
    view.load(session)
    assert view.m_session is session and view.m_tool == "select"  # the tools start afresh with each island
    assert view.m_group.m_selection is not None  # the group tools are attached to the session
    marker = next(e for e in session.m_entries if e.marker == "Herd")
    view.select(marker)
    assert view.m_selected is marker and view.to_view(marker.position)[0] == session.m_size_tiles - marker.position[0]
    view.unload()
    assert view.m_session is None and view.m_selected is None and view.m_group.m_selection is None
    view.deleteLater()


def test_a_view_that_only_shows_an_island_has_no_tool_and_loads_none(qt):
    view = islandrhiview.CReadOnlyIslandView3D(None, "d3d12")
    assert not any(hasattr(view, name) for name in ("m_tool", "m_group", "m_placer", "m_gizmo", "m_brushes"))
    session = CEditSession(island())
    session.finish_loading()
    view.load(session)
    assert view.m_session is session and view.overlays() == [] and view.m_camera.m_distance_m > 0
    view.unload()
    assert view.m_session is None
    view.deleteLater()


def test_the_base_view_imports_none_of_the_tools_code():
    tools = "desktopview desktoprhiview desktopgizmo desktopbrush desktopgroup desktopoverlays desktopplace workbench"
    code = (
        "import sys\n"
        "import annotoolbox.islandkit.widgets.islandrhiview\n"
        f"loaded = [m for m in {tools.split()!r} if 'annotoolbox.editor.desktop.' + m in sys.modules]\n"
        "assert not loaded, loaded\n"
    )
    src = str(Path(__file__).resolve().parents[3] / "src")
    ran = subprocess.run(
        [sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": src}, capture_output=True, text=True
    )
    assert ran.returncode == 0, ran.stderr
