"""The design view's pick (``uiengine.designpick``): the areas a layout left, the stack under a point with masks and
hidden elements, the gestures on a selection, and a path that finds its element again after a new layout."""

from __future__ import annotations

from time import perf_counter

import pytest
from tests.uiedit.uieditfakes import image_node, root_node, template_container

from annotoolbox.uicore.drawlist import SBox, SClip, SFrame
from annotoolbox.uiengine import designpick, elements, layout, viewmodels
from annotoolbox.uiengine.designpick import SSelection
from annotoolbox.uiengine.playstate import SHit

SCENE = "composed"


def _placed(files):
    """The composed scene laid out: its element tree, its frame and its areas."""
    root = files.root(SCENE)
    top = elements.tree(root)
    frame = layout.place(SCENE, root, layout.CContext(files, viewmodels.CSamples()))
    return top, frame, designpick.areas(frame, top)


def _names(files, top, path) -> tuple[str, ...]:
    """A path as the names of its steps."""
    out = []
    for depth in range(len(path)):
        found = designpick.resolve(files, SCENE, top, SSelection(path[:depth], path[: depth + 1]))
        out.append(found[2].name)
    return tuple(out)


def _path(files, top, areas, *names: str):
    return next(area.path for area in areas.order if _names(files, top, area.path) == names)


def _centre(areas, path) -> tuple[float, float]:
    area = areas.by_path[path]
    return layout.apply(area.matrix, area.size[0] / 2, area.size[1] / 2)


def test_the_areas_are_the_open_files_elements_and_what_the_placed_files_recorded(composed):
    top, _frame, areas = _placed(composed)
    shown = [_names(composed, top, area.path) for area in areas.order]
    assert shown[:5] == [("Outer",), ("Outer", "First"), ("Outer", "First", "Picture"), ("Outer", "Second"),
                         ("Outer", "Second", "Picture")]  # fmt: skip  # draw order: a file after its container
    assert shown.count(("Rows", "Item")) == 3 and ("Title",) in shown  # a list's copies, each with its index
    outer = areas.by_path[_path(composed, top, areas, "Outer")]
    assert outer.template and outer.parent is not None and outer.box_key is not None  # the open file's: it moves
    first = areas.by_path[_path(composed, top, areas, "Outer", "First")]
    assert first.parent is None and first.box_key is None  # a placed file's: its values are edited


def test_plain_pictures_and_labels_of_placed_files_are_picked_and_play_modes_areas_stay_as_they_were(composed):
    """The layout leaves an area for a plain picture or label too, for the design view only: the input's areas
    (``hits``) hold the containers and list items alone, as before."""
    top, frame, areas = _placed(composed)
    picture = _path(composed, top, areas, "Outer", "First", "Picture")
    assert designpick.under(areas, *_centre(areas, picture))[0] == picture  # the topmost under its own centre
    assert areas.by_path[picture].kind == "image" and areas.by_path[picture].values is not None
    title = areas.by_path[_path(composed, top, areas, "Title")]
    assert title.kind == "label" and title.values is not None  # the open file's own label: what it was placed with
    reached = list(frame.hits)
    assert all(hit.element.kind == "container" or hit.scope.m_slot is not None for hit in reached)
    assert len(frame.picks) > len(reached) and all(any(hit is pick for pick in frame.picks) for hit in reached)
    order = [pick for pick in frame.picks if any(pick is hit for hit in reached)]
    assert order == reached  # the same areas in the same order


def test_a_click_takes_the_top_level_ctrl_the_deepest_and_a_second_click_what_is_below(composed):
    top, _frame, areas = _placed(composed)
    outer, first = _path(composed, top, areas, "Outer"), _path(composed, top, areas, "Outer", "First")
    stack = [path for path in designpick.under(areas, *_centre(areas, first)) if len(path) < 3]  # no plain picture
    assert stack[0] == first and outer in stack  # the topmost first
    nothing = SSelection()
    assert designpick.click(stack, nothing) == SSelection((), outer)
    assert designpick.deepest(stack, nothing) == SSelection(outer, first)
    assert designpick.click([], SSelection((), outer)) == SSelection()  # a click on nothing selects nothing
    entered = designpick.enter(areas, SSelection((), outer))
    assert entered == SSelection(outer, None)  # the file the container places is entered
    assert designpick.click(stack, entered) == SSelection(outer, first)
    assert designpick.below(stack, SSelection(outer, first)).path in designpick.candidates(stack, outer)


def test_cycling_goes_down_the_stack_and_round_to_the_top():
    a, b, c = (("a", None),), (("b", None),), (("c", None),)
    stack = [c, (("b", None), ("inner", None)), b, a]  # what lies inside b counts for b at the top level
    assert designpick.candidates(stack, ()) == [c, b, a]
    chosen = designpick.click(stack, SSelection())
    seen = [chosen.path]
    for _turn in range(3):
        chosen = designpick.below(stack, chosen)
        seen.append(chosen.path)
    assert seen == [c, b, a, c]


