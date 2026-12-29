"""The island editor's Performance switches (island-editor-view "Performance switches"): each reaches the options the
renderer reads and makes the view skip its part, the switches sit in View > Rendering and the choice is kept."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from tests.editor.editorfakes import desktop_window, open_fake_island

from annotoolbox.editor import toolitems
from annotoolbox.editor.desktop import desktopeditor, desktopview
from annotoolbox.islandkit.view import desktoprender
from annotoolbox.islandkit.view.desktoprender import CRenderer, SViewOptions
from annotoolbox.islandkit.widgets import islandview
from annotoolbox.render.gameextras import SSkyParts
from annotoolbox.render.island import desktopsea
from annotoolbox.render.island.desktopgame1800 import CGameIsland1800
from annotoolbox.suite.settings import CSettings

SWITCHES = desktopeditor.PERFORMANCE
OFF = desktopeditor.PERFORMANCE_OFF


class FakeRenderer:
    """What ``CRenderer._water_clock`` reads of the renderer: its clock, the step limit and the held moment."""

    def __init__(self) -> None:
        self._m_clock_s, self._m_clock_at = 0.0, None
        self.m_clock_step_s = desktoprender.CLOCK_STEP_S
        self._m_held_s = None


class FakeMirrorTarget:
    """A framebuffer of the sea's mirror: counts clears and uses."""

    def __init__(self, log: list, name: str) -> None:
        self.log, self.name = log, name

    def use(self) -> None:
        self.log.append(f"use {self.name}")

    def clear(self, *color, depth: float = 1.0) -> None:
        self.log.append(f"clear {self.name}")


class FakeCompositePass:
    """The gamma composite of the mirror: records a draw."""

    def __init__(self, log: list) -> None:
        self.log = log

    def draw(self, *args, **kwargs) -> None:
        self.log.append("gamma draw")


def test_every_switch_is_on_by_default_and_a_held_clock_is_either_the_still_picture_or_the_water_motion_off():
    options = SViewOptions()
    assert all(getattr(options, key) is (key not in OFF) for key in SWITCHES) and not options.is_clock_held
    # the cache's picture differs until the game's own blend is known; the clusters change it and gained nothing
    assert OFF == {"cloud_cache", "distance_clusters"}
    options.waves = False
    assert options.is_clock_held
    options.waves, options.particle_time = True, 3.0
    assert options.is_clock_held
    assert options.sky_parts == SSkyParts(True, True, True, False)  # accumulated over frames as the game does
    assert SViewOptions(clouds=False).sky_parts == SSkyParts(True, False, True, False)
    assert SViewOptions(sky_haze=False).sky_parts == SSkyParts(False, False, True, False)  # no sky, no clouds on it
    parts = SViewOptions(temporal_scattering=False, cloud_cache=True).sky_parts
    assert not parts.is_temporal and parts.is_cache_kept


def test_the_water_clock_is_held_from_the_moment_the_water_motion_goes_off_until_it_is_on_again(monkeypatch):
    now = iter([10.0, 10.05, 10.1, 10.15, 10.2])
    monkeypatch.setattr(desktoprender.time, "monotonic", lambda: next(now))
    renderer, options = FakeRenderer(), SViewOptions()
    clock = lambda: CRenderer._water_clock(renderer, options)  # noqa: E731
    assert clock() == 0.0  # live: the clock starts at the first frame
    options.waves = False
    assert [clock(), clock()] == [pytest.approx(0.05)] * 2  # held at the first frame without waves
    options.waves = True
    assert clock() == pytest.approx(0.15) and renderer._m_held_s is None
    options.particle_time = 5.0
    assert clock() == 5.0  # a still picture's moment wins


def test_the_animation_clock_moves_at_most_a_tenth_of_a_second_a_frame(monkeypatch):
    """A first visit's spike (87 to 300 ms) made the water jump; the game's own clock limits a step to 100 ms."""
    now = iter([1.0, 1.016, 1.3, 1.316, 3.0, 3.2])
    monkeypatch.setattr(desktoprender.time, "monotonic", lambda: next(now))
    renderer, options = FakeRenderer(), SViewOptions()
    clocks = [CRenderer._water_clock(renderer, options) for _ in range(4)]
    assert clocks == pytest.approx([0.0, 0.016, 0.116, 0.132])  # the 284 ms frame moved it by 100 ms
    assert CRenderer._water_clock(renderer, options) == pytest.approx(0.232)  # a long rest: 100 ms again
    renderer.m_clock_step_s = 0.25  # the view's slow redraw rate widens it (``desktopview``)
    assert CRenderer._water_clock(renderer, options) == pytest.approx(0.432)


