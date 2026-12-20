"""``uiengine/animationrun``: what a file's opening starts and what the animations', event tracks' and Timers'
events then do to what it shows, in the design view and in Play mode, on synthetic widget files."""

from __future__ import annotations

import uuid

from tests.uiedit.uieditfakes import GEN, IMAGE, SCHEMA, image_file, image_node, root_node, ui_file_bytes
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.infra.i18n import tr
from annotoolbox.sources import gametree
from annotoolbox.uiengine import (
    animationclock,
    animations,
    layout,
    playstate,
    scopevalues,
    uifiles,
    viewmodels,
)

KEY = str(uuid.uuid5(uuid.NAMESPACE_URL, "run"))
TIMER_GUID = "e06a13a2-1d7a-4486-a3d2-4880d214b1e3"
ADDED, VISIBLE, ALPHA = (phoenixedit.BUILTIN[name] for name in ("AddedToScene", "Visible", "AlphaTint"))
EVENT_TO_FALSE = "130e634e"
TIMER_UID = 61


def _animation(wf, name: str, tracks: list[tuple[int, float, float]], seconds: float = 0.5):
    """An animation ``name`` with a linear track per (target end, from, to); returns an end for one of its actions."""
    anim = phoenixedit.new_object(
        SCHEMA, "b03e911f", guid=uuid.uuid5(uuid.NAMESPACE_URL, f"run-{name}").bytes_le, versions=VERSIONS
    )
    phoenixedit.set_name(anim, name)
    phoenixedit.set_field(anim, "FrameRate", 60)
    phoenixedit.set_field(anim, "Duration", int(seconds * 60))
    built = []
    for end, start, finish in tracks:
        track = phoenixedit.new_object(SCHEMA, "e613cfd0", versions=VERSIONS)
        phoenixedit.set_field(track, "AnimatedPropertyIndex", end)
        keys = []
        for time_s, value in ((0.0, start), (seconds, finish)):
            key = phoenixedit.new_object(SCHEMA, "32f7d270", versions=VERSIONS)
            phoenixedit.set_field(key, "Time", time_s)
            phoenixedit.set_field(key, "Value", value)
            phoenixedit.set_field(key, animations.INTERPOLATOR, 1)
            keys.append(key)
        phoenixedit.set_objects(track, "Track", keys)
        built.append(track)
    phoenixedit.set_objects(anim, "Tracks", built)

    def action(uid: int) -> tuple:
        end = wf.end(2, [uid])
        item = phoenixedit.objects(wf.m_data_objects[-1], "15a30137")[0]
        phoenixedit.set_raw(item, "b25f63de", phoenix.ref_bytes(phoenixedit.INSTANCE_REF, anim["guid"]))
        wf._m_data_object_index.pop(2)  # the next animation has a data object of its own
        return end

    return anim, action


def _files(tmp_path, build) -> tuple:
    """The widget file ``build(wf, root)`` fills (it returns the animations), written and opened."""
    root = root_node(KEY)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    found = build(wf, root)
    phoenixedit.set_objects(root, "AnimationInstances", found)
    wf.finish("run")
    folder = tmp_path / "game" / GEN
    folder.mkdir(parents=True)
    (folder / KEY).write_bytes(ui_file_bytes("WI", root))
    (folder / IMAGE).write_bytes(image_file())
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    return files, layout.CContext(files, viewmodels.CSamples())


def _panels(frame) -> list:
    return [item for item in frame.items if item.kind == "image"]


def _fade_then_hide(wf, _root) -> list:
    """A panel faded out as the file opens, then hidden by the animation's Completed event."""
    panel = wf.add_instance(image_node("Panel"))
    alpha = wf.end(panel, [ALPHA])  # end 0
    out, action = _animation(wf, "Out", [(0, 1.0, 0.0)])
    wf.bind(wf.end(None, [ADDED]), action(animationclock.START))
    wf.bind(action(animationclock.COMPLETED), wf.end(panel, [VISIBLE]), EVENT_TO_FALSE)
    wf.bind(wf.end(None, [0x21000099]), alpha)  # keeps end 0 in use
    return [out]


