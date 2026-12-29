"""The editor's desktop window and its 3D view without a game (``editor.desktop``): island lists, opening, closing, looks and jobs."""

import os

import pytest

pytest.importorskip("PySide6")

from tests.editor.editorfakes import desktop_window, open_fake_island, wait_for_open
from tests.islandkit.islandkitfakes import FakeEditor

from annotoolbox.editor import editorapp
from annotoolbox.editor.desktop import desktopislands, workbench
from annotoolbox.infra.i18n import tr
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import settingsdialog

PALETTE = [
    f"pick_{tool}"
    for tool in ("select", "place", "height", "paint", "forest", "spray", "water", "blocker", "active", "surf")
]


def test_the_window_lists_every_game_and_setup_only_without_a_workspace(qt, tmp_path):
    import shiboken6
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication

    settings = CSettings(anno117=str(tmp_path), anno2070=str(tmp_path), mods=str(tmp_path / "mods"), workspace="ws")
    path = tmp_path / "settings.json"
    settings.save(path)
    window = workbench.CMainWindow(editorapp.CApp(path))
    assert window.m_tabs.count() == 1 and window.m_tabs.tabText(0) == "Setup"  # a relative workspace: nothing works
    setup_page = window.m_tabs.widget(0)
    window.m_app.set_settings({"workspace": str(tmp_path / "ws")})
    window.reload()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not shiboken6.isValid(setup_page)  # the page that was taken out is deleted, not kept hidden
    names = [window.m_tabs.tabText(i) for i in range(window.m_tabs.count())]
    assert "Setup" not in names and len(names) > 1  # no games in tmp_path: each tab says what it lacks
    dialog = settingsdialog.CSettingsDialog(window.m_app.m_settings, window)
    assert set(dialog.values()) == {key for key, _ in settingsdialog.FOLDERS} | {
        "look", "backdrop", "acrylic", "theme", "language", "interface_size", "check_updates", "renderer", "hardware",
        "native_shaders", "d3d12_debug",
    }  # fmt: skip
    assert dialog.values()["anno117"] == str(tmp_path) and dialog.values()["theme"] == "system"
    window.close()


def test_reload_islands_reads_the_games_lists_off_the_window_thread(qt, tmp_path, monkeypatch):
    import threading

    from PySide6.QtWidgets import QApplication

    from annotoolbox.infra.i18n import tr

    settings = CSettings(anno117=str(tmp_path), mods=str(tmp_path / "mods"), workspace=str(tmp_path / "ws"))
    path = tmp_path / "settings.json"
    settings.save(path)
    window = workbench.CMainWindow(editorapp.CApp(path))
    names = [window.m_tabs.tabText(i) for i in range(window.m_tabs.count())]
    release, readers, real = threading.Event(), [], window.m_app.catalogue

    def slow():
        readers.append(threading.current_thread())
        assert release.wait(30)
        return real()

    monkeypatch.setattr(window.m_app, "catalogue", slow)
    reload_action = next(
        a for m in window.menuBar().actions() for a in m.menu().actions() if a.text() == tr("islands.reload_islands")
    )
    window.m_tabs.setCurrentIndex(1)
    reload_action.trigger()
    reload_action.trigger()  # asked for again while it reads: one refill, of the lists read last
    assert window.statusBar().currentMessage() == tr("islands.reading_island_lists")
    assert [window.m_tabs.tabText(i) for i in range(window.m_tabs.count())] == names  # the panel stays until it is read
    filled = []
    monkeypatch.setattr(window, "_fill_game_tabs", lambda *a, real=window._fill_game_tabs: (filled.append(1), real(*a)))
    release.set()
    window.m_background.join()
    QApplication.processEvents()
    assert len(readers) == 2 and threading.main_thread() not in readers and filled == [1]
    assert [
        window.m_tabs.tabText(i) for i in range(window.m_tabs.count())
    ] == names and window.m_tabs.currentIndex() == 1
    monkeypatch.setattr(window.m_app, "catalogue", lambda: (_ for _ in ()).throw(OSError("the folder is gone")))
    reload_action.trigger()
    window.m_background.join()
    QApplication.processEvents()
    assert "the folder is gone" in window.statusBar().currentMessage() and window.m_tabs.count() == len(names)
    window.close()


def test_an_island_list_filters_and_acts_on_the_full_path(qt):

    picked = []
    lst = desktopislands.CIslandList(["data/a/n_l01.isd", "data/b/s_m02.isd"], [("Open", picked.append)])
    lst.m_search.setText("s_m")
    assert lst.m_list.count() == 1 and lst.m_list.item(0).text() == "s_m02.isd"
    lst.m_list.setCurrentRow(0)
    lst._act(picked.append)
    assert picked == ["data/b/s_m02.isd"]


def test_the_terrain_is_mirrored_in_x_and_lit_from_above():
    import numpy as np

    from annotoolbox.render.island import desktopgeometry

    h = np.zeros((3, 3), "f4")
    h[:, 2] = 1.0  # rising towards the grid's last column, which the view puts at x = 0
    verts = desktopgeometry.terrain_vertices(h, 0.5)
    assert verts.shape == (9, 6)
    assert verts[0, 0] == 1.0 and verts[2, 0] == 0.0  # view x = size - x
    assert verts[0, 4] > 0.9 and verts[2, 3] > 0  # normals up, tilted away from the rise
    rows = desktopgeometry.terrain_vertices(h, 0.5, slice(1, 2))  # one row, for a brush stroke's update
    assert np.allclose(rows, verts[3:6])


def test_the_orbit_camera_turns_pans_zooms_and_casts_rays():
    import math

    import numpy as np

    from annotoolbox.render import camera

    cam = camera.COrbitCamera((10, 0, 10), 100)
    assert np.linalg.norm(cam.eye() - cam.m_target) == pytest.approx(100, rel=1e-4)
    cam.turn(0, 10_000)
    assert cam.m_pitch_rad <= math.radians(89) + 1e-6
    cam.zoom(1000)
    assert cam.m_distance_m >= cam.MIN_DISTANCE
    slow, fast = (camera.COrbitCamera((0, 0, 0), 100) for _ in range(2))
    fast.m_speed = 2.0
    slow.pan(10, 0), fast.pan(10, 0)
    assert np.linalg.norm(fast.m_target) == pytest.approx(2 * np.linalg.norm(slow.m_target))
    m = cam.matrix(1.5)
    assert m.shape == (4, 4) and np.isfinite(m).all()
    cam = camera.COrbitCamera((10, 0, 10), 50)
    o, d = cam.ray(400, 300, 800, 600)  # the middle of the screen looks at the pivot
    t = np.dot(cam.m_target - o, d)
    assert np.linalg.norm(o + t * d - cam.m_target) < 1e-3
    heights = np.zeros((41, 41), "f4")  # a flat 20-tile island at height 0
    hit = camera.ground_hit(heights, 0.5, o, d)
    assert hit is not None and abs(hit[1]) < 1e-3 and np.linalg.norm(hit[[0, 2]] - [10, 10]) < 0.05


def test_a_view_whose_frame_raised_says_so_after_a_single_frame(qt):
    from types import SimpleNamespace

    from PySide6.QtWidgets import QLabel

    from annotoolbox.editor.desktop.desktopview import CIslandControls

    view = SimpleNamespace(m_fps_label=QLabel(), m_failed="RuntimeError: no baker", _painted=True, _frame_times=[])
    CIslandControls._hud(view)  # one frame, no frame time yet: a static view that failed paints no second frame
    assert "no baker" in view.m_fps_label.text()