def test_the_slow_redraw_rate_widens_the_clocks_step_so_the_water_does_not_slow_down():
    view = SimpleNamespace(
        m_opts=SimpleNamespace(idle_rate=True),
        _m_input_at=0.0,
        _m_drawn_at=0.0,
    )
    renderer = SimpleNamespace(m_working=False, m_clock_step_s=0.0)
    desktopview.CIslandControls._due(view, renderer, 100.0)  # no input for long: the idle rate
    assert renderer.m_clock_step_s == islandview.IDLE_CLOCK_STEP_S > desktoprender.CLOCK_STEP_S
    view._m_input_at = 99.9
    desktopview.CIslandControls._due(view, renderer, 100.0)
    assert renderer.m_clock_step_s == desktoprender.CLOCK_STEP_S


def _mirror():
    log: list[str] = []
    own = {
        "fbo": FakeMirrorTarget(log, "mirror"),
        "gamma_fbo": FakeMirrorTarget(log, "gamma"),
        "color": object(),
        "gamma": SimpleNamespace(native="gamma map"),
    }
    sea = SimpleNamespace(
        m_renderer=SimpleNamespace(m_ctx=SimpleNamespace(viewport=None)),
        m_empty_mirror=None,
        _mirror_targets=lambda: own,
        _pass=lambda name, fragment: FakeCompositePass(log),
    )
    targets = {"msaa": FakeMirrorTarget(log, "msaa"), "size": (64, 64)}
    return sea, targets, log


def test_the_reflections_switch_draws_no_mirror_and_clears_the_map_once():
    sea, targets, log = _mirror()
    options = SimpleNamespace(reflections=False)
    for _frame in range(3):
        assert desktopsea.CIslandSea._reflection(sea, None, options, targets) == "gamma map"
    assert log.count("clear mirror") == 1 and log.count("gamma draw") == 1  # no scene pass, one clear for all frames


def test_the_ambient_occlusion_switch_leaves_the_pass_out_and_lets_go_of_the_pre_pass():
    dropped = []
    ssao = SimpleNamespace(m_error="")
    island = SimpleNamespace(
        m_quality=None, m_ssao=ssao, m_frame=SimpleNamespace(drop_prepass=lambda: dropped.append(True))
    )
    assert CGameIsland1800._ambient(island, SViewOptions()) is ssao and not dropped
    assert CGameIsland1800._ambient(island, SViewOptions(ambient_occlusion=False)) is None and dropped


def test_the_view_menu_has_the_performance_switches_and_leaves_out_what_a_game_does_not_have():
    group = [item.id for item in toolitems.ITEMS if item.id.startswith("perf_")]
    assert group == [f"perf_{key}" for key in SWITCHES]
    assert {item.at for item in toolitems.ITEMS if item.id.startswith("perf_") and item.id != "perf_shadows"} == {
        ("view", "rendering", "performance")
    }
    only_2070 = {item.id for item in toolitems.items_for(("anno2070",), set())}
    assert {"perf_shadows", "perf_waves", "perf_reflections"} <= only_2070
    assert not {"perf_sky_haze", "perf_clouds", "perf_temporal_scattering", "perf_cloud_cache",
                "perf_ambient_occlusion"} & only_2070  # fmt: skip
    only_1800 = {item.id for item in toolitems.items_for(("anno1800",), set())}
    assert "perf_ambient_occlusion" in only_1800 and "perf_reflections" not in only_1800


def test_a_switch_reaches_the_view_and_the_settings_and_the_next_island_opens_with_it(tmp_path):
    qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    options = main.m_view.m_opts
    assert all(main.m_actions[f"perf_{key}"].isChecked() is (key not in OFF) for key in SWITCHES) and all(
        getattr(options, key) is (key not in OFF) for key in SWITCHES
    )
    for key in SWITCHES:
        action = main.m_actions[f"perf_{key}"]
        if action.isEnabled() and key not in OFF:
            action.trigger()
        else:  # greyed (the island has nothing of that kind: ``performance_needs``) or off already: the call alone
            doc.set_performance(key, False)
        assert getattr(options, key) is False and not action.isChecked()
    assert main.m_app.m_settings.view_switches == dict.fromkeys(SWITCHES, False)
    assert CSettings.load(main.m_app.m_settings_path).view_switches == dict.fromkeys(SWITCHES, False)  # on disk
    main.m_actions["perf_waves"].trigger()
    assert options.waves is True and main.m_app.m_settings.view_switches["waves"] is True
    main.m_look_actions["shadows"].trigger()  # View > Rendering's entry is the same switch
    assert options.shadows is True and main.m_actions["perf_shadows"].isChecked()
    for key in SWITCHES:
        setattr(options, key, True)
    doc.apply_performance()  # a new island's view takes what the settings keep
    assert [getattr(options, key) for key in SWITCHES] == [True, True, *[False] * (len(SWITCHES) - 2)]  # shadows, waves
    assert [getattr(options, key) for key in SWITCHES] == [True, True] + [False] * (len(SWITCHES) - 2)
    main.close()


def test_a_switch_saved_in_the_settings_window_reaches_the_open_island(tmp_path):
    qt, main = desktop_window(tmp_path)
    open_fake_island(main)
    main.m_app.set_settings({"view_switches": {"shadows": False}})  # what the settings window saves
    main.settings_changed()
    assert main.m_view.m_opts.shadows is False and not main.m_actions["perf_shadows"].isChecked()
    main.close()


