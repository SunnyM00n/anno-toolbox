"""The rendering options per game (``render.nativelook``): the game's own shaders as the default where its compiler
and backend are there, our looks as the fallback, a look that cannot draw greyed out with its reason, the backend a
look needs, the frame's switches, the choice kept per game; the setting "Hardware acceleration" (a software
adapter draws the same picture, in a child process; skipped without a Direct3D 12 device)."""

from __future__ import annotations

import functools
import os
from dataclasses import replace

import pytest

from annotoolbox.infra import gpuinfo
from annotoolbox.infra.i18n import tr
from annotoolbox.render import nativelook as nl

DXC = nl.SFound("DXC 1.8.2405 (the game's)")
NONE = nl.SFound(why="no DXC found")
ALL = {"gl", "d3d12", "d3d11", "opengl"}


def test_the_games_own_shaders_are_the_default_where_they_can_draw():
    o = nl.options("anno117", DXC, ALL)
    assert o.look == nl.NATIVE and o.backend == "d3d12" and o.needed == "d3d12"
    assert o.look_option(nl.NATIVE).enabled and "DXC" in o.look_option(nl.NATIVE).label
    assert {x.key for x in o.looks} == {nl.NATIVE, nl.PLAIN}
    assert o.compiler.startswith("DXC")
    fxc = nl.options("anno2070", nl.SFound("FXC 9.29"), ALL)
    assert fxc.look == nl.NATIVE and fxc.backend == "d3d11"  # FXC's DXBC runs on Direct3D 11
    forward = nl.options("anno2205", nl.SFound("FXC 6.3"), ALL)
    assert forward.look == nl.NATIVE and forward.backend == "d3d11" and forward.look_option(nl.NATIVE).enabled


def test_each_game_names_the_pass_that_draws_it_and_the_exe_version_is_read_from_the_install(tmp_path, monkeypatch):
    assert nl.GAMES["anno117"].pass_class == "render.gamepass:CGamePass"
    assert nl.GAMES["anno2070"].pass_class == "render.fxcpass:CFxcPass"
    assert nl.GAMES["anno2205"].pass_class == "render.forwardpass:CForwardPass"
    assert nl.GAMES["anno1800"].pass_class == "render.forwardpass:CForwardPass1800"
    assert nl.GAMES["anno1404"].pass_class == "render.fxcpass1404:CFxcPass1404"
    assert nl.GAMES["anno1701"].pass_class == "render.fxcpass1701:CFxcPass1701"
    assert nl.exe_version(None) == "" and nl.exe_version(tmp_path) == ""
    if os.name == "nt":
        import sys

        from annotoolbox.infra import com

        # an empty stand-in, its version read off this Python: a copied program in a temp folder draws the virus
        # scanner (CONTRIBUTING "Files the tests write"); test_com reads a real program's version
        (tmp_path / "Bin" / "Win64").mkdir(parents=True)
        (tmp_path / "Bin" / "Win64" / "Anno117.exe").write_bytes(b"")
        real = com.file_version
        monkeypatch.setattr(
            com, "file_version", lambda path: real(sys.executable) if path.name == "Anno117.exe" else ""
        )
        assert nl.exe_version(tmp_path).startswith("Anno117.exe 3.")


def test_a_missing_compiler_or_backend_falls_back_to_our_look_with_the_reason(monkeypatch):
    from dataclasses import replace

    monkeypatch.setattr(nl, "direct3d_here", lambda: True)  # the Windows behaviour (CI runs on Linux)
    o = nl.options("anno117", NONE, ALL)
    native = o.look_option(nl.NATIVE)
    assert not native.enabled and native.why == "no DXC found"
    assert o.look == nl.PLAIN and o.backend == "gl"  # our plain look on our own default device
    o = nl.options("anno117", DXC, {"gl", "opengl"})
    assert not o.look_option(nl.NATIVE).enabled and "d3d12" in o.look_option(nl.NATIVE).why
    monkeypatch.setitem(nl.GAMES, "anno1701", replace(nl.GAMES["anno1701"], is_built=False))
    unbuilt = nl.options("anno1701", nl.SFound("FXC"), ALL)
    assert unbuilt.look == "editor" and nl.NOT_YET in unbuilt.look_option(nl.NATIVE).why
    assert nl.options("anno2070", NONE, ALL).look == nl.PLAIN  # every game's fallback is the plain look
    assert [o.key for o in nl.options("anno2070", NONE, ALL).looks] == [nl.NATIVE, nl.PLAIN]  # no imitations offered
    assert nl.options("anno117", DXC, ALL, nl.SChoice(look="game")).look == nl.NATIVE  # a look no longer offered


