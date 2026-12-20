"""What the design view draws of an instance stored at alpha 0 (``uiengine.scopevalues.fades_in``): one the file
fades in (a binding or an animation track writes its ``AlphaTint``) shows, a helper nothing fades in stays hidden."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import bindings
from annotoolbox.uiengine.scopevalues import ALPHA, ANIMATION, START, fades_in, pointer_ends

SIZE = 0x80000004
PANEL, MASK = "panel-guid", "mask-guid"
ENTER = 0x10000002


def _end(index: int, instance: str, uid: int) -> bindings.SEnd:
    return bindings.SEnd(index, "path", {}, steps=[(bindings.CHILD, instance)], ids=[uid])


def test_an_alpha_the_file_writes_fades_in_and_a_helper_nothing_writes_stays_hidden():
    written = _end(0, PANEL, ALPHA)  # a binding sets the panel's alpha
    tracked = _end(1, "page-guid", ALPHA)  # an animation track drives it: no binding reads or writes the end
    read = _end(2, "label-guid", ALPHA)  # only read by a binding
    mask_size = _end(3, MASK, SIZE)  # the object menus' ui_mask: its size is bound, its alpha of 0 is not
    source = bindings.SEnd(4, "own", {}, ids=[0x10000001])
    graph = bindings.SGraph(
        [written, tracked, read, mask_size, source],
        [
            bindings.SBinding({}, "c346a1bd", [source], [written]),
            bindings.SBinding({}, "c346a1bd", [read], [mask_size]),
        ],
        [],
    )
    assert fades_in(graph, PANEL) and fades_in(graph, "page-guid")
    assert not fades_in(graph, "label-guid") and not fades_in(graph, MASK)
    assert fades_in(None, MASK) and fades_in(graph, None)  # nothing known: as the design view always did


def test_what_only_the_pointers_animations_drive_stays_hidden():
    """The diplomacy portraits' black disc: an overlay at alpha 0 that ``-Enter`` and ``-Leave`` animate."""
    overlay = _end(0, "overlay-guid", ALPHA)
    intro = _end(1, "page-guid", ALPHA)
    starts = [
        bindings.SEnd(i, "path", {}, steps=[(ANIMATION, guid)], ids=[START]) for i, guid in ((2, "hover"), (3, "open"))
    ]
    enter = bindings.SEnd(4, "own", {}, ids=[ENTER])
    shown = bindings.SEnd(5, "own", {}, ids=[0x10000003])
    graph = bindings.SGraph(
        [overlay, intro, *starts, enter, shown],
        [
            bindings.SBinding({}, "c346a1bd", [enter], [starts[0]]),
            bindings.SBinding({}, "c346a1bd", [shown], [starts[1]]),
        ],
        [],
    )
    found = [
        SimpleNamespace(guid=guid, name="", tracks=[SimpleNamespace(end=end)])
        for guid, end in (("hover", 0), ("open", 1))
    ]
    never = pointer_ends(graph, found, {ENTER: "-Enter", 0x10000003: "-Show"})
    assert never == {0}
    assert not fades_in(graph, "overlay-guid", never) and fades_in(graph, "page-guid", never)


def test_an_event_field_of_an_object_property_is_the_pointers_too():
    """A button's hover stroke starts from ``-Events.Leave``, a field of an object the file is given."""
    leave = bindings.SEnd(1, "path", {}, steps=[(bindings.SELF, None)], ids=[0x10000004, 0x20000001])
    start = bindings.SEnd(2, "path", {}, steps=[(ANIMATION, "hover")], ids=[START])
    graph = bindings.SGraph([_end(0, "overlay-guid", ALPHA), leave, start],
                            [bindings.SBinding({}, "c346a1bd", [leave], [start])], [])  # fmt: skip
    found = [SimpleNamespace(guid="hover", name="", tracks=[SimpleNamespace(end=0)])]
    named = {0x20000001: "Leave"}.get
    assert pointer_ends(graph, found, {0x10000004: "-Events"}, named) == {0}
    assert pointer_ends(graph, found, {0x10000004: "-Events"}) == set()  # no name known: as before


def test_a_hover_bubble_a_value_change_may_open_too_stays_hidden():
    """The online status bubble: a mouse handler's OnMouseEnter fades it in, and so does a game flag turning on."""
    enter = bindings.SEnd(1, "path", {}, steps=[(bindings.SELF, None)], ids=[0x74A4DFE3, 0x70993B24])
    flag = bindings.SEnd(2, "path", {}, steps=[(bindings.SELF, None)], ids=[0x10000005, 0x20000002])
    event = bindings.SEnd(3, "own", {}, ids=[0x10000006])
    start = bindings.SEnd(4, "path", {}, steps=[(ANIMATION, "bubble")], ids=[START])
    graph = bindings.SGraph(
        [_end(0, "overlay-guid", ALPHA), enter, flag, event, start],
        [
            bindings.SBinding({}, "f8fa428f", [flag], [event]),  # FalseToTrueChange
            bindings.SBinding({}, "c346a1bd", [event], [start]),
            bindings.SBinding({}, "c346a1bd", [enter], [start]),
        ],
        [],
    )
    found = [SimpleNamespace(guid="bubble", name="", tracks=[SimpleNamespace(end=0)])]
    assert pointer_ends(graph, found, {}) == {0}
    del graph.bindings[2]  # without the pointer it is a page a change fades in: shown, as before
    assert pointer_ends(graph, found, {}) == set()


def test_what_a_buttons_selection_states_fade_in_stays_hidden_at_rest():
    """A button's maroon ``Base_Selected``: only its ``Select`` and ``Deselect`` animations drive it."""
    graph = bindings.SGraph([_end(0, "selected-guid", ALPHA), _end(1, "page-guid", ALPHA)], [], [])
    found = [
        SimpleNamespace(guid=name, name=name, tracks=[SimpleNamespace(end=end)])
        for name, end in (("Select", 0), ("Deselect", 0), ("Show", 1))
    ]
    never = pointer_ends(graph, found, {})
    assert not fades_in(graph, "selected-guid", never) and fades_in(graph, "page-guid", never)


def test_what_only_a_widget_state_animation_fades_in_stays_hidden_at_rest():
    """The buttons' state overlays: at rest a widget is not disabled, locked, pressed or selected, and the running game holds
    at alpha 0 what only its ``Enabled`` animation would fade in. ``Default`` and ``Unlocked`` are the rest look."""
    held = ("Disabled", "IsDisabled", "DisabledState", "Locked", "LockedState", "Enabled", "EnabledState", "Press",
            "Pressed", "SelectedPress", "Deselected", "Selected_In")  # fmt: skip
    shown = ("Default", "Unlocked_PointZero", "Anim_Default", "Intro", "Depression")
    names = (*held, *shown)
    graph = bindings.SGraph([_end(i, f"{name}-guid", ALPHA) for i, name in enumerate(names)], [], [])
    found = [SimpleNamespace(guid=name, name=name, tracks=[SimpleNamespace(end=i)]) for i, name in enumerate(names)]
    never = pointer_ends(graph, found, {})
    assert [name for name in held if fades_in(graph, f"{name}-guid", never)] == []
    assert [name for name in shown if not fades_in(graph, f"{name}-guid", never)] == []


def test_an_end_a_state_and_another_animation_drive_is_faded_in():
    graph = bindings.SGraph([_end(0, "page-guid", ALPHA)], [], [])
    found = [SimpleNamespace(guid=n, name=n, tracks=[SimpleNamespace(end=0)]) for n in ("Disabled", "Intro")]
    assert fades_in(graph, "page-guid", pointer_ends(graph, found, {}))