def test_lakes_are_triangulated_and_rivers_made_ribbons():
    from annotoolbox.render.island import desktopgeometry

    l_shape = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]
    tris = desktopgeometry.triangulate(l_shape)
    assert len(tris) == 4 and {i for t in tris for i in t} == set(range(6))
    verts, idx = desktopgeometry.ribbon([[0, 1, 0], [4, 1, 0]], [2, 2])
    assert verts.shape == (4, 3) and len(idx) == 6 and abs(verts[0, 2] - verts[1, 2]) == pytest.approx(2)


def test_the_rivers_stamp_is_cheap_and_follows_the_lines():
    from annotoolbox.render.island.desktopgeometry import river_lines

    river = {"kind": "River", "points": [object(), object()]}  # not serialisable: a stamp never walks the points
    island = {"splines": [river, {"kind": "Coast", "points": []}]}
    lines, stamp = river_lines(island)
    assert lines == [river] and river_lines(island)[1] == stamp
    island["splines"] = [river]  # the lines replaced (another island, an edit): another stamp
    assert river_lines(island)[1] != stamp and river_lines({})[0] == []


def test_the_game_terrain_look_carries_the_height_edits():
    """The Game terrain look draws the game's rebuilt surface of the saved island; a brush stroke must show on it as
    the build will put it there (the deltas are added before the height pages are generated)."""
    import numpy as np
    from tests.islandkit.islandkitfakes import edit_island as island

    from annotoolbox.islandkit.editsession import CEditSession
    from annotoolbox.islandkit.view.desktopframe import heights_with_edits

    s = CEditSession(island())
    game = s.m_base_heights + 0.05  # the game's near terrain differs from the heightmap by the pages' detail
    assert np.allclose(heights_with_edits(game, s), game)
    s.begin_height("raise", 2, 1.0, 8.0, 8.0)
    s.end_height()
    out = heights_with_edits(game, s)
    assert out[16, 16] == pytest.approx(game[16, 16] + s.m_edits["heights"]["8,8"], abs=1e-3)
    assert out[2, 2] == game[2, 2]  # untouched ground stays the game's


def test_the_renderer_draws_and_picks_offscreen():
    """A synthetic island drawn by the real renderer in a standalone OpenGL context (skipped without one)."""
    moderngl = pytest.importorskip("moderngl")
    try:
        ctx = moderngl.create_standalone_context(require=330)
    except Exception as exc:  # no OpenGL 3.3 driver here (a CI runner)
        pytest.skip(f"no OpenGL context: {exc}")
    import numpy as np
    from tests.islandkit.islandkitfakes import edit_island as island

    from annotoolbox.islandkit.editsession import CEditSession
    from annotoolbox.islandkit.view import desktoprender
    from annotoolbox.render import camera

    s = CEditSession(island())
    s.finish_loading()
    r = desktoprender.CRenderer(ctx, s, None)
    w, h = 320, 200
    fbo = ctx.framebuffer([ctx.renderbuffer((w, h), 4)], ctx.depth_renderbuffer((w, h)))
    marker = next(e for e in s.m_entries if e.marker == "Herd")
    cam = camera.COrbitCamera((s.m_size_tiles - marker.position[0], 1.5, marker.position[2]), 12)
    looks = (
        {},
        {"look2070": True},
        {"shadows": False, "game_light": True, "game_terrain": True},
        {"underwater": True, "caustics": True},
    )
    for look in looks:
        opts = desktoprender.SViewOptions(**look)
        r.render(fbo, (w, h), cam, opts, overlays=[
            ("lines", np.array([[0, 0, 0, 1, 0, 0, 1], [1, 1, 1, 1, 0, 0, 1]], "f4"))])  # fmt: skip
        img = np.frombuffer(fbo.read(components=3), np.uint8).reshape(h, w, 3)
        assert img.std() > 2  # ground, sea and sky, not one flat colour
    assert r.pick(cam, (w, h), w / 2, h / 2 - 20, desktoprender.SViewOptions()) is marker
    assert r.pick(cam, (w, h), 2, 2, desktoprender.SViewOptions()) is None  # the sky
    r.release()


def test_a_pin_grows_with_the_island_to_a_cap_and_keeps_its_normals():
    import math

    import numpy as np

    from annotoolbox.render.island import desktopgeometry as geometry

    assert geometry.pin_scale(16) == 1.0 and geometry.pin_scale(208) == 1.0  # small islands: the base size
    assert geometry.pin_scale(416) == pytest.approx(2.0)
    assert geometry.pin_scale(4096) == geometry.PIN_MAX_SCALE
    base, grown = geometry.pin_mesh()[0], geometry.pin_mesh(2.0)[0]
    np.testing.assert_allclose(grown[:, :3], base[:, :3] * 2)
    np.testing.assert_allclose(grown[:, 3:6], base[:, 3:6])  # the normals stay unit length
    height = float(base[:, 1].max())
    for size_tiles in (208, 320, 512, 800):  # the whole view's pin, 45 degrees, 1,000 px high: 12 to 14 px
        pixels = height * geometry.pin_scale(size_tiles) / (2 * 1.1 * size_tiles * math.tan(math.radians(22.5))) * 1000
        assert 12 < pixels < 14


def test_a_pin_is_drawn_at_its_own_size_whatever_its_objects_scale():
    """A decal's scale (0.2 to 4.4 in the islands) is its picture's, not its pin's; the decals keep it in ``m_mats``."""
    moderngl = pytest.importorskip("moderngl")
    try:
        ctx = moderngl.create_standalone_context(require=330)
    except Exception as exc:  # no OpenGL 3.3 driver here (a CI runner)
        pytest.skip(f"no OpenGL context: {exc}")
    import numpy as np
    from tests.islandkit.islandkitfakes import edit_island as island

    from annotoolbox.islandkit.editsession import CEditSession
    from annotoolbox.islandkit.view import desktoprender
    from annotoolbox.render import camera

    s = CEditSession(island())
    s.finish_loading()
    marker = next(e for e in s.m_entries if e.marker == "Herd")
    s.set_transform(marker, scale=5.0)
    r = desktoprender.CRenderer(ctx, s, None)
    fbo = ctx.framebuffer([ctx.renderbuffer((64, 64), 4)], ctx.depth_renderbuffer((64, 64)))
    r.render(fbo, (64, 64), camera.COrbitCamera((8, 1.5, 7), 12), desktoprender.SViewOptions())
    batch = r.m_batches[marker.batch]
    drawn = np.frombuffer(batch.m_inst.read(), "f4").reshape(-1, 4, 4)
    assert np.linalg.norm(drawn[0][0, :3]) == pytest.approx(1.0)  # the pin's own size
    assert np.linalg.norm(batch.m_mats[0][:3, 0]) == pytest.approx(5.0)  # where its decals lie keeps the scale
    r.release()


def test_a_117_island_opens_in_the_games_look_on_direct3d_12(qt):
    """The decision (2026-11-13): a 117 island opens in the game's own shaders where the view draws on
    Direct3D 12 (another device: the editor's look, without the look's message); other games' islands keep theirs."""
    from tests.islandkit.islandkitfakes import edit_island as island

    from annotoolbox.editor.desktop.desktopview import CIslandView3D
    from annotoolbox.islandkit.editsession import CEditSession

    view = CIslandView3D()
    sessions = {}
    for name, extra in (("117", {}), ("2070", {"mode": "2070"}), ("1800", {"game": "anno1800"})):
        sessions[name] = CEditSession(island(**extra))
        sessions[name].finish_loading()
    view.load(sessions["117"])
    assert not view.m_opts.native  # OpenGL
    view.m_backend = "d3d12"
    view.load(sessions["117"])
    assert view.m_opts.native and view.m_opts.game_terrain
    for name in ("2070", "1800"):
        view.load(sessions[name])
        assert not view.m_opts.native and not view.m_opts.game_terrain, name
    view.unload()
    view.deleteLater()