def test_the_choice_is_kept_per_game_and_applied_where_it_still_can():
    rendering: dict = {}
    nl.SChoice(look="editor", backend="opengl", features={"shadows": False}).store(rendering, "anno117")
    choice = nl.SChoice.of(rendering, "anno117")
    o = nl.options("anno117", DXC, ALL, choice)
    assert o.look == "editor" and o.backend == "opengl"
    assert nl.SChoice.of(rendering, "anno2070") == nl.SChoice()  # another game keeps its own
    # a remembered native look whose compiler went away falls back; a backend override cannot move DXIL off D3D12
    assert nl.options("anno117", NONE, ALL, nl.SChoice(look=nl.NATIVE)).look == nl.PLAIN
    o = nl.options("anno117", DXC, ALL, nl.SChoice(look=nl.NATIVE, backend="d3d11"))
    assert o.backend == "d3d12"


def _post_not_yet(monkeypatch) -> None:
    """117's path with one part not drawn (every part draws since 2026-11-09): the post chain greyed out."""
    from dataclasses import replace

    g = nl.GAMES["anno117"]
    monkeypatch.setitem(nl.GAMES, "anno117", replace(g, features={**g.features, "post": nl.NOT_YET}))


def test_a_settings_file_edited_by_hand_keeps_nothing_it_cannot_read():
    for raw in ("editor", ["shaders"], 3, None, {"look": "shaders", "features": ["sky"]}):
        choice = nl.SChoice.of({"anno117": raw}, "anno117")
        assert choice.features == {} and choice.backend == ""
    assert nl.SChoice.of({"anno117": {"look": "shaders", "features": {"sky": False}}}, "anno117").features == {
        "sky": False
    }


def test_the_frames_parts_are_switches_where_the_path_draws_them(monkeypatch):
    _post_not_yet(monkeypatch)
    o = nl.options("anno117", DXC, ALL, nl.SChoice(features={"lights": False}))
    shadows = next(f for f in o.features if f.key == "shadows")
    assert shadows.enabled and shadows.is_on and o.on("shadows")
    assert not o.on("lights")  # switched off by the user
    post = next(f for f in o.features if f.key == "post")
    assert not post.enabled and post.status == nl.NOT_YET  # greyed out: not reproduced yet
    ours = nl.options("anno117", DXC, ALL, nl.SChoice(look="editor"))
    assert not any(f.enabled for f in ours.features)  # only the game's own shaders have them