def test_a_fade_out_followed_by_a_hide_ends_hidden_in_the_design_view(tmp_path):
    files, ctx = _files(tmp_path, _fade_then_hide)
    assert _panels(layout.place(KEY, files.root(KEY), ctx)) == []


def test_completion_starts_the_next_animation_and_a_stop_holds_the_other(tmp_path):
    def build(wf, _root) -> list:
        panel = wf.add_instance(image_node("Panel"))
        alpha = wf.end(panel, [ALPHA])  # end 0
        first, first_action = _animation(wf, "First", [(0, 1.0, 0.8)])
        second, second_action = _animation(wf, "Second", [(0, 0.8, 0.5)])
        wf.bind(wf.end(None, [ADDED]), first_action(animationclock.START))
        wf.bind(first_action(animationclock.COMPLETED), second_action(animationclock.START))
        wf.bind(second_action(animationclock.STARTED), second_action(animationclock.STOP))  # holds at its first key
        wf.bind(wf.end(None, [0x21000099]), alpha)
        return [first, second]

    files, ctx = _files(tmp_path, build)
    (item,) = _panels(layout.place(KEY, files.root(KEY), ctx))
    assert round(item.alpha, 2) == 0.8


def test_a_reset_that_a_game_event_undoes_leaves_the_design_view_shown(tmp_path):
    """The opening sets alpha 0; a show animation a game value starts has not run: the panel is shown."""

    def build(wf, _root) -> list:
        panel = wf.add_instance(image_node("Panel"))
        alpha = wf.end(panel, [ALPHA])
        reset, reset_action = _animation(wf, "Default", [(0, 0.0, 0.0)])
        show, show_action = _animation(wf, "In", [(0, 0.0, 1.0)])
        wf.bind(wf.end(None, [ADDED]), reset_action(animationclock.START))
        wf.bind(wf.end(None, [0x21000098]), show_action(animationclock.START))
        wf.bind(wf.end(None, [0x21000099]), alpha)
        return [reset, show]

    files, ctx = _files(tmp_path, build)
    (item,) = _panels(layout.place(KEY, files.root(KEY), ctx))
    assert item.alpha == 1.0


def test_the_scenes_show_event_runs_after_the_opening_reset_without_game_data(tmp_path):
    """A scene settings file resets at ``AddedToScene`` and grows with the scene's ``ShowSingle`` event: the event is
    the engine's own, known without the installed game's data. It was not, so the mask stayed at the reset's 0."""

    def build(wf, _root) -> list:
        panel = wf.add_instance(image_node("Panel"))
        across = wf.end(panel, [phoenixedit.BUILTIN["Position"]], 2)  # end 0
        reset, reset_action = _animation(wf, "Default", [(0, 0.0, 0.0)], 1 / 60)
        show, show_action = _animation(wf, "OpeningAnim", [(0, 0.0, 100.0)])
        wf.bind(wf.end(None, [ADDED]), reset_action(animationclock.START))
        wf.bind(wf.end(None, [0x1242AD46, 0x29D43DA4]), show_action(animationclock.START))  # ShowSingle
        wf.bind(wf.end(None, [0x21000099]), across)
        return [reset, show]

    files, ctx = _files(tmp_path, build)
    (item,) = _panels(layout.place(KEY, files.root(KEY), ctx))
    assert item.matrix[4] == 100.0