def test_the_editor_ground_of_a_117_island_is_each_materials_flat_color():
    """The decision (2026-11-13): the editor's look is only the fallback of 117's, 1800's and 2205's islands,
    so their ground is each material's mean colour by its weight, no detail maps; 2070's islands keep their maps."""
    import io
    from types import SimpleNamespace

    from PIL import Image

    from annotoolbox.islandkit.view import desktopground

    def png(is_normal_map=False, **kw):
        img = Image.new("RGB", (8, 8), (200, 100, 0))
        img.putpixel((0, 0), (0, 100, 0))
        out = io.BytesIO()
        img.save(out, "PNG")
        return out.getvalue()

    ground = desktopground.CGroundDraw()
    ground.m_editor = SimpleNamespace(texture_png=lambda path, **kw: png(**kw))
    mats = {1: {"id": 1, "diffuse": "a.psd", "normal": "a_norm.psd"}, 2: {"id": 2, "diffuse": None}}
    ground.m_session = SimpleNamespace(m_paint_materials=mats, m_island={})
    size, layers = ground._layers((1, 2))
    assert size == desktopground.PLAIN_SIZE and len(layers) == 2
    (rgba, normal), (grey, _flat) = layers
    assert rgba[:4] == bytes([197, 100, 0, 255]) and len(rgba) == 4 * size * size  # the mean, opaque
    assert normal[:3] == bytes([128, 128, 255]) and grey[:3] == bytes([128, 128, 128])
    ground.m_session.m_island = {"mode": "2070"}
    size, layers = ground._layers((1,))
    assert size == 256 and len(layers[0][0]) == 4 * 256 * 256  # 2070's look: its maps


def test_turns_and_tilts_convert_both_ways():
    from annotoolbox.editor.desktop import desktopgizmo

    q = desktopgizmo.quat_of(30, 10, -5)
    assert desktopgizmo.euler_of(q) == pytest.approx((30, 10, -5), abs=1e-6)
    v = desktopgizmo.to_view_quat(q)
    assert list(desktopgizmo.to_view_quat(v)) == pytest.approx(q)


def _glb(positions, indices, translation=(0, 0, 0)):
    import json
    import struct

    import numpy as np

    pos = np.asarray(positions, "<f4").tobytes()
    idx = np.asarray(indices, "<u2").tobytes()
    binary = pos + idx + b"\0" * (-len(pos + idx) % 4)
    doc = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteLength": len(pos)},
            {"buffer": 0, "byteOffset": len(pos), "byteLength": len(idx)},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3"},
            {"bufferView": 1, "componentType": 5123, "count": len(indices), "type": "SCALAR"},
        ],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "nodes": [{"mesh": 0, "translation": list(translation)}],
        "scenes": [{"nodes": [0]}],
    }
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(binary), b"BIN\0") + binary
    return struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body


def test_a_glb_mesh_reads_with_its_node_transform():
    from annotoolbox.render import modellibrary

    prims = modellibrary.read_glb(_glb([[0, 0, 0], [1, 0, 0], [0, 0, 1]], [0, 1, 2], translation=(5, 2, 0)))
    ((verts, idx),) = prims
    assert verts.shape == (3, 8) and list(idx) == [0, 1, 2]
    assert tuple(verts[1, :3]) == (6, 2, 0) and tuple(verts[0, 3:6]) == (0, 1, 0)  # no normals given: up


def test_the_library_loads_coarser_levels_after_the_finest_and_maps_when_asked():
    """A part's ``_lodN`` meshes cut to its material by ``MaterialLODInfos`` load after every finest mesh (a level
    whose material is gone ends the chain); the maps load after them, and a map's pixels can be dropped once the GPU
    has them (the size stays)."""
    import io
    import time

    from PIL import Image

    from annotoolbox.render.modellibrary import CModelLibrary

    tri = _glb([[0, 0, 0], [1, 0, 0], [0, 0, 1]], [0, 1, 2])
    asked = []

    class FakeLodFiles:
        def exists(self, path):
            return path.endswith(("_lod1.rdm", "_lod2.rdm"))

    class Editor:
        m_files = FakeLodFiles()

        def model(self, _cfg):
            part = {"mesh": "data/x/house_lod0.rdm", "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": 1,
                    "materials": {0: {"diffuse": "data/x/wall.psd"}, 1: {"diffuse": "data/x/roof.psd"}},
                    "lod_materials": [[0, 1], [1, 0], [0]]}  # fmt: skip
            return {"parts": [part], "files": []}

        def mesh_glb(self, path, material=None):
            asked.append((path, material))
            return tri

        def texture_png(self, path, is_normal_map=False):
            out = io.BytesIO()
            Image.new("RGBA", (4, 2), (255, 0, 0, 255)).save(out, "PNG")
            return out.getvalue()

    library = CModelLibrary(Editor())
    library.request(["house.cfg"])
    start = time.monotonic()
    while time.monotonic() - start < 5 and (not library.ready("house.cfg") or any(
            library.lods(p) is None for p in library.parts("house.cfg"))):  # fmt: skip
        time.sleep(0.01)
    wall, roof = library.parts("house.cfg")
    assert len(library.lods(wall)) == 2 and len(library.lods(roof)) == 1  # the roof's material is gone at level 2
    assert ("data/x/house_lod1.rdm", 1) in asked and ("data/x/house_lod2.rdm", 0) in asked  # the swapped numbers
    while time.monotonic() - start < 5 and not library.texture("d:data/x/wall.psd"):
        time.sleep(0.01)
    assert library.texture("d:data/x/wall.psd")[:3] == (4, 2, 4)
    library.drop_pixels("d:data/x/wall.psd")
    assert library.texture("d:data/x/wall.psd") == (4, 2, 4, None)
    library.close()


def test_a_model_the_games_look_draws_keeps_its_boxes_alone_and_loads_in_full_when_asked():
    """While the game's look draws a 117 island the view's own scene is not loaded: a model keeps its parts' boxes
    (picking, its bounds), its meshes, levels and maps load only when the view's look must draw it, and go again
    when the game's look takes it over (island-117-view.md "Speed", part 6)."""
    import time

    import numpy as np

    from annotoolbox.render.modellibrary import CModelLibrary, box_mesh

    tri = _glb([[0, 0, 0], [2, 1, 0], [0, 0, 3]], [0, 1, 2])

    class Editor:
        m_files = None

        def model(self, _cfg):
            part = {"mesh": "data/x/rock.rdm", "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": 1,
                    "diffuse": "data/x/rock.psd"}  # fmt: skip
            return {"parts": [part], "files": [], "decals": [{"diffuse": "data/x/dirt.psd", "position": [0, 0, 0],
                    "rotation": [0, 0, 0, 1], "scale": 1}]}  # fmt: skip

        def mesh_glb(self, path, material=None):
            return tri

    def wait(test) -> None:
        start = time.monotonic()
        while time.monotonic() - start < 5 and not test():
            time.sleep(0.01)

    library = CModelLibrary(Editor())
    library.set_full(set())  # the game's look draws everything
    library.request(["rock.cfg"])
    wait(lambda: library.ready("rock.cfg"))
    (part,) = library.parts("rock.cfg")
    ((box, idx),) = library.box(part["mesh_key"])
    assert library.mesh(part["mesh_key"]) is None and library.lods(part) is None and library.textures_pending() == 0
    assert box.shape == (8, 8) and len(idx) == 36 and box[:, :3].min(axis=0).tolist() == [0, 0, 0]
    assert box[:, :3].max(axis=0).tolist() == [2, 1, 3]
    assert library.set_full({"rock.cfg"}) and not library.set_full({"rock.cfg"})  # its part does not draw: in full
    wait(lambda: library.ready("rock.cfg") and library.texture("d:data/x/rock.psd") is not None)
    assert len(library.mesh(part["mesh_key"])[0][0]) == 3 and library.wanted()[1] >= {"d:data/x/rock.psd"}
    library.set_full(set())  # the game's look draws it again: the full data goes, the decal's map stays
    assert library.mesh(part["mesh_key"]) is None and library.ready("rock.cfg")
    assert library.wanted() == (set(), {"d:data/x/dirt.psd"})
    assert box_mesh([]) == [] and np.array_equal(box_mesh([(box, idx)])[0][0], box)
    library.close()