def test_the_texts_a_view_shows_are_in_the_interface_language(monkeypatch):
    monkeypatch.setattr(nl, "direct3d_here", lambda: True)  # the Windows behaviour (CI runs on Linux)
    """tool-suite.md 25: a look's label, why it is greyed out, a part's reason, the compiler's source and the adapter
    come from the language files; a part's ``status`` stays the key the code compares."""
    from dataclasses import replace

    from annotoolbox.infra import i18n

    def shown() -> list[str]:
        o = nl.options("anno2205", nl.SFound("FXC"), {"gl"})
        plain = nl.options("anno2205", nl.SFound("FXC"), ALL, nl.SChoice(look=nl.PLAIN))
        ssr = next(f for f in nl.options("anno2205", nl.SFound("FXC"), ALL).features if f.key == "ssr")
        assert (
            ssr.status == nl.RIVERS_2205 and plain.features[0].status == nl.ONLY_NATIVE
        )  # keys, whatever the language
        return [
            o.look_option(nl.NATIVE).label, o.look_option(nl.NATIVE).why, o.look_option(nl.PLAIN).label,
            ssr.status_text, plain.features[0].status_text, nl.native_label("other"),
            nl.options("other", NONE, ALL).look_option(nl.NATIVE).why, nl.options("anno117", nl.SFound(), ALL).looks[0].why,
            nl.find_compiler("other", None).why, nl.SAdapter("GPU", False, "d3d11", "12_1").text(),
            nl.SAdapter("WARP", True, "d3d12").text(), nl.status_text(nl.YES), nl.status_text("a state without a text"),
        ]  # fmt: skip

    english = shown()
    assert english == [
        "Anno 2205's own shaders (FXC, Direct3D 11)", tr("common.needs_backend_cannot_draw", backend="d3d11"),
        tr("common.our_plain_look"), tr("common.game_traces_rivers_lakes_only"), tr("common.only_with_games_own_shaders"),
        tr("common.games_own_shaders"), tr("common.game_no_shaders_viewer_reads"),
        tr("common.shader_compiler_not_found"), tr("common.no_own_shaders_drawn_game"),
        "GPU (hardware, d3d11, 12_1)", "WARP (software, d3d12)", "yes", "a state without a text",
    ]  # fmt: skip
    assert nl.options("anno2070", nl.SFound("FXC"), ALL).note.startswith(
        "its Direct3D 11 path (shader model 5), deferred"
    )
    assert nl.options("anno117", DXC, ALL).note == ""
    monkeypatch.setitem(nl.GAMES, "anno1701", replace(nl.GAMES["anno1701"], is_built=False))
    why = nl.options("anno1701", nl.SFound("FXC"), ALL).look_option(nl.NATIVE).why
    assert why.startswith("Anno 1701's own shaders: not yet (its Direct3D 9 effects") and why.endswith("turned on)")
    monkeypatch.setitem(nl.GAMES, "anno1701", replace(nl.GAMES["anno1701"], is_built=False, note=""))
    assert nl.options("anno1701", nl.SFound("FXC"), ALL).look_option(nl.NATIVE).why == nl.NOT_YET == "not yet"
    i18n.use("de")
    german = shown()
    assert german[:3] == ["Die Shader von Anno 2205 (FXC, Direct3D 11)",
                          tr("common.needs_backend_cannot_draw", backend="d3d11"),
                          tr("common.our_plain_look")]  # fmt: skip
    assert all(a != b for a, b in zip(english[:-2], german[:-2], strict=True)) and german[-2:] == english[-2:]
    assert nl.options("anno2070", nl.SFound("FXC"), ALL).note.startswith("sein Direct3D-11-Pfad") and not i18n.missing()


def test_the_adapters_support_is_probed_once_and_its_ray_tracing_said_unused(monkeypatch):
    from types import SimpleNamespace

    from annotoolbox.infra import i18n

    probes = []
    found = SimpleNamespace(ray_tracing="1.1", text=lambda: "feature level 12_2, ray tracing tier 1.1")
    monkeypatch.setattr(gpuinfo, "probe", lambda: probes.append(1) or found)
    monkeypatch.setattr(nl, "_probed", functools.cache(lambda: gpuinfo.probe()))
    support = "feature level 12_2, ray tracing tier 1.1"
    assert nl.gpu_support() == tr("common.support_ray_tracing_not_used", support=support)
    i18n.use("de")
    assert (
        nl.gpu_support() == tr("common.support_ray_tracing_not_used", support=support) and len(probes) == 1
    )  # asked once, said in the language in use
    found.ray_tracing = ""
    assert nl.gpu_support() == "feature level 12_2, ray tracing tier 1.1"


def test_the_adapters_support_is_said_in_the_interface_language():
    from annotoolbox.infra import i18n

    both, none = gpuinfo.SSupport("12_2", "1.1"), gpuinfo.SSupport("11_0")
    assert both.text() == "feature level 12_2, ray tracing tier 1.1"
    assert (
        none.text() == "feature level 11_0, no ray tracing" and gpuinfo.SSupport(why="no device").text() == "no device"
    )
    i18n.use("de")
    assert both.text() == "Feature-Level 12_2, Raytracing-Stufe 1.1"
    assert none.text() == "Feature-Level 11_0, kein Raytracing" and not i18n.missing()