def test_a_switch_is_greyed_where_the_island_has_nothing_to_skip(tmp_path):
    qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    needs = doc.performance_needs()
    assert needs == {"sea_mirror": False, "game_sky": False, "game_occlusion": False,
                     "game_foam": False}  # an island of no such game  # fmt: skip
    assert main.m_actions["perf_shadows"].isEnabled() and not main.m_actions["perf_reflections"].isEnabled()
    main.close()


def test_the_wave_foam_layer_reaches_the_view_the_settings_and_the_next_island(tmp_path):
    qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    options, action = main.m_view.m_opts, main.m_actions["layer_foam"]
    assert options.layers["foam"] is True and action.isChecked() and not action.isEnabled()  # no game look here
    doc.set_layer("foam", False)
    assert options.layers["foam"] is False and main.m_app.m_settings.view_switches == {"foam": False}
    assert CSettings.load(main.m_app.m_settings_path).view_switches == {"foam": False}  # on disk
    doc.set_layer("grass", False)  # the other layers are the view's alone
    assert main.m_app.m_settings.view_switches == {"foam": False}
    options.layers["foam"] = True
    doc.apply_performance()  # a new island's view takes what the settings keep
    assert options.layers["foam"] is False
    main.m_app.set_settings({"view_switches": {}})
    doc.apply_performance()
    assert options.layers["foam"] is True
    assert desktopeditor.KEPT_LAYER in desktopeditor.PERFORMANCE_TEXTS and "foam" in desktoprender.LAYERS
    main.close()


def test_the_wave_foam_toggle_is_117s_game_looks_alone():
    assert toolitems.ITEM_GAMES["layer_foam"] == ("anno117",) == desktopeditor.GAME_FOAM_GAMES
    only_2070 = {item.id for item in toolitems.items_for(("anno2070",), set())}
    assert "layer_foam" not in only_2070 and "layer_water" in only_2070


def test_the_view_in_its_own_window_is_a_settings_switch_on_by_default_and_no_view_option():
    assert desktopeditor.is_own_window(SimpleNamespace(view_switches={}))
    assert desktopeditor.is_own_window(SimpleNamespace(view_switches={desktopeditor.OWN_WINDOW: True}))
    assert not desktopeditor.is_own_window(SimpleNamespace(view_switches={desktopeditor.OWN_WINDOW: False}))
    assert desktopeditor.OWN_WINDOW in desktopeditor.PERFORMANCE_TEXTS  # the settings window lists it
    assert desktopeditor.PERFORMANCE_TEXTS[desktopeditor.OWN_WINDOW][2] is True  # and shows it on until turned off
    assert desktopeditor.OWN_WINDOW not in SWITCHES and not hasattr(SViewOptions(), desktopeditor.OWN_WINDOW)


def _doc_with(view, switches: dict):
    settings = SimpleNamespace(view_switches=switches)
    return SimpleNamespace(m_view=view, m_shell=SimpleNamespace(m_app=SimpleNamespace(m_settings=settings)))


def test_vsync_off_and_the_frame_cap_are_settings_switches_off_by_default_that_reach_the_window_view_live():
    for key in (desktopeditor.VSYNC_OFF, desktopeditor.FRAME_CAP):
        assert desktopeditor.PERFORMANCE_TEXTS[key][2] is False  # off by default
        assert key not in SWITCHES and not hasattr(SViewOptions(), key)
    asked: list = []
    view = SimpleNamespace(m_opts=SViewOptions(), update=lambda: None, set_pacing=lambda *args: asked.append(args))
    desktopeditor.CIslandDoc.apply_performance(_doc_with(view, {}))
    assert asked == [(False, 0.0)]
    asked.clear()
    switches = {desktopeditor.VSYNC_OFF: True, desktopeditor.FRAME_CAP: True}
    desktopeditor.CIslandDoc.apply_performance(_doc_with(view, switches))
    assert asked == [(True, desktopeditor.rhiwindow.FRAME_CAP_FPS)]
    plain = SimpleNamespace(m_opts=SViewOptions(), update=lambda: None)  # a widget view has no pacing to set
    desktopeditor.CIslandDoc.apply_performance(_doc_with(plain, switches))


def test_the_frame_rate_label_says_when_the_window_is_gpu_bound():
    from annotoolbox.editor.desktop.desktoprhiview import CWindowIslandView3D

    pacing = SimpleNamespace(is_gpu_bound=lambda: True, median_wait_ms=lambda: 7.84)
    assert desktopview.CIslandControls.pacing_note(SimpleNamespace()) == ""  # the widget views say nothing
    assert "7.8" in CWindowIslandView3D.pacing_note(SimpleNamespace(m_pacing=pacing))
    pacing = SimpleNamespace(is_gpu_bound=lambda: False, median_wait_ms=lambda: 0.1)
    assert CWindowIslandView3D.pacing_note(SimpleNamespace(m_pacing=pacing)) == ""