def _wait(test, seconds: float = 5.0) -> None:
    import time

    start = time.monotonic()
    while time.monotonic() - start < seconds and not test():
        time.sleep(0.01)


def _two_part_editor(gates: dict):
    """A model of two parts (``a.rdm``, ``b.rdm``) whose mesh and map reads wait on ``gates`` (path -> an Event)
    and say they began (``gates["began"]``)."""
    import io

    from PIL import Image

    tri = _glb([[0, 0, 0], [2, 1, 0], [0, 0, 3]], [0, 1, 2])

    def held(path):
        gates["began"].append(path)
        if path in gates:
            gates[path].wait(5)

    class Editor:
        m_files = None

        def model(self, _cfg):
            parts = [{"mesh": f"data/x/{k}.rdm", "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": 1,
                      "diffuse": f"data/x/{k}.psd"} for k in "ab"]  # fmt: skip
            return {"parts": parts, "files": []}

        def mesh_glb(self, path, material=None):
            held(path)
            return tri

        def texture_png(self, path, is_normal_map=False):
            held(path)
            out = io.BytesIO()
            Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(out, "PNG")  # see-through: a leaf's corner
            return out.getvalue()

    return Editor()


def test_a_model_let_go_while_it_loads_keeps_a_box_for_every_part_and_drops_what_finishes_late():
    """A model the game's look took over while its meshes loaded stopped before its other parts and gave them no
    box (never ready: it vanished and could not be picked), and the mesh and maps that finished loading after it was
    let go were kept for good (gigabytes on a first start of a continental island)."""
    import threading

    from annotoolbox.render.modellibrary import CModelLibrary

    gates = {"began": [], "data/x/a.rdm": threading.Event()}
    library = CModelLibrary(_two_part_editor(gates), workers=1)
    library.request(["house.cfg"])
    _wait(lambda: "data/x/a.rdm" in gates["began"])
    library.set_full(set())  # the game's look draws it now, while its first mesh still loads
    gates["data/x/a.rdm"].set()
    _wait(lambda: library.ready("house.cfg"))
    a, b = library.parts("house.cfg")
    assert library.ready("house.cfg") and library.box(a["mesh_key"]) and library.box(b["mesh_key"])
    assert library.mesh(a["mesh_key"]) is None and library.mesh(b["mesh_key"]) is None
    library.close()

    gates = {"began": [], "data/x/a.psd": threading.Event()}
    library = CModelLibrary(_two_part_editor(gates), workers=1)
    library.request(["house.cfg"])
    _wait(lambda: "data/x/a.psd" in gates["began"])
    library.set_full(set())  # let go while its map decodes
    gates["data/x/a.psd"].set()
    _wait(lambda: library.textures_pending() == 0)
    assert "d:data/x/a.psd" not in library._m_textures and library.texture("d:data/x/a.psd") is None
    assert library.textures_pending() == 0  # a map no full model uses is not read again
    library.close()


def test_a_model_the_games_look_draws_is_picked_by_its_boxes_without_its_map():
    """Picking a box read the part's map at the box's corner (its texture coordinates are 0): where that texel is
    see-through (a tree's leaves) the box was not picked, and the map the game's look does not need was loaded."""
    moderngl = pytest.importorskip("moderngl")
    try:
        ctx = moderngl.create_standalone_context(require=330)
    except Exception as exc:  # no OpenGL 3.3 driver here (a CI runner)
        pytest.skip(f"no OpenGL context: {exc}")
    from tests.islandkit.islandkitfakes import edit_island as island

    from annotoolbox.islandkit.editsession import CEditSession
    from annotoolbox.islandkit.view import desktoprender
    from annotoolbox.render import camera
    from annotoolbox.render.modellibrary import CModelLibrary

    s = CEditSession(island())
    s.finish_loading()
    r = desktoprender.CRenderer(ctx, s, None)
    r.m_library = CModelLibrary(_two_part_editor({"began": []}))
    r._full_models = lambda opts: set()  # the game's look draws every model
    w, h = 160, 100
    fbo = ctx.framebuffer([ctx.renderbuffer((w, h), 4)], ctx.depth_renderbuffer((w, h)))
    rock = next(e for e in s.m_entries if e.base.get("cfg") == "rock.cfg")
    cam = camera.COrbitCamera(
        (s.m_size_tiles - rock.position[0] - 1.0, rock.position[1] + 0.5, rock.position[2] + 1.5), 8
    )
    opts = desktoprender.SViewOptions()
    _wait(lambda: (r.render(fbo, (w, h), cam, opts), r.m_batches[rock.batch].m_parts)[1])
    assert r.m_batches[rock.batch].m_is_lean
    assert r.pick(cam, (w, h), w / 2, h / 2, opts) is not None
    assert not any(k.startswith("d:") for k in r.m_library._m_textures)  # its map was never read
    r.release()


def test_objects_are_placed_and_mirrored():
    import numpy as np

    from annotoolbox.render import modellibrary

    m = modellibrary.instance_matrices(
        np.array([[10, 1, 20], [30, 0, 5]], "f4"),
        np.array([[0, 0, 0, 1]] * 2, "f4"),
        np.array([[2] * 3, [1] * 3], "f4"),
        100,
    )
    assert m.shape == (2, 4, 4)
    p = m[0] @ np.array([1, 0, 0, 1], "f4")  # a point one unit along the model's x
    assert np.allclose(p[:3], [100 - 12, 1, 20])  # scaled, moved, then mirrored
    assert np.allclose(m[0], modellibrary.mirror(100) @ modellibrary.trs([10, 1, 20], [0, 0, 0, 1], 2))


def test_commands_are_enabled_by_the_islands_state_and_tool():
    from annotoolbox.editor import modes as r

    state = {"island": True, "editable": True, "tools": {"select", "height"}, "undo": False, "redo": True}
    assert r.available("", {}) and not r.available("island", {}) and not r.available("height", {})
    assert r.available("island", state) and r.available("height", state) and r.available("redo", state)
    assert not r.available("water", state) and not r.available("undo", state) and not r.available("selection", state)
    assert r.tool_action("height", {"mode": "smooth", "plant": True}) == "tool_smooth"
    assert r.tool_action("forest", {"mode": "raise", "plant": False}) == "tool_clear"
    assert (
        r.tool_action("select", {"mode": "raise", "plant": True}) is None
        and r.palette_action("select") == "pick_select"
    )
    assert [r.mode_of(t) for t in (None, "select", "place", "height", "paint", "water")] == [
        "none", "object", "object", "terrain", "terrain", "path",
    ]  # fmt: skip
    assert r.mode_of("height", is_read_only=True) == "view" and set(r.MODES) == {
        "none",
        "view",
        "object",
        "terrain",
        "path",
    }