def test_every_part_a_game_lists_as_drawn_is_a_switch_its_pass_reads():
    """The table is the menu: a part offered as a switch must be one the game's pass (or its bases) turns off, and
    the forward games' shadows, sky cubes and blended pass, drawn since 2026-11-10/12, are offered (R7)."""
    import importlib
    import inspect

    pytest.importorskip("PySide6")
    for key, game in nl.GAMES.items():
        module, name = game.pass_class.split(":")
        cls = getattr(importlib.import_module(f"annotoolbox.{module}"), name)
        modules = {c.__module__ for c in cls.__mro__ if c.__module__.startswith("annotoolbox")}
        text = "".join(inspect.getsource(importlib.import_module(m)) for m in modules)
        for part, state in game.features.items():
            if state == nl.YES:
                assert f'"{part}"' in text, f"{key}: {part} is offered, its pass does not read the switch"
    for key in ("anno1800", "anno2205"):
        assert all(nl.GAMES[key].features[p] == nl.YES for p in ("shadows", "sky", "lights", "transparent"))


def test_hardware_acceleration_off_asks_qt_for_a_software_adapter():
    assert nl.hardware_env(True) == {}
    assert nl.hardware_env(False) == {nl.SOFTWARE_ENV: "1"}
    before = os.environ.get(nl.SOFTWARE_ENV)
    try:
        nl.apply_hardware(False)
        assert os.environ[nl.SOFTWARE_ENV] == "1"
        nl.apply_hardware(True)
        assert nl.SOFTWARE_ENV not in os.environ
    finally:
        os.environ.pop(nl.SOFTWARE_ENV, None)
        if before is not None:
            os.environ[nl.SOFTWARE_ENV] = before


SOFTWARE_FRAME = """
import json, os, sys, tempfile
from pathlib import Path
import numpy as np
from PySide6.QtWidgets import QApplication
import tests.viewer.viewerfakes as tv
from annotoolbox.render import nativelook, rhiview
from annotoolbox.modelkit import modelscene
from annotoolbox.modelkit.modelfiles import CModelFiles
from annotoolbox.modelkit.modelrender import SViewState
from annotoolbox.modelkit.widgets.modelview import rhi_picture
nativelook.apply_hardware(sys.argv[1] == "hw")
app = QApplication([])
class Probe(rhiview.CRhiView):
    def draw(self, ctx, screen, size_px):
        self.adapter = nativelook.adapter_of(ctx.m_rhi)
p = Probe("d3d12")
p.picture(8, 8)
with tempfile.TemporaryDirectory() as tmp:
    game = tv.viewer_game.__wrapped__(Path(tmp))
    scene = modelscene.build(game, tv.VIEWER_HOUSE_CFG, "anno117")
    img = rhi_picture(CModelFiles(game), scene, SViewState(look="editor", time=0.5, particles=False), (96, 64), "d3d12")
px = np.array([[img.pixelColor(x, y).getRgb()[:3] for x in range(96)] for y in range(64)], float)
np.save(sys.argv[2], px)
print(json.dumps({"software": p.adapter.is_software, "name": p.adapter.name}))
"""


@pytest.mark.slow
@pytest.mark.gpu
def test_a_software_adapter_draws_the_same_picture(tmp_path):
    import numpy as np
    from tests.render.renderfakes import ROOT, render_backends

    if "d3d12" not in render_backends():
        pytest.skip("no Direct3D 12 device")
    import json
    import subprocess
    import sys

    paths = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]
    env = {**os.environ, "QT_QPA_PLATFORM": "windows", "PYTHONPATH": os.pathsep.join(paths)}
    env.pop(nl.SOFTWARE_ENV, None)
    got = {}
    for mode in ("hw", "sw"):
        out = tmp_path / f"{mode}.npy"
        done = subprocess.run([sys.executable, "-c", SOFTWARE_FRAME, mode, str(out)], capture_output=True, text=True,
                              env=env, cwd=ROOT, timeout=300)  # fmt: skip
        lines = [ln for ln in done.stdout.splitlines() if ln.startswith("{")]
        if done.returncode != 0 or not lines:
            if mode == "sw":
                pytest.skip(f"no software adapter here: {done.stderr[-300:]}")
            raise AssertionError(done.stderr[-3000:])
        got[mode] = (json.loads(lines[-1]), np.load(out))
    assert not got["hw"][0]["software"] or "Basic Render" in got["hw"][0]["name"]
    assert got["sw"][0]["software"], got["sw"][0]
    diff = float(np.abs(got["hw"][1] - got["sw"][1]).mean())
    assert got["hw"][1].std() > 1.0 and diff < 3.0, diff  # the same picture within rasterisation differences