def test_entering_and_leaving_walk_the_levels(composed):
    top, _frame, areas = _placed(composed)
    outer, first = _path(composed, top, areas, "Outer"), _path(composed, top, areas, "Outer", "First")
    title = _path(composed, top, areas, "Title")
    assert designpick.enter(areas, SSelection((), title)) == SSelection((), title)  # a label places no file
    inside = SSelection(outer, first)
    assert designpick.leave(inside) == SSelection((), outer)  # up one level, the container left selected
    assert designpick.leave(SSelection((), outer)) == SSelection()  # at the top: no selection
    assert designpick.leave(SSelection()) == SSelection()
    on_title = designpick.under(areas, *_centre(areas, title))
    assert designpick.click(on_title, inside) == SSelection((), title)  # a click outside the entered file leaves it


def test_a_path_names_its_element_and_its_files(composed):
    top, _frame, areas = _placed(composed)
    outer, first = _path(composed, top, areas, "Outer"), _path(composed, top, areas, "Outer", "First")
    key, placed_top, element = designpick.resolve(composed, SCENE, top, SSelection(outer, first))
    assert element.name == "First" and placed_top.guid == key and key == areas.by_path[outer].template
    crumbs = designpick.crumbs(composed, SCENE, top, first)
    assert [crumb.name for crumb in crumbs] == ["", "Outer", "First"] and crumbs[1].level == outer
    gone = ((("0" * 8) + "-0000-0000-0000-" + "0" * 12, None),)
    assert designpick.resolve(composed, SCENE, top, SSelection(gone, None)) is None  # no such container any more
    assert designpick.resolve(composed, SCENE, top, SSelection((), gone))[2] is None
    assert designpick.own_path(top) is None and designpick.own_path(top.children[0]) == outer


def test_a_selection_survives_a_new_layout(composed):
    top, _frame, areas = _placed(composed)
    first = _path(composed, top, areas, "Outer", "First")
    again_top, again_frame, again = _placed(composed)  # other trees, another frame
    assert again_frame is not _frame and first in again.by_path
    assert _names(composed, again_top, first) == ("Outer", "First")


def _element(node: dict, kind: str, parent: elements.SElement) -> elements.SElement:
    element = elements.SElement(node, kind, parent)
    parent.children.append(element)
    return element


def _synthetic(boxes: dict[str, SBox], hits=()) -> tuple[SFrame, elements.SElement, dict[str, tuple]]:
    """A frame of the named pictures at their boxes, in that draw order; their paths by name."""
    top = elements.SElement(root_node("11111111-2222-3333-4444-555555555555"), "template")
    frame, paths = SFrame((400.0, 300.0)), {}
    for name, box in boxes.items():
        element = _element(image_node(name), "image", top)
        frame.boxes[id(element.node)] = box  # pattern: ok (the frame keys its boxes so)
        paths[name] = designpick.own_path(element)
    frame.hits.extend(hits)
    return frame, top, paths


def _box(x: float, y: float, width: float, height: float, **more) -> SBox:
    return SBox((1.0, 0.0, 0.0, 1.0, x, y), (width, height), **more)


def test_hidden_elements_masks_and_empty_boxes_take_no_click():
    frame, top, paths = _synthetic(
        {
            "Under": _box(0, 0, 200, 200),
            "Hidden": _box(0, 0, 200, 200, is_visible=False),
            "Mask": _box(0, 0, 200, 200, is_mask=True),
            "Empty": _box(50, 50, 0, 0),
        }
    )
    areas = designpick.areas(frame, top)
    assert designpick.under(areas, 60.0, 60.0) == [paths["Under"]]
    assert paths["Hidden"] in areas.by_path  # still there for its outline when the Outline selects it
    assert designpick.under(areas, 300.0, 60.0) == []


def test_a_point_outside_the_mask_over_an_element_does_not_reach_it():
    """The masks recorded for the open file's own element count for its box too."""
    frame, top, paths = _synthetic({"Clipped": _box(0, 0, 200, 200), "Free": _box(0, 0, 200, 200)})
    clipped = top.children[0]
    clip = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (100.0, 100.0))
    frame.hits.append(SHit(frame.boxes[id(clipped.node)].matrix, (200.0, 200.0), paths["Clipped"], None, clipped, {},
                           (clip,)))  # fmt: skip
    areas = designpick.areas(frame, top)
    assert designpick.under(areas, 50.0, 50.0) == [paths["Free"], paths["Clipped"]]
    assert designpick.under(areas, 150.0, 150.0) == [paths["Free"]]