def test_the_theme_has_a_dark_and_a_light_scheme_with_an_orange_accent_and_a_status_color_per_mode(qt):
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QWidget

    from annotoolbox.editor import modes
    from annotoolbox.suite.look import theme

    window = QWidget()
    lightness = {}
    for setting in ("dark", "light"):
        assert theme.apply(window, setting) == setting == theme.scheme()
        sheet = theme.stylesheet()
        assert theme.colors()["accent"] in sheet and "$" not in sheet
        assert all(f'QStatusBar[mode="{m}"]' in sheet for m in modes.MODES)
        lightness[setting] = theme.palette().color(QPalette.ColorRole.Window).lightness()
    assert lightness["dark"] < 80 < 180 < lightness["light"]
    assert theme.resolve("dark") == "dark" and theme.resolve("system") in ("dark", "light")
    theme.apply(window, "dark")


def settle_minimap(qt, minimap, hang_s: float = 120.0) -> None:
    """Run the event loop until the minimap's paint has ended (`settled`) and its result is in; a paint that never ends
    fails after `hang_s`, which is no tolerance: the wait is over when the work is."""
    import time

    end = time.monotonic() + hang_s
    while not minimap.settled():
        assert time.monotonic() < end, "the minimap's paint did not end"
        qt.processEvents()
        minimap.m_background.join(0.05)  # the paint's thread, so the loop does not spin while it runs


def test_opening_an_island_loads_it_into_the_one_window(tmp_path, monkeypatch):
    """The user saw the start window come up again when an island opened: no process may start, no second
    window appear, and the window and its OpenGL view stay the same objects from island to island."""
    import multiprocessing
    import subprocess
    import time

    import numpy as np

    from annotoolbox.editor.desktop import minimappanel

    qt, main = desktop_window(tmp_path)
    main.show()  # first: on Linux the OpenGL view's library lookup runs ldconfig, which is not the opening's process
    qt.processEvents()

    def refuse(*a, **k):
        raise AssertionError("opening an island started a process")

    # the minimap's first paint imports scipy and numpy's helpers on its own thread, and under load that may ask the
    # system for a process; done here, the guard below sees the opening's own processes only
    minimappanel._picture(np.zeros((8, 8), np.float32), 16)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    monkeypatch.setattr(multiprocessing.Process, "start", refuse)

    def open_island(kind, name):
        main.m_app.m_editor = FakeEditor()
        return {"kind": "built", "name": name, "editable": True, "buildable": True}

    monkeypatch.setattr(main.m_app, "open", open_island)
    before, view = int(main.winId()), main.m_view
    main.open("built", "isle")
    wait_for_open(main)
    doc = main.m_doc
    main.open("built", "isle")  # the open island is only shown again
    qt.processEvents()
    assert main.m_doc is doc and main.m_view is view and int(main.winId()) == before
    assert "a note from the reader" in main.m_log.toPlainText()  # what the reader left out is in the Log
    assert [w for w in qt.topLevelWidgets() if w.isVisible() and isinstance(w, workbench.CMainWindow)] == [main]
    assert view.m_session is doc.m_session and main.windowTitle().startswith("isle")
    t = time.monotonic()
    while not doc.m_gallery.m_material_lists and time.monotonic() - t < 10:  # the gallery is filled in the background
        qt.processEvents()
        time.sleep(0.01)
    assert [lst.count() for lst in doc.m_gallery.m_material_lists] == [1, 1]  # grouped: Anno 117, then Anno 2070
    assert (
        main.m_dock_holders["Material Gallery"].m_panel is doc.m_gallery
        and main.m_holders["History"].m_panel is doc.m_history
    )

    # tools: the palette button, the options' variant, the view's tool and the status bar's mode agree
    assert main.m_actions["pick_select"].isChecked() and main.statusBar().property("mode") == "object"
    main.m_actions["tool_smooth"].trigger()
    assert view.m_tool == "height" and view.m_brush["mode"] == "smooth" and main.m_actions["tool_smooth"].isChecked()
    assert main.m_actions["pick_height"].isChecked() and not main.m_actions["pick_select"].isChecked()
    assert main.statusBar().property("mode") == "terrain"
    main.m_actions["pick_water"].trigger()
    assert view.m_tool == "water" and main.m_mode_label.text() == tr("islands.path_mode")
    main.m_actions["gizmo_scale"].trigger()
    assert view.m_gizmo.m_mode == "scale"
    layers = [main.m_actions[f"layer_{key}"] for key in view.m_opts.layers]  # View > Layers
    assert len(layers) == 7 and all(a.isChecked() for a in layers)
    assert all(a.isEnabled() for a in layers if a is not main.m_actions["layer_foam"])  # the foam: the game look's
    main.m_actions["layer_grass"].trigger()
    assert view.m_opts.layers["grass"] is False and not main.m_actions["layer_grass"].isChecked()
    main.m_actions["layer_grass"].trigger()
    assert view.m_opts.layers["grass"] is True
    main.m_options.m_fields["radius"][0].setValue(9)  # the brush of one tool's row follows in the rows of the others
    assert view.m_brush["radius"] == 9 and [w.value() for w in main.m_options.m_fields["radius"]] == [9] * 7
    main.m_viewbar.m_fov.setValue(60)
    assert view.m_camera.m_fov_rad == pytest.approx(1.0472, abs=1e-3)

    # the minimap dock follows the island's heights (after a short pause)
    settle_minimap(
        qt, doc.m_minimap
    )  # the first paint imports scipy off the thread: how long it takes is the machine's
    assert main.m_dock_holders["Minimap"].m_panel is doc.m_minimap and doc.m_minimap.m_picture is not None, (
        main.m_log.toPlainText()[-1500:] + main.statusBar().currentMessage()
    )
    before = doc.m_minimap.m_picture.copy()
    from annotoolbox.islands.editmodel import SChange

    s = doc.m_session
    s.m_corner_deltas[:, :] += 50.0
    s._redraw(0, 0, s.m_size_tiles, s.m_size_tiles)
    s._notify(SChange(heights=(0, 0, s.m_size_tiles, s.m_size_tiles)))
    settle_minimap(qt, doc.m_minimap)
    assert not (doc.m_minimap.m_picture == before).all()
    s.m_corner_deltas[:, :] -= 50.0
    s._redraw(0, 0, s.m_size_tiles, s.m_size_tiles)

    # the underwater look is the 2070 look seen from below; caustics need it; the game's light excludes it
    assert not doc.offers_2070_looks()  # the 2070 looks are offered for a 2070 island only
    s.m_island["mode"] = "2070"
    assert doc.offers_2070_looks()
    assert doc.look_state()["underwater"][0] and not doc.look_state()["caustics"][0]
    doc.set_look("underwater", True)
    o = view.m_opts
    assert o.underwater and o.look2070 and doc.look_state()["caustics"][0] and "underwater look" in doc.badge()
    doc.set_look("caustics", True)
    doc.set_look("underwater", False)
    assert not o.underwater and not o.caustics and o.look2070
    doc.set_look("underwater", True)
    doc.set_look("look2070", False)
    assert not o.underwater and not o.look2070
    doc.set_look("underwater", True)
    doc.set_look("native", True)  # the game's look (117's islands; the state greys it on 2070's)
    assert not o.underwater and not o.look2070 and o.native
    doc.set_look("native", False)
    s.m_island["mode"] = "117"

    # the particle effects are off until asked for; freezing holds them at one moment
    particles, frozen = main.m_look_actions["particles"], main.m_look_actions["particles_frozen"]
    assert particles.isEnabled() and not particles.isChecked() and not frozen.isEnabled() and not view.m_opts.particles
    particles.trigger()
    assert view.m_opts.particles and frozen.isEnabled() and view.m_opts.particle_time is None
    frozen.trigger()
    assert view.m_opts.particle_time is not None and frozen.isChecked()
    frozen.trigger()
    assert view.m_opts.particle_time is None
    particles.trigger()
    assert not view.m_opts.particles and not frozen.isEnabled()

    # an edit: dirty title, undo on, then undo off again
    assert not main.m_actions["undo"].isEnabled()
    herd = next(e for e in doc.m_session.m_entries if e.marker == "Herd")
    doc.m_session.transform(herd, "move", position=[8.0, 0.7, 7.0])
    assert "*" in main.windowTitle() and main.m_actions["undo"].isEnabled() and main.m_actions["save"].isEnabled()
    main.m_actions["undo"].trigger()
    assert "*" not in main.windowTitle() and not main.m_actions["undo"].isEnabled()

    # another island replaces it, in the same window and view
    main.open("built", "other")
    wait_for_open(main)
    assert main.m_doc is not doc and not doc.m_is_alive and main.m_view is view and main.m_doc.m_title == "other"
    assert (
        view.m_session is main.m_doc.m_session and view.m_tool == "select" and view.m_fov_deg == 60
    )  # the camera's FOV stays
    main.close_island()
    assert main.m_doc is None and view.m_session is None and main.m_holders["History"].m_panel is None
    assert not main.m_actions["save"].isEnabled()
    main.close()