def _menu_117(monkeypatch, has_direct3d: bool):
    """117's Rendering menu, its compiler found, on a system with or without Direct3D whatever the test runs on; the
    window, what the menu set in its view and the devices it asked for."""
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from PySide6.QtWidgets import QApplication, QMenu

    from annotoolbox.modelkit.widgets import renderingmenu
    from annotoolbox.render import rhiview
    from annotoolbox.suite.settings import CSettings

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(nl, "find_compiler", lambda game, folder: DXC)
    monkeypatch.setattr(nl, "exe_version", lambda folder: "Anno117.exe 1.0")
    monkeypatch.setattr(nl, "direct3d_here", lambda: has_direct3d)
    monkeypatch.setattr(rhiview, "direct3d_here", lambda: has_direct3d)  # imported there by name
    backends = ["gl", "d3d12", "d3d11", "opengl"] if has_direct3d else ["gl", "opengl"]
    monkeypatch.setattr(rhiview, "offered", lambda has_opengl=True: backends)
    changes, devices = [], []
    window = SimpleNamespace(
        m_tree=SimpleNamespace(m_game="anno117", m_folder=None), m_settings=CSettings(), m_is_gl_host=False,
        m_model=SimpleNamespace(m_backend="d3d12" if has_direct3d else "gl"),
        set_state_quietly=lambda **c: changes.append(c),
        set_renderer=lambda name, should_remember=True: devices.append(name), statusBar=lambda: None,
    )  # fmt: skip
    return renderingmenu.CRenderingMenu(window, QMenu()), window, changes, devices


def test_the_rendering_menu_lists_the_games_looks_and_keeps_the_choice(monkeypatch):
    _post_not_yet(monkeypatch)
    menu, window, changes, devices = _menu_117(monkeypatch, has_direct3d=True)
    menu.apply()
    assert changes[-1]["look"] == nl.NATIVE and changes[-1]["switches"]["shadows"] and not devices
    menu.rebuild()
    texts = [a.text() for a in menu.m_menu.actions()]
    assert (
        texts[0].startswith("Anno 117's own shaders")
        and tr("viewer.compiler_name", name="DXC 1.8.2405 (the game's)") in texts
    )
    post = next(a for a in menu.m_menu.actions() if a.text().startswith(tr("common.post_chain_tone_map_grade")))
    assert not post.isEnabled() and nl.NOT_YET in post.text()  # greyed out with why
    editor = next(a for a in menu.m_menu.actions() if a.text() == tr("common.our_plain_look"))
    editor.trigger()
    assert window.m_settings.rendering["anno117"]["look"] == "editor" and changes[-1]["look"] == "editor"
    assert devices[-1] == "gl"  # our look on our own default device


def test_without_direct3d_the_rendering_menu_greys_the_games_look_out_and_draws_ours(monkeypatch):
    """viewer.md "The renderer": a look that cannot draw is listed with its reason, and ours is the fallback."""
    from annotoolbox.infra.i18n import tr

    menu, window, changes, devices = _menu_117(monkeypatch, has_direct3d=False)
    nl.SChoice(look=nl.NATIVE).store(window.m_settings.rendering, "anno117")  # kept by a Windows settings file
    menu.apply()
    assert changes[-1]["look"] == nl.PLAIN and not devices
    menu.rebuild()
    native, plain = menu.m_menu.actions()[:2]
    assert native.text().startswith("Anno 117's own shaders") and tr("common.game_look_windows_only") in native.text()
    assert not native.isEnabled() and not native.isChecked() and plain.isEnabled() and plain.isChecked()
    assert window.m_settings.rendering["anno117"]["look"] == nl.NATIVE  # the choice stays for a system that can