def test_a_rotated_box_is_tested_in_its_own_space():
    turned = SBox((0.0, 1.0, -1.0, 0.0, 200.0, 0.0), (100.0, 40.0))  # a quarter turn: 40 wide, 100 high on screen
    frame, top, paths = _synthetic({"Turned": turned})
    areas = designpick.areas(frame, top)
    assert designpick.under(areas, 180.0, 90.0) == [paths["Turned"]]
    assert designpick.under(areas, 120.0, 20.0) == []  # inside its unturned rectangle only


def test_no_frame_or_no_file_gives_no_areas():
    assert designpick.areas(None, None) is designpick.EMPTY
    assert designpick.under(designpick.EMPTY, 0.0, 0.0) == []
    assert designpick.deepest([], SSelection()) == SSelection() and designpick.below([], SSelection()) == SSelection()


def test_the_hit_test_of_a_large_scene_is_a_small_part_of_a_frame():
    """1,185 recorded areas (the most seen in a scene, ux-design.md A.1): one test under the pointer stays far below
    a 60 Hz frame; the bound is loose, the measured time is printed for the report."""
    top = elements.SElement(root_node("11111111-2222-3333-4444-555555555555"), "template")
    holder = _element(template_container("Holder", "22222222-2222-3333-4444-555555555555"), "container", top)
    frame = SFrame((1920.0, 1080.0))
    frame.boxes[id(holder.node)] = _box(0, 0, 1920, 1080)  # pattern: ok (the frame keys its boxes so)
    inner = elements.SElement(image_node("Inner"), "image")
    for i in range(1185):
        matrix = (1.0, 0.0, 0.0, 1.0, float(i % 40) * 48, float(i // 40) * 36)
        trail = ((holder.guid, None), (inner.guid, i))
        frame.hits.append(SHit(matrix, (60.0, 44.0), trail, None, inner, {}))
    areas = designpick.areas(frame, top)
    assert len(areas.order) == 1186
    points = [(float(x), float(y)) for x in range(5, 1900, 97) for y in range(5, 1060, 89)]
    began = perf_counter()
    found = [designpick.under(areas, x, y) for x, y in points]
    each_ms = (perf_counter() - began) * 1000.0 / len(points)
    print(f"hit test over {len(areas.order)} areas: {each_ms:.3f} ms per pointer move")
    assert all(stack and stack[-1] == designpick.own_path(holder) for stack in found)
    assert each_ms < 16.0


def _made(path, kind: str, matrix, size=(100.0, 100.0)) -> designpick.SArea:
    """An area as the layout's record gives it: its children are placed in its own matrix."""
    return designpick.SArea(path, path[-1][0], kind, None, matrix, size, layout.invert(matrix),
                            layout.bounds(matrix, *size), space=matrix)  # fmt: skip


def test_a_drop_lands_in_the_topmost_group_of_the_entered_file_else_in_the_file_itself():
    panel, group = (("panel", None),), (("group", None),)
    inner_group, picture = (*panel, ("inner", None)), (*panel, ("picture", None))
    made = [_made(panel, "container", (2.0, 0.0, 0.0, 2.0, 100.0, 100.0)), _made(inner_group, "group", (2.0, 0.0, 0.0, 2.0, 140.0, 120.0)),
            _made(picture, "image", (2.0, 0.0, 0.0, 2.0, 150.0, 130.0)), _made(group, "group", (1.0, 0.0, 0.0, 1.0, 400.0, 50.0))]  # fmt: skip
    areas = designpick.SAreas(tuple(made), {area.path: area for area in made})
    over_inner = [picture, inner_group, panel]
    assert designpick.drop_target(areas, over_inner, ()) is None  # at the top: the panel's group is not the open file's
    assert designpick.drop_target(areas, over_inner, panel) == inner_group  # entered: its group takes the drop
    assert designpick.drop_target(areas, [group], ()) == group and designpick.drop_target(areas, [group], panel) is None
    assert designpick.drop_target(areas, [], ()) is None
    # the point in the units of what it lands in: the group's, the entered container's, the open file's
    assert designpick.drop_point(areas, inner_group, 240.0, 220.0) == (50.0, 50.0)
    assert designpick.drop_point(areas, panel, 240.0, 220.0) == (70.0, 60.0)
    assert designpick.drop_point(areas, (), 240.0, 220.0) == (240.0, 220.0)
    assert designpick.drop_point(areas, (), 240.0, 220.0, (2.0, 1.0)) == (120.0, 220.0)  # a stretched window
    assert designpick.drop_point(areas, (("gone", None),), 8.0, 6.0) == (8.0, 6.0)  # no record: the file's own units


@pytest.mark.parametrize("level", [(), (("a", None),)])
def test_a_click_on_nothing_keeps_the_level(level):
    assert designpick.click([], SSelection(level, None)) == SSelection(level, None)