def test_the_window_follows_the_systems_scheme_live_unless_the_setting_pins_it(tmp_path, monkeypatch):
    from PySide6.QtCore import Qt

    from annotoolbox.suite.look import theme
    from annotoolbox.suite.widgets import icons

    qt, window = desktop_window(tmp_path)
    system = {"scheme": "dark"}  # the offscreen platform has no system scheme to switch: stand-in for Qt's answer
    monkeypatch.setattr(theme, "resolve", lambda s: system["scheme"] if s == "system" else s)
    window.system_scheme_changed(Qt.ColorScheme.Dark)
    assert window.m_app.m_settings.theme == "system" and theme.scheme() == "dark"
    system["scheme"] = "light"  # Windows switches: the window switches with it, icons included
    window.system_scheme_changed(Qt.ColorScheme.Light)
    assert theme.scheme() == "light" and icons.g_foreground == theme.SCHEMES["light"]["icon"]
    assert theme.SCHEMES["light"]["bg"] in window.styleSheet() or window.palette().window().color().lightness() > 180
    window.m_app.m_settings.theme = "dark"  # a pinned theme ignores the system
    window.apply_theme()
    system["scheme"] = "light"
    window.system_scheme_changed(Qt.ColorScheme.Light)
    assert theme.scheme() == "dark" and icons.g_foreground == theme.SCHEMES["dark"]["icon"]
    window.close()


def test_the_1800_preview_is_the_editor_restricted_to_1800(qt, tmp_path):

    from annotoolbox.editor import modes

    exe = tmp_path / "Bin" / "Win64" / "Anno1800.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    settings = CSettings(anno1800=str(tmp_path), workspace=str(tmp_path / "ws"))
    settings.save(tmp_path / "settings.json")
    window = workbench.CMainWindow(editorapp.CApp(tmp_path / "settings.json", games=("anno1800",)))
    assert "1800" in window.windowTitle() and "preview" in window.windowTitle()
    assert window.m_palette.m_ids == [p for p in PALETTE if p not in ("pick_forest", "pick_blocker")]  # no forest
    assert not {"road_pieces", "check_slots", "check_falls", "tool_plant"} & set(window.m_actions)
    assert "check_rules" in window.m_actions
    assert {"pick_place", "pick_select", "duplicate", "build", "pick_paint", "pick_water", "point_insert"} <= set(
        window.m_actions
    )
    menus = ["&File", "&Edit", "&View", "&Tools", "&Layout", "&Help"]
    assert [a.text() for a in window.menuBar().actions()] == menus
    assert list(window.m_look_actions) == ["shadows", "particles", "particles_frozen"]
    assert window.m_docks["Material Gallery"].isVisibleTo(window)
    folders = [key for key, _ in settingsdialog.folders_for(window.m_app.m_games)]
    assert folders == ["anno1800", "mods1800", "workspace"]
    assert modes.game_tools(window.m_app.m_games) == {
        "select",
        "place",
        "height",
        "paint",
        "water",
        "spray",
        "active",
        "surf",
    }
    window.close()


def test_a_grouped_island_list_folds_and_searches_across_its_groups(qt):
    from PySide6.QtCore import Qt

    groups = {"a/one": "Old World", "a/two": "Old World", "b/three": "New World", "b/four": "Other"}
    picked = []
    lst = desktopislands.CIslandList(
        list(groups), [("Open", picked.append)], group_of=groups.get, order=("Old World", "New World")
    )
    texts = [lst.m_list.item(i).text() for i in range(lst.m_list.count())]
    assert (
        texts[0].endswith("Old World  (2)") and texts[3].endswith("New World  (1)") and texts[5].endswith("Other  (1)")
    )
    lst._toggle(lst.m_list.item(0))  # fold the first group
    assert [lst.m_list.item(i).text() for i in range(lst.m_list.count())][1].endswith("New World  (1)")
    lst.m_search.setText("t")  # a search shows the matches of every group, folded or not
    shown = [lst.m_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(lst.m_list.count())]
    assert [s for s in shown if s] == ["a/two", "b/three"]
    lst.m_list.setCurrentRow(0)  # a header: the buttons do nothing
    lst._act(picked.append)
    lst.m_list.setCurrentRow(1)
    lst._act(picked.append)
    assert picked == ["a/two"]


CONTINENTAL = "data/dlc01/sessions/islands/pool/moderate_c_01/moderate_c_01.a7m"


def test_a_continental_island_opens_without_blocking_the_window(qt, tmp_path):
    """Installed: 1800's continental island read off the window's thread; the window's timer keeps ticking."""
    import time

    root = os.environ.get("ANNO1800_DIR")
    if not root:
        pytest.skip("needs an installed Anno 1800 (ANNO1800_DIR)")
    from PySide6.QtCore import QTimer

    settings = CSettings(anno1800=root, workspace=str(tmp_path / "ws"), mods=str(tmp_path / "mods"))
    settings.save(tmp_path / "settings.json")
    main = workbench.CMainWindow(editorapp.CApp(tmp_path / "settings.json"))
    ticks = [time.perf_counter()]
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(time.perf_counter()))
    timer.start(20)
    main.open("anno1800", CONTINENTAL, is_waiting=False)
    assert main.m_loading is not None and main.m_doc is None  # the reading runs off the window's thread
    start = time.perf_counter()
    while main.m_loading is not None and time.perf_counter() - start < 600:
        qt.processEvents()
        time.sleep(0.005)
    reading = [b - a for a, b in zip(ticks, ticks[1:], strict=False)]
    timer.stop()
    assert main.m_doc is not None and main.m_doc.m_session.m_size_tiles >= 700
    # no freeze while reading (the last gap: the panels); 0.29 s unloaded before the collector and json pieces
    assert len(reading) > 20 and max(reading[:-1]) < 0.5
    main.close_island()


def test_the_gallery_offers_only_the_islands_own_games_vanilla_ground(qt):
    from types import SimpleNamespace

    from annotoolbox.editor.desktop.desktoppanels import CMaterialGallery

    vanilla = [
        {"id": 1, "name": "sand", "set": "s", "game": "anno117", "diffuse": "a"},
        {"id": 2, "name": "grass", "set": "s", "game": "anno1800", "diffuse": "b"},
    ]
    for island, wanted in (({}, "sand"), ({"game_name": "Anno 1800"}, "grass")):
        doc = SimpleNamespace(m_session=SimpleNamespace(m_island=island, m_paint_materials={}))
        gallery = CMaterialGallery(doc)
        gallery.fill([], vanilla)
        assert [item.data(256)[1]["name"] for item in gallery.items()] == [wanted]  # 117 and 1800 never mixed


