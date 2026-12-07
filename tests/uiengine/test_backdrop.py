"""The backdrop a scene asks for: which request counts, which blur and darken scenes go under it, and how the darken level
reaches the blocker widget that gives how dark each level is."""

from __future__ import annotations

import uuid

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import arrange_files, picture_node, root_node, template_container
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.formats import phoenixedit
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import backdrop, layout, playinput, scenestack
from annotoolbox.uiengine import elements as ui_elements
from annotoolbox.uiengine.components import backgroundhint as b

CONTROLLER = 9
BLOCKER, SCENE = str(uuid.uuid5(uuid.NAMESPACE_URL, "blocker")), str(uuid.uuid5(uuid.NAMESPACE_URL, "scene"))
UNDER_THIS, UNDER_LAST, INVALID = 0x5675499D, 0x5FE2A205, b.INVALID
LEVEL3 = 0x5F03B5A8


def asking(name: str, darken: int = INVALID, level: int = b.NO_LEVEL, blur: int = INVALID):
    """A scene widget whose ``BackgroundController`` holds the given request."""
    return hit(name, {(CONTROLLER, b.DARKEN_POSITION): darken, (CONTROLLER, b.DARKEN_INTENSITY): level,
                      (CONTROLLER, b.BLUR_POSITION): blur})  # fmt: skip


def test_the_first_scene_of_the_stack_that_asks_for_a_backdrop_decides():
    none = b.SBackgroundHint("Invalid", 0, "Invalid")
    first, second = b.SBackgroundHint("UnderThisScene", 1, "Invalid"), b.SBackgroundHint("Invalid", 0, "UnderLastScene")
    assert backdrop.first_request([None, none, first, second]) is first
    assert backdrop.first_request([none, None]) is None and backdrop.first_request([]) is None


def test_a_placed_scene_asks_through_its_controller_and_one_without_asks_nothing(carries):
    ctx = layout.CContext(None)
    asked = asking("Scene", UNDER_THIS, LEVEL3, UNDER_LAST)
    assert backdrop.request_of(ctx, frame_of(hit("Other"), asked)) == b.SBackgroundHint(
        "UnderThisScene", 3, "UnderLastScene"
    )
    assert backdrop.request_of(ctx, frame_of(asking("Scene"))) is None  # the declared Invalid asks for none
    assert backdrop.request_of(ctx, frame_of(hit("Other"))) is None


def test_the_blocker_widget_with_the_intensity_property_is_found_in_the_scene(tmp_path):
    blocker = root_node(BLOCKER)
    wf = phoenixedit.CWidgetFile(SCHEMA, blocker, versions=VERSIONS)
    wf.add_instance(picture_node("Fill"))
    intensity = wf.add_property(backdrop.INTENSITY, "enum", b.NO_LEVEL)
    wf.add_property("Unrelated", "float", 0.0)
    wf.finish("blocker")
    scene = root_node(SCENE)
    scene_file = phoenixedit.CWidgetFile(SCHEMA, scene, versions=VERSIONS)
    scene_file.add_instance(template_container("Core", BLOCKER))
    scene_file.add_instance(picture_node("Plain"))
    scene_file.finish("scene")
    files = arrange_files(tmp_path, **{BLOCKER: blocker, SCENE: scene})
    ctx = layout.CContext(files)
    (core,) = [element for element in ui_elements.tree(files.root(SCENE)).walk() if element.name == "Core"]
    assert backdrop._targets(ctx, files.root(SCENE)) == [(core.guid, intensity)]


@pytest.fixture
def carries(monkeypatch):
    """Every widget named ``Scene`` carries a ``BackgroundController`` (what ``playinput.comps`` finds)."""
    monkeypatch.setattr(
        playinput,
        "comps",
        lambda ctx, placed: {b.BACKGROUND_CONTROLLER_GUID: CONTROLLER} if placed.element.name == "Scene" else {},
    )


@pytest.fixture
def placing(monkeypatch):
    """``layout.place`` recording what each scene is placed with, and a table of the two backdrop states."""
    made: list = []

    def place(key, root, ctx, inputs=None):
        made.append((key, dict(ctx.m_live_values)))
        return layout.SFrame((1920.0, 1080.0), items=[f"item of {key}"])

    class Files:
        def root(self, key):
            return {} if key in ("blurscene", "darkenscene") else None

    monkeypatch.setattr(layout, "place", place)
    monkeypatch.setattr(backdrop, "_targets", lambda ctx, root: [("blocker-guid", 77)])
    states = {
        "Blur": scenestack.SState("Blur", 6, scene="blurscene"),
        "Darken": scenestack.SState("Darken", 14, scene="darkenscene"),
    }
    shown = backdrop.CBackdrop()
    shown.m_states = states
    return made, shown, layout.CContext(Files())


def test_the_blur_scene_goes_under_the_darken_scene_and_the_level_reaches_the_blocker(placing, carries):
    made, shown, ctx = placing
    frame = frame_of(asking("Scene", UNDER_THIS, LEVEL3, UNDER_LAST))
    assert shown.items(ctx, frame) == ["item of blurscene", "item of darkenscene"]
    assert made[1] == ("darkenscene", {"blocker-guid": {(77,): LEVEL3}})
    assert made[0][0] == "blurscene"


def test_a_scene_that_asks_only_for_a_blur_gets_no_darken_scene_and_asking_again_places_nothing(placing, carries):
    made, shown, ctx = placing
    frame = frame_of(asking("Scene", blur=UNDER_THIS))
    assert shown.items(ctx, frame) == ["item of blurscene"]
    assert shown.items(ctx, frame) == ["item of blurscene"] and len(made) == 1  # kept for the same request


def test_the_kept_items_are_not_given_to_other_files_whose_id_matches(placing, carries, monkeypatch):
    made, shown, ctx = placing
    frame = frame_of(asking("Scene", blur=UNDER_THIS))
    monkeypatch.setattr(backdrop, "id", lambda _object: 1, raising=False)  # every object's id is the same
    shown.items(ctx, frame)
    other = layout.CContext(type(ctx.m_files)())
    other.m_language = ctx.m_language
    shown.items(other, frame)
    assert len(made) == 2  # the other files get their own layout, not the first's


def test_a_scene_that_asks_for_nothing_or_a_game_without_the_scenes_has_no_backdrop(placing, carries):
    made, shown, ctx = placing
    assert shown.items(ctx, frame_of(asking("Scene"))) == [] and shown.items(None, None) == [] and made == []
    bare = backdrop.CBackdrop()
    bare.m_states = {}
    assert bare.items(ctx, frame_of(asking("Scene", UNDER_THIS, LEVEL3))) == []


def test_a_backdrop_scene_that_does_not_lay_out_is_noted_and_the_scene_still_shows(placing, carries, monkeypatch):
    made, shown, ctx = placing

    def broken(key, root, own, inputs=None):
        raise KeyError("no such widget")

    monkeypatch.setattr(layout, "place", broken)
    frame = frame_of(asking("Scene", UNDER_THIS, LEVEL3))
    assert shown.items(ctx, frame) == []
    assert tr("ui.backdrop_failed", scene="darkenscene", kind="KeyError", error="'no such widget'") in frame.notes
    assert shown.m_kept is None  # asked again next time, so the note comes again