def test_the_rendering_quality_menu_keeps_the_preset_per_game_and_hands_it_to_the_view(qt, monkeypatch):
    """quality.md "What 1800's path needs": View > Rendering > Rendering quality for 117 and 1800 (default Medium,
    none for the older games); the preset's effect switches take parts out, its scale and shadow size reach 1800's
    forward frame."""
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from PySide6.QtWidgets import QMenu

    from annotoolbox.modelkit.widgets import renderingmenu
    from annotoolbox.render import forwardpass, quality
    from annotoolbox.suite.settings import CSettings

    monkeypatch.setattr(nl, "find_compiler", lambda game, folder: nl.SFound("FXC 10.0"))
    monkeypatch.setattr(nl, "exe_version", lambda folder: "")
    changes = []
    window = SimpleNamespace(
        m_tree=SimpleNamespace(m_game="anno1800", m_folder=None), m_settings=CSettings(), m_is_gl_host=False,
        m_model=SimpleNamespace(m_backend="d3d11"), set_state_quietly=lambda **c: changes.append(c),
        set_renderer=lambda name, should_remember=True: None, statusBar=lambda: None,
    )  # fmt: skip
    menu = renderingmenu.CRenderingMenu(window, QMenu())
    menu._m_backends = {"gl", "d3d11"}
    menu.apply()
    assert changes[-1]["quality"].preset == quality.DEFAULT == "Medium"
    menu.rebuild()
    sub = next(a.menu() for a in menu.m_menu.actions() if a.menu() is not None and a.text() == "Rendering quality")
    low = next(a for a in sub.actions() if a.text() == "Low")
    low.trigger()
    q = changes[-1]["quality"]
    assert window.m_settings.quality == {"anno1800": "Low"} and q.preset == "Low"
    off = nl.with_quality({"shadows": True}, q)
    assert off["clouds"] is False and off["atmosphere"] is False and off["eye"] is False and off["shadows"]
    assert nl.with_quality({"post": False}, None) == {"post": False}  # no quality: the view's switches alone
    scaled = replace(q, render_scale=0.6)  # a Custom render scale: the game's presets keep the resolution
    assert forwardpass.drawn_size((1000, 500), scaled) == (600, 300) and forwardpass.shadow_quality(q) == (2048, 2)
    assert forwardpass.drawn_size((1000, 500), None) == (1000, 500) and forwardpass.shadow_quality(None) == (None, 4)
    window.m_tree = SimpleNamespace(m_game="anno2070", m_folder=None)
    menu.apply()
    assert changes[-1]["quality"] is None  # the older games draw at their best


def test_the_viewers_maps_lose_the_levels_the_rendering_quality_drops():
    """quality.md "How the Texture level works": Low drops two levels of a map, under the viewer's own cap of 1024; no
    quality, or the top level's none, leaves the viewer's cap."""
    import struct
    from types import SimpleNamespace

    from annotoolbox.modelkit.modelfiles import CModelFiles

    side, levels = 2048, 12
    head = struct.pack("<4sIIIIIII", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000, side, side, 8, 0, levels)
    head += bytes(44) + struct.pack("<II4s5I", 32, 0x4, b"DXT1", 0, 0, 0, 0, 0)
    head += struct.pack("<5I", 0x1000 | 0x400008, 0, 0, 0, 0)
    body = b"".join(bytes(8) * max(1, (side >> k) // 4) ** 2 for k in range(levels))
    files = CModelFiles(SimpleNamespace(read=lambda path: head + body))
    assert files.texture("a.dds")[:2] == (1024, 1024)
    assert files.texture("a.dds", 2)[:2] == (512, 512) and files.texture("a.dds", 0)[:2] == (1024, 1024)
    assert files.texture("a.dds", 1)[:2] == (1024, 1024)  # one level less is 1024: the viewer's own cap