def test_a_closed_island_is_let_go_by_the_window_and_its_view(tmp_path):
    """Every closed island stayed alive: its document as a child of the window, and the view's place tool kept its
    asset list (and through it the island) until the next one opened."""
    import gc
    import weakref

    from PySide6.QtCore import QCoreApplication, QEvent

    from annotoolbox.editor.desktop.desktopeditor import CIslandDoc

    qt, main = desktop_window(tmp_path)
    session = weakref.ref(open_fake_island(main).m_session)
    assert main.m_view.m_placer.m_panel is main.m_doc.m_buildings
    main.close_island()
    main.m_background.join()  # the side data and the minimap, still being read
    qt.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    gc.collect()
    assert main.findChildren(CIslandDoc) == [] and main.m_view.m_placer.m_panel is None
    assert (
        main.m_app.m_editor is None
    )  # the app kept the closed island's editor, and with it the island, until the next open
    assert session() is None
    main.close()


def test_a_property_field_only_left_changes_nothing_and_an_edit_keeps_the_other_values(tmp_path):
    """A spin box reports "editing finished" when it is only tabbed through: the object took the field's rounded value
    as a move (an undo step and an edit record), and a river its own width as an edit."""
    qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    s, props = doc.m_session, doc.m_props
    rock = next(e for e in s.m_entries if e.kind == "object" and not e.marker)
    rock.position = [5.12345678, 0.7, 6.5]
    main.m_view.select(rock)
    for key in ("x", "y", "z", "yaw", "tx", "tz", "s"):
        props._edited(key)
    assert not s.m_undo.m_commands and not s.m_edits["objects"] and rock.position == [5.12345678, 0.7, 6.5]
    props.m_fields["z"].setValue(9.25)
    props._edited("z")
    assert rock.position == [5.12345678, 0.7, 9.25] and len(s.m_undo.m_commands) == 1  # x is not the field's 5.123
    main.m_view.m_tool = "water"
    main.m_view.select_water({"river": 0, "point": 0})
    for key in ("width", "level"):  # the lake's field is hidden for a river point
        props._edited(key)
    assert len(s.m_undo.m_commands) == 1 and not s.m_edits["rivers"] and not s.m_edits["lakes"]
    props.m_fields["width"].setValue(s.river(0)["widths"][0] + 1.5)
    props._edited("width")
    assert len(s.m_undo.m_commands) == 2 and "0" in s.m_edits["rivers"]
    s.m_undo.mark_clean()
    main.close()


@pytest.mark.parametrize(
    "request_, name",
    [
        (("anno1800", "data/sessions/islands/pool/moderate_l_01/moderate_l_01.a7m"), "moderate_l_01.a7m"),
        (("built", "n_s01"), "n_s01"),
        (("blank", "anno1404", "data/levels/islands/south_l_01.isd", True), "south_l_01.isd"),
        (("blank117", 192), "192"),
        (("file", "data\\pool\\isle.a7m", None, None), "isle.a7m"),
    ],
)
def test_the_status_bar_names_the_island_being_opened(request_, name):
    """ "Opening None" and "Opening True": the request's last part is the edit file or an option, not the island."""
    assert workbench.request_name(request_) == name


def test_a_minimap_paint_that_fails_is_said_and_the_last_picture_stays(tmp_path, monkeypatch):
    """A failed paint showed nothing and said nothing; without a background it stopped the island from opening."""
    from annotoolbox.editor.desktop import minimappanel

    qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    main.m_background.join()
    qt.processEvents()
    before, said = doc.m_minimap.m_picture.copy(), []
    monkeypatch.setattr(main, "say", said.append)
    monkeypatch.setattr(minimappanel.minimap, "paint", lambda *a, **k: 1 / 0)
    doc.m_minimap.repaint_map()
    main.m_background.join()
    qt.processEvents()
    assert len(said) == 1 and "ZeroDivisionError" in said[0]
    assert (doc.m_minimap.m_picture == before).all() and not doc.m_minimap._m_is_painting
    panel = minimappanel.CMinimapPanel(doc.m_session, None, said.append)  # painted on the window's thread: the same
    assert len(said) == 2 and panel.m_picture is None
    main.close()


def test_a_minimap_is_settled_only_when_no_pause_paint_or_repaint_is_due(tmp_path):
    from annotoolbox.editor.desktop import minimappanel

    qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    main.m_background.join()
    qt.processEvents()
    panel = doc.m_minimap
    panel._m_timer.stop()
    panel._m_is_painting = panel._m_should_repaint = False
    assert panel.settled()
    panel._m_timer.start(minimappanel.DELAY_MS * 100)  # the pause after a change
    assert not panel.settled()
    panel._m_timer.stop()
    assert panel.settled()
    panel._m_is_painting = True  # a paint off the thread
    assert not panel.settled()
    panel._m_is_painting, panel._m_should_repaint = False, True  # one queued behind it
    assert not panel.settled()
    panel._m_should_repaint = False
    assert panel.settled()
    main.close()


def test_closing_the_window_waits_for_the_job_and_the_island_being_read(tmp_path, monkeypatch):
    """The window closed at once: the job's and the reader's threads were cut off when the program ended (a build
    half written), and an island read late was attached to the closed window."""
    import threading
    import time

    from annotoolbox.editor.desktop import desktopjobs

    monkeypatch.setattr(desktopjobs, "ask_stop_wait_cancel", lambda *_a: desktopjobs.WAIT)  # the default answer
    qt, main = desktop_window(tmp_path)
    ended = []

    def work(job):
        time.sleep(0.3)
        ended.append("job")

    def open_island(kind, name):
        time.sleep(0.3)
        ended.append("read")
        main.m_app.m_editor = FakeEditor()
        return {"kind": "built", "name": name, "editable": True, "buildable": True}

    main.m_app.open = open_island
    main.m_app._start("a build", work)
    main._m_open_after = "isle"  # what a build asks to open when it ends
    main.open("built", "isle", is_waiting=False)
    assert main.m_loading is not None and main.busy_with() == "a build"
    assert main.close()
    assert sorted(ended) == ["job", "read"] and main.m_app.m_job.m_state == "done"
    assert main.m_loading is None and main.m_doc is None and not main.m_is_closing
    qt.processEvents()
    assert main.m_doc is None and main.m_loading is None  # the ended build opened nothing either
    assert not [t for t in threading.enumerate() if t in main.m_background._m_threads and t.is_alive()]


def test_closing_during_a_job_asks_to_stop_it_wait_or_stay(tmp_path, monkeypatch):
    """Wait is the path the window took before; Stop ends the job at its next step; Cancel keeps the window."""
    import threading
    import time

    from annotoolbox.editor.desktop import desktopjobs

    qt, main = desktop_window(tmp_path)
    main.show()
    asked, answers, go = [], [desktopjobs.CANCEL], threading.Event()
    monkeypatch.setattr(desktopjobs, "ask_stop_wait_cancel", lambda _w, _t, text: asked.append(text) or answers[0])
    steps = []

    def work(job):
        for step in ("one", "two", "three"):
            job.log(step)
            steps.append(step)
            assert go.wait(30)
        job.note("installed")
        return "built"

    main.m_app._start("a build", work)
    assert not main.close() and main.isVisible() and "a build" in asked[0]  # Cancel: the window and the job stay
    assert main.m_app.m_job.m_state == "running"
    answers[0] = desktopjobs.STOP
    threading.Timer(0.2, go.set).start()  # the step under way ends while the window waits
    assert main.close() and len(asked) == 2
    assert main.m_app.m_job.m_state == "stopped" and steps == ["one"] and "stopped" in main.m_app.m_job.m_lines[-1]

    qt, main = desktop_window(tmp_path)
    go.set()
    main.m_app._start("a build", lambda job: (time.sleep(0.2), job.log("done"))[1])
    answers[0] = desktopjobs.WAIT
    assert main.close() and main.m_app.m_job.m_state == "done" and main.m_app.m_job.m_lines == ["done"]
    assert main.close() and len(asked) == 3  # nothing runs any more: no question

    box_buttons = []
    monkeypatch.undo()
    from PySide6.QtWidgets import QMessageBox

    def exec_(box):
        box_buttons.extend((b.text(), b is box.defaultButton(), b is box.escapeButton()) for b in box.buttons())
        box.defaultButton().click()

    monkeypatch.setattr(QMessageBox, "exec", exec_)
    assert desktopjobs.ask_stop_wait_cancel(None, "t", "a build runs") == desktopjobs.WAIT  # Enter waits
    assert sorted(box_buttons, key=lambda b: b[1:]) == [
        ("Stop the build", False, False),
        ("Cancel", False, True),
        ("Wait", True, False),
    ]