def test_a_reset_to_an_entrances_start_that_the_game_starts_leaves_the_widget_where_it_ends(tmp_path):
    """A panel's ``Anim_Default`` puts it at the start of its ``Anim_In``, which nothing in the file starts (the game
    does): the running game holds it where ``Anim_In`` ends, the stored place; the reset left it 100 off."""

    def build(wf, _root) -> list:
        panel = wf.add_instance(image_node("Panel"))
        across = wf.end(panel, [phoenixedit.BUILTIN["Position"]], 2)  # end 0
        reset, reset_action = _animation(wf, "Anim_Default", [(0, -100.0, -100.0)], 1 / 60)
        entrance, _ = _animation(wf, "Anim_In", [(0, -100.0, 0.0)])
        wf.bind(wf.end(None, [ADDED]), reset_action(animationclock.START))
        wf.bind(wf.end(None, [0x21000099]), across)
        return [reset, entrance]

    files, ctx = _files(tmp_path, build)
    (item,) = _panels(layout.place(KEY, files.root(KEY), ctx))
    assert item.matrix[4] == 0.0


def _timed(wf, _root) -> list:
    """A Timer on the panel, started as the file opens, whose Completed hides it."""
    panel = image_node("Panel")
    phoenixedit.set_objects(panel, "Components", [phoenixedit.component(
        SCHEMA, TIMER_GUID, "Timer", TIMER_UID, VERSIONS)])  # fmt: skip
    wf.add_instance(panel)
    wf.bind(wf.end(None, [ADDED]), wf.end(panel, [TIMER_UID, animationclock.TIMER_START]))
    done = wf.end(panel, [TIMER_UID, animationclock.TIMER_COMPLETED])
    wf.bind(done, wf.end(panel, [VISIBLE]), EVENT_TO_FALSE)
    return []


def test_a_timers_completion_runs_its_bindings_in_the_design_view(tmp_path):
    files, ctx = _files(tmp_path, _timed)
    assert _panels(layout.place(KEY, files.root(KEY), ctx)) == []


def test_play_mode_hides_the_panel_only_once_the_animation_has_completed(tmp_path):
    pointer = (71, 0x70993B24)  # a mouse handler's OnMouseEnter on the widget itself

    def build(wf, root) -> list:
        panel = wf.add_instance(image_node("Panel"))
        alpha = wf.end(panel, [ALPHA])
        out, action = _animation(wf, "Out", [(0, 1.0, 0.0)], seconds=1.0)
        wf.bind(wf.end(None, list(pointer)), action(animationclock.START))
        wf.bind(action(animationclock.COMPLETED), wf.end(panel, [VISIBLE]), EVENT_TO_FALSE)
        wf.bind(wf.end(None, [0x21000099]), alpha)
        return [out]

    files, ctx = _files(tmp_path, build)
    state = playstate.CPlayState()
    state.m_passing = {(): {pointer: True}}
    alphas = []
    for age in (0.5, 1.0):
        ctx.m_play = state.trees(KEY, {(): age})
        alphas.append([round(item.alpha, 2) for item in _panels(layout.place(KEY, files.root(KEY), ctx))])
    assert alphas == [[0.5], []]


def test_play_mode_notes_a_chain_of_animations_that_never_ends(tmp_path):
    pointer = (71, 0x70993B24)

    def build(wf, _root) -> list:
        panel = wf.add_instance(image_node("Panel"))
        alpha = wf.end(panel, [ALPHA])
        loop, action = _animation(wf, "Loop", [(0, 1.0, 1.0)], seconds=0.0)
        wf.bind(wf.end(None, list(pointer)), action(animationclock.START))
        wf.bind(action(animationclock.COMPLETED), action(animationclock.START))
        wf.bind(wf.end(None, [0x21000099]), alpha)
        return [loop]

    files, ctx = _files(tmp_path, build)
    state = playstate.CPlayState()
    state.m_passing = {(): {pointer: True}}
    ctx.m_play = state.trees(KEY, {(): 1.0})
    notes = layout.place(KEY, files.root(KEY), ctx).notes
    assert tr("ui.animation_events_cut_off", n=animationclock.MAX_EVENTS, name=KEY) in notes


def test_the_scopevalues_start_is_the_animations_start_action():
    assert scopevalues.START == animationclock.START