def test_a_closed_islands_gpu_objects_are_freed_on_opengl():
    """moderngl frees nothing on its own: every island opened in a session left its buffers, maps and programs on the
    GPU until the window closed, and so did each batch the renderer replaced."""
    import gc

    moderngl = pytest.importorskip("moderngl")
    try:
        ctx = moderngl.create_standalone_context(require=330)
    except Exception as exc:  # no OpenGL 3.3 driver here (a CI runner)
        pytest.skip(f"no OpenGL context: {exc}")
    from tests.islandkit.islandkitfakes import edit_island as island

    from annotoolbox.editor.desktop import desktopview
    from annotoolbox.islandkit.editsession import CEditSession
    from annotoolbox.islandkit.view import desktoprender
    from annotoolbox.render import camera

    desktopview.collect_dropped(ctx)  # as the view sets its context up
    s = CEditSession(island())
    s.finish_loading()
    r = desktoprender.CRenderer(ctx, s, None)
    fbo = ctx.framebuffer([ctx.renderbuffer((64, 64), 4)], ctx.depth_renderbuffer((64, 64)))
    r.render(fbo, (64, 64), camera.COrbitCamera((8, 1, 8), 12), desktoprender.SViewOptions())
    gc.collect()
    desktopview.free_dropped(ctx)
    r.release()
    del r
    gc.collect()
    # the terrain, the programs, the targets and the batches' buffers are released with the renderer (`release_device`);
    # what is dropped is freed by `free_dropped` (a few arrays the renderer does not hold)
    desktopview.free_dropped(ctx)
    assert not ctx.objects
    assert not s.m_listeners


def test_a_look_made_again_for_another_quality_takes_the_compiled_shaders_source(monkeypatch):
    """The shaders are compiled once a renderer; the look made again after a quality change read them from that job
    and had no source of its own: its objects, decals, sea and post chain were never made, and the view stayed busy."""
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.infra import dxc
    from annotoolbox.render import shaderview
    from annotoolbox.render.island import desktopgame

    class FakeSource:
        def __init__(self, *a, **k) -> None:
            pass

        def __getattr__(self, name):
            return lambda *a, **k: {"vs": name, "ps": name}

    monkeypatch.setattr(shaderview, "CShaderSource", FakeSource)
    monkeypatch.setattr(dxc.CDxc, "find", staticmethod(lambda **k: None))
    first, again = object.__new__(desktopgame.CGameIsland), object.__new__(desktopgame.CGameIsland)
    first.m_renderer = SimpleNamespace(
        m_editor=SimpleNamespace(m_files=SimpleNamespace(m_folder=None, m_archives=None))
    )
    got = first._compile()  # the renderer's loader keeps it: the second look is handed the same
    made = []
    again.m_source, again._make = None, lambda *parts: made.append(parts)
    again._adopt(got, "high")
    assert again.m_source is first.m_source and isinstance(again.m_source, FakeSource) and again.m_quality == "high"
    assert len(made) == 1 and len(made[0]) == 8  # stages, shading, sky, detailed, pages, bake, shadow, native


def test_the_island_view_releases_its_renderer_when_its_device_goes_away():
    """A view moved to another window dropped its renderer unreleased: its session listener, loader threads and the
    game look's parts stayed with a device that was gone."""
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.editor.desktop.desktoprhiview import CRhiIslandView3D
    from annotoolbox.editor.desktop.desktopview import CIslandControls

    released = []
    view = SimpleNamespace(
        m_renderer=SimpleNamespace(release=lambda: released.append("renderer")),
        makeCurrent=lambda: None,
        doneCurrent=lambda: None,
        _pick=((4, 4), 1, 1),
        _picked=("readback", {}),
    )
    view._release_renderer = lambda: CIslandControls._release_renderer(view)
    CRhiIslandView3D.released(view, object())
    assert released == ["renderer"] and view.m_renderer is None and view._m_pick is None and view._m_picked is None
    CRhiIslandView3D.released(view, object())  # told again with nothing to release
    assert released == ["renderer"]


def test_an_effect_that_fails_to_name_its_maps_does_not_leave_the_file_loading_for_good():
    """A worker that raised while it listed an effect's maps left the file loading for good: the view's ``busy``
    never reached zero, and it drew every frame."""
    from annotoolbox.render.modellibrary import CModelLibrary

    class FakeEffect:
        materials = [object()]

        def texture_of(self, _index):
            raise ValueError("no map")

    class Editor:
        m_files = None

        def model(self, _cfg):
            effect = {"file": "data/x/smoke.fx", "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": 1}
            return {"parts": [], "files": [], "effects": [effect]}

        def effect(self, _path):
            return [FakeEffect()]

    library = CModelLibrary(Editor(), workers=1)
    library.request(["fire.cfg"])
    _wait(lambda: library.ready("fire.cfg") and library.placed_effects("fire.cfg"))
    library.request_effects("fire.cfg")
    _wait(lambda: library.effect("data/x/smoke.fx") is not None)
    assert len(library.effect("data/x/smoke.fx")) == 1 and library.effects_pending() == 0
    library.close()


def test_a_blank_island_that_fails_to_open_is_marked_on_its_row(tmp_path, monkeypatch):
    """The mark went to the request's game key, which no list holds; the island it is made from is the row."""
    from PySide6.QtWidgets import QMessageBox, QWidget

    class FakeRows:
        m_names = ["data/levels/islands/south_l_01.isd"]

        def __init__(self):
            self.marked = []

        def mark(self, value, reason):
            self.marked.append((value, reason))

    monkeypatch.setattr(QMessageBox, "warning", lambda *args: None)
    _qt, main = desktop_window(tmp_path)
    rows = FakeRows()
    page = QWidget()
    page.m_lists = (rows,)
    main.m_tabs.addTab(page, "x")
    main._loaded(("blank", "anno1404", rows.m_names[0], True), ValueError("no ground"))
    assert rows.marked == [(rows.m_names[0], "ValueError: no ground")]
    main.close()


def test_a_river_line_with_the_lava_flag_is_drawn_as_lava_and_a_normal_one_as_water():
    """The island's river lines carry the River block's ``RenderFlags``; bit 4 is lava (rendering/water.md 1.9a)."""
    from annotoolbox.islandkit.view.desktopground import is_lava

    assert is_lava({"kind": "River", "flags": 15}) and is_lava({"kind": "River", "flags": 6})
    assert not is_lava({"kind": "River", "flags": 3}) and not is_lava({"kind": "River"})  # a normal river
    assert not is_lava({"kind": "Lake", "flags": 15})
