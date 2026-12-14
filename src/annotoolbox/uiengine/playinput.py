"""What the input does in Play mode, on the areas a layout left (``layout.Frame.hits``): the widgets under the pointer,
their events, and what a click, a drag, the wheel or a key does to a tab, a checkbox, toggle or combo box, a slider,
a scroll bar, a draggable button, a list, a radial wheel, an info tip, a scene link (docs/ui/117/game-data.md "Play
mode"). Runs on the window's thread on what the layout left; ``playmode`` is the Qt side.

``under`` (masks and click blockers), ``kinds``; ``hover_values`` and ``press_values`` the passing events; ``click``,
``slide``, ``scroll``, ``drag_to``, ``pick_entry``, ``wheel_focus`` the kept changes (``SOutcome``; ``write`` keeps
one value and its two-way setting); ``entries`` a toggle's or combo box's entries; ``tip`` an info tip's text.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..formats import phoenixedit
from ..infra.i18n import tr
from . import arrange, bindings, fields, listlayout, scrollpanel, textentry
from .components import gamepad, hitarea
from .components.interaction import SCROLL_GROUP
from .layout import apply, invert
from .playstate import ELEMENT, SHit, Trail, name_of
from .previewdefaults import PLAY
from .scopevalues import SGameObjectRef, SGivenObject

BUTTONS = {"4fdbe42a", "776925ee", "71b842da"}  # Button, the game's button, its draggable button
CHECKBOXES = {"16ea67bd", "71ad579c"}
SLIDERS = {"4d8efcd7", "b6bd17dd"}
SWITCHES, COMBOS = {"8b647527"}, {"4464ab4e"}  # SwitchChoice (a toggle), ComboBox
WHEELS = {"9eb9b942", "3758ca04"}  # SelectionWheel and the game's
SCROLLBARS, DRAGGABLES = {"ad55d6e7", "31faf68a"}, {"71b842da"}  # ScrollBar and the game's; DraggableButton
SCROLL_INFO, HANDLE, HORIZONTAL = 0x3556741E, 0x32CC0DFA, 0x3E3730E8  # ScrollBar's
DRAG_STARTED, DRAG_STOPPED, MIN_POS, MAX_POS = 0x3765D8AC, 0x30F7F496, 0x343B2040, 0x3AA6CE96  # DraggableButton's
RESTRICTION, IN_RANGE = 0x33B48861, 1391134490  # its PositionRestriction, SpecifiedRange
SWITCH_ENTRIES, COMBO_ENTRIES, COMBO_INDEX = 0x3761E2F0, 0x310878E9, 0x31B666DC
BLOCKER, BLOCKER_ENABLED, CLICK_BLOCKER = "22bd7058", 0x7C04C32C, 0x367A712C  # Blocker, its Enabled; IsClickBlocker
MOUSE_ENABLED, REACT_TO_CLICKS = 0x7C87F245, 0x7297A9D1  # the game's mouse handler's IsEnabled, ReactToClicks
POSITION, SCALE = phoenixedit.BUILTIN["Position"], phoenixedit.BUILTIN["Scale"]
ROTATION = phoenixedit.BUILTIN["RotationAngle"]
MOUSE = ("dcf471c7", "caffb4ce", "ea4f1025")  # the game's mouse handler, MouseHandler, MouseBaseHandler
TAB_BAR, TAB_ELEMENT, INFO_TIP = "4f14c372", "f36d9167", "d2efb1b6"
ON_PRESS, ON_RELEASE, ON_ENTER = 0x351AC0D8, 0x302142A6, 0x37FBD979  # Button's events
M_DOWN, M_UP, M_ENTER, M_HOVER = 0x7B5FAFC7, 0x76ED896F, 0x70993B24, 0x7EC95017  # a mouse handler's
IS_CHECKED = 0x3EE3BB5D
SELECTED_TAB, TAB_SELECTED, ELEMENT_ID, TAB_SELECT = 0x7A2DED6D, 0x7F7463C9, 0x733F7D1A, 0x7C1F1AC1
S_VALUE, S_MIN, S_MAX, S_STEPS, S_STEP = 0x330DFD8E, 0x35A4C4F9, 0x37769CD2, 0x3ACB84A4, 0x30CA541C  # Slider's
SWITCH_INDEX, COMBO_OPEN = 0x39A38F1C, 0x3CB0AA80
FOCUSED, SELECTION = 0x3DA1E9C8, 0x3FDCEC67  # the wheel's FocusedIndex, CurrentSelectionIndex
TIP_GUID, TIP_REF, TIP_TEXT = 0x728D7F13, 0x7B839511, 0x79BB3A2E  # InfotipGUID, RefGUID, RefTextID
TWO_WAY = "bba41a31"
CONTROLS = ("tab", "checkbox", "switch", "combo", "slider", "wheel", "scrollbar", "textfield", "search")
PRESSABLE = (*CONTROLS, "button", "mouse", "prompt")
PROMPTS = {gamepad.PROMPT_WIDGET}  # the pad's button prompt widget: its press is its ``Trigger``


@dataclass
class SOutcome:
    """What an input changed: values kept for the Play session (``kept``: trail, path, value), the lists scrolled
    (``scrolls``: trail, first shown element), choices for the Preview settings (``choices``: store name -> value,
    ``keys`` their sample keys), a status note, a scene to open, the widget the focus moves to, the list items that
    left their list (``removals``: the list's trail, the item's shown index)."""

    kept: list = field(default_factory=list)
    choices: dict = field(default_factory=dict)
    keys: list = field(default_factory=list)
    note: str = ""
    open: str = ""
    scrolls: list = field(default_factory=list)
    removals: list = field(default_factory=list)
    focus: Trail | None = None  # the widget the keyboard's focus goes to (a ``FocusRestore``)
    is_focus_cleared: bool = False  # the focus goes to no widget (a ``FocusRestore`` that saved none)


@dataclass(frozen=True)
class SDrag:
    """A drag under way: a scroll bar's (``kind`` "scrollbar") or a draggable button's ("draggable"), the dragged
    widget's ``trail``, where the pointer pressed and the button's position then (in its parent's units)."""

    kind: str
    trail: Trail
    start: tuple[float, float]
    origin: tuple[float, float] = (0.0, 0.0)


def _inside(matrix: tuple, size: tuple[float, float], x: float, y: float) -> bool:
    width, height = size
    if width <= 0 or height <= 0:
        return False
    local_x, local_y = apply(invert(matrix), x, y)
    return 0 <= local_x <= width and 0 <= local_y <= height


def contains(hit: SHit, x: float, y: float) -> bool:
    """Whether a point reaches the hit: inside its box and inside every mask over it, as rectangles (an exclusive
    soft mask lets the outside pass). [I] Every mask intersects: the hit test's union of modes 3 and 5 is not
    modelled, since a clip does not carry its mode (clipping-and-masks.md "Combining masks")."""
    return _inside(hit.matrix, hit.size, x, y) and in_clips(hit.clips, x, y)


def in_clips(clips: tuple, x: float, y: float) -> bool:
    """Whether a point lies inside every mask of ``clips`` (``contains``'s rule; the design view's pick asks it too)."""
    return all(
        (clip.soft or {}).get("ExclusiveMask")
        or any(_inside(piece.matrix, piece.size, x, y) for piece in clip.pieces or (clip,))
        for clip in clips
    )


def local(hit: SHit, x: float, y: float) -> tuple[float, float]:
    """A point of the reference space as a fraction of the hit's box."""
    local_x, local_y = apply(invert(hit.matrix), x, y)
    width, height = hit.size
    return (local_x / width if width else 0.0, local_y / height if height else 0.0)


def under(frame, x: float, y: float, ctx=None) -> list[SHit]:
    """The hits under a point, the last drawn last, one per trail. With ``ctx``, the topmost click blocker under
    the point (an enabled ``Blocker``, a button that ``IsClickBlocker``) keeps what lies under it from the point,
    its own ancestors left [I] (components.md "Blocker")."""
    hits = [hit for hit in (frame.hits if frame is not None else ()) if is_reached(hit, x, y)]
    found = list({hit.trail: hit for hit in _with_a_child_hit(frame, hits, x, y)}.values())
    if ctx is None:
        return found
    found = [hit for hit in found if _in_shape(ctx, hit, x, y)]
    blocker = next((i for i in range(len(found) - 1, -1, -1) if is_blocker(ctx, found[i])), None)
    if blocker is None:
        return found
    top = found[blocker].trail
    return [hit for i, hit in enumerate(found) if i >= blocker or _below(top, hit.trail)]


def is_reached(hit: SHit, x: float, y: float) -> bool:
    """Whether a point reaches the widget: inside its box and masks, and inside the box of everything above it [E]
    (input.md "The hit test"); the widget's alpha is never asked."""
    return contains(hit, x, y) and all(_inside(matrix, size, x, y) for matrix, size in hit.reach)


def _with_a_child_hit(frame, hits: list[SHit], x: float, y: float) -> list[SHit]:
    """``hits`` without the containers no child was hit under: a container joins the result only after one of the
    widgets it places was hit [E]; a plain widget (a label, a picture) of ``frame.picks`` counts as a child."""
    if not any(_is_container(hit) for hit in hits):
        return hits
    touched = set()
    for pick in frame.picks:
        if not pick.is_cut and is_reached(pick, x, y):
            touched.update(pick.trail[:length] for length in range(1, len(pick.trail)))
    return [hit for hit in hits if not _is_container(hit) or hit.trail in touched]


def _is_container(hit: SHit) -> bool:
    return getattr(hit.element, "kind", "") == "container"


def _in_shape(ctx, hit: SHit, x: float, y: float) -> bool:
    """Whether the point lies in the hit shape of the widget's ``HitArea`` (the whole rectangle without one)."""
    uid = comps(ctx, hit).get(hitarea.GUID)
    return uid is None or hitarea.reaches(hit, uid, *apply(invert(hit.matrix), x, y))


def is_blocker(ctx, hit: SHit) -> bool:
    """Whether the widget stops the clicks to what lies under it."""
    blocker = comps(ctx, hit).get(BLOCKER)
    if blocker is not None and bool(hit.values.get((blocker, BLOCKER_ENABLED), True)):
        return True
    return "button" in kinds(ctx, hit) and bool(hit.values.get((CLICK_BLOCKER,)))


def reacts(ctx, hit: SHit) -> bool:
    """Whether a widget takes a press: a control, a button, or a mouse handler that is enabled and reacts to clicks."""
    found = kinds(ctx, hit)
    if found & {*CONTROLS, "button", "prompt"}:
        return True
    handler = comps(ctx, hit).get(MOUSE[0])
    if handler is not None:
        values = hit.values
        return bool(values.get((handler, MOUSE_ENABLED), True)) and bool(values.get((handler, REACT_TO_CLICKS), True))
    return "mouse" in found


def by_trail(frame, trail: Trail) -> SHit | None:
    return next((hit for hit in reversed(frame.hits) if hit.trail == trail), None) if frame is not None else None


def _placed(ctx, hit: SHit) -> dict | None:
    element = hit.element
    return ctx.m_files.root(element.template) if element.kind == "container" and element.template else None


# (what, id of files, id of node, template) -> (files, node, comps or kinds): the entry holds the two objects, so the
# ``id`` of a freed one cannot come back for another and hit; ``forget`` after an edit
_g_known: dict[tuple, tuple[object, dict, object]] = {}


def forget() -> None:
    """Drop what is known of the instances (an edit may have changed their components or files)."""
    _g_known.clear()


def _known(what: str, ctx, hit: SHit, make):
    key = (what, id(ctx.m_files), id(hit.element.node), hit.element.template)
    if key not in _g_known:
        if len(_g_known) > 200_000:
            _g_known.clear()
        _g_known[key] = (ctx.m_files, hit.element.node, make())
    return _g_known[key][2]


def comps(ctx, hit: SHit) -> dict[str, int]:
    """The instance's components and those of the root of the file it places (the game addresses both through it)."""

    def make():
        root = _placed(ctx, hit)
        return {**(arrange.components(root) if root is not None else {}), **arrange.components(hit.element.node)}

    return _known("comps", ctx, hit, make)


def kinds(ctx, hit: SHit) -> frozenset[str]:
    """What an instance is to the input: button, checkbox, switch, combo, slider, wheel, list, tab, bar, mouse, tip."""
    return _known("kinds", ctx, hit, lambda: _kinds(ctx, hit))


def _kinds(ctx, hit: SHit) -> frozenset[str]:
    root = _placed(ctx, hit)
    chain = set(listlayout.type_chain(ctx.m_files, root)) if root is not None else set()
    out = {name for name, types in (("button", BUTTONS), ("checkbox", CHECKBOXES), ("slider", SLIDERS),
                                    ("switch", SWITCHES), ("combo", COMBOS), ("wheel", WHEELS),
                                    ("scrollbar", SCROLLBARS), ("draggable", DRAGGABLES),
                                    ("scrollpanel", scrollpanel.SCROLL_PANELS), ("prompt", PROMPTS),
                                    ("textfield", textentry.TEXT_FIELDS), ("search", textentry.SEARCH_INPUTS)) if chain & types}  # fmt: skip
    if root is not None and listlayout.list_kind(ctx.m_files, root) in ("list", "grid"):
        out.add("list")
    components = comps(ctx, hit)
    out |= {
        name for name, prefix in (("tab", TAB_ELEMENT), ("bar", TAB_BAR), ("tip", INFO_TIP)) if prefix in components
    }
    if any(mouse_component in components for mouse_component in MOUSE):
        out.add("mouse")
    return frozenset(out)


def _mouse(ctx, hit: SHit) -> int | None:
    components = comps(ctx, hit)
    return next((components[mouse_component] for mouse_component in MOUSE if mouse_component in components), None)


def mouse_enabled(ctx, hit: SHit) -> bool | None:
    """None for a widget without a mouse handler, else whether its handler is enabled."""
    handler = _mouse(ctx, hit)
    return None if handler is None else bool(hit.values.get((handler, MOUSE_ENABLED), True))


def hover_values(ctx, hit: SHit) -> dict:
    """The flags and events the pointer over a widget gives it: a mouse handler's enter and hover, a button's enter."""
    out, mouse_component = {}, _mouse(ctx, hit)
    if mouse_component is not None:
        out.update({(mouse_component, M_ENTER): True, (mouse_component, M_HOVER): True})
    if "button" in kinds(ctx, hit):
        out[(ON_ENTER,)] = True
    return out


def press_values(ctx, hit: SHit, is_released: bool) -> dict:
    """A press (``is_released`` False) or the release after it, over the widget: the mouse handler's and the button's."""
    out, mouse_component = {}, _mouse(ctx, hit)
    if mouse_component is not None:
        out[(mouse_component, M_UP if is_released else M_DOWN)] = True
    if "button" in kinds(ctx, hit):
        out[(ON_RELEASE if is_released else ON_PRESS,)] = True
    if is_released and "prompt" in kinds(ctx, hit):
        out[(gamepad.TRIGGER,)] = True
    components = comps(ctx, hit)
    if is_released and TAB_ELEMENT in components:
        out[(components[TAB_ELEMENT], TAB_SELECT)] = True
    return out


def target(ctx, hits: list[SHit]) -> SHit | None:
    """The widget a press goes to: the topmost one that takes it (``reacts``)."""
    return next((hit for hit in reversed(hits) if reacts(ctx, hit)), None)


# two-way bindings: the field of the game's data a control writes back to


def _on(end, scope, guid: str, path: tuple) -> bool:
    if end.kind != "path" or tuple(end.ids) != tuple(path):
        return False
    if end.mode == bindings.ITEM and scope.m_slot is not None:
        return scope.m_slot.item == guid
    return end.mode == bindings.CHILD and end.instance == guid


def setting_for(ctx, frame, hit: SHit, path: tuple, depth: int = 0) -> tuple[str, str] | None:
    """The field a control's value at ``path`` is written back to through its two-way bindings, up through the files'
    own properties that pass it on: (its name, its sample key); None where no binding writes it back."""
    scope = hit.scope
    for binding in scope.m_graph.bindings:
        if binding.operator != TWO_WAY or not binding.sources or not binding.targets:
            continue
        for mine, other in ((binding.targets[0], binding.sources[0]), (binding.sources[0], binding.targets[0])):
            if _on(mine, scope, hit.element.guid, path):
                found = _field(ctx, frame, hit, other, depth)
                if found is not None:
                    return found
    return None


def _field(ctx, frame, hit: SHit, end, depth: int) -> tuple[str, str] | None:
    scope = hit.scope
    own = scope.own_end(end)
    if own is not None:  # the file's own property: whoever places the file binds it on
        parent = by_trail(frame, hit.trail[:-1]) if depth < 12 else None
        return setting_for(ctx, frame, parent, (own,), depth + 1) if parent is not None else None
    if end.kind != "path" or not end.ids:
        return None
    if end.mode == bindings.SELF and len(end.ids) > 1:
        base, rest = scope.m_own.get(end.ids[0]), end.ids[1:]
    elif end.mode == bindings.ELEMENT and scope.m_slot is not None:
        base, rest = scope.m_slot.element, end.ids
    else:
        return None
    if not isinstance(base, SGameObjectRef):
        return None
    key = "/".join([base.key, *(f"{i:08x}" for i in rest)])
    return name_of(ctx, key), key


def write(ctx, frame, hit: SHit, path: tuple, value, out: SOutcome) -> None:
    """A control's new value: kept for the session, and a choice where a two-way binding writes it back."""
    out.kept.append((hit.trail, tuple(path), value))
    found = setting_for(ctx, frame, hit, path)
    if found is not None:
        out.choices[f"options.{PLAY}{found[0]}"] = value
        out.keys.append(found[1])


# clicks


def click(ctx, frame, hits: list[SHit], point: tuple[float, float], current: str, models=None) -> SOutcome:
    """A click (press and release over the same widget): the topmost control under the pointer acts (a tab is
    selected, a checkbox flips, a toggle steps over its entries, a combo box opens or closes its list), and a button
    that opens a scene says which; ``models``: the game's data classes (a toggle's enum)."""
    out = SOutcome()
    for hit in reversed(hits):
        k = kinds(ctx, hit)
        if "tab" in k:
            _tab(ctx, frame, hit, out)
        elif "checkbox" in k:
            write(ctx, frame, hit, (IS_CHECKED,), not bool(hit.values.get((IS_CHECKED,))), out)
        elif "switch" in k:
            step = -1 if local(hit, *point)[0] < 0.5 else 1  # its left and right buttons
            count = max(1, len(entries(ctx, hit, models)))
            write(ctx, frame, hit, (SWITCH_INDEX,), (int(hit.values.get((SWITCH_INDEX,)) or 0) + step) % count, out)
        elif "combo" in k:
            write(ctx, frame, hit, (COMBO_OPEN,), not bool(hit.values.get((COMBO_OPEN,))), out)
        elif "wheel" in k:
            focused = wheel_focus(ctx, frame, point)
            if focused is not None:
                for path in ((FOCUSED,), (SELECTION,)):
                    write(ctx, frame, focused[0], path, focused[1], out)
        else:
            continue
        break
    for hit in reversed(hits):
        link = scene_link(ctx, hit, current)
        if link is not None:
            out.open, out.note = link
            break
    return out


def _below(trail: Trail, top: Trail) -> bool:
    return len(trail) > len(top) and trail[: len(top)] == top


def _tab(ctx, frame, hit: SHit, out: SOutcome) -> None:
    """A tab chosen: its bar's ``SelectedTabID`` is its id, each tab of the bar ``IsSelected`` when it is the one."""
    bar = next(
        (
            candidate
            for candidate in reversed(frame.hits)
            if _below(hit.trail, candidate.trail) and "bar" in kinds(ctx, candidate)
        ),
        None,
    )
    tabs: dict[Trail, SHit] = {}
    for candidate in frame.hits:
        if (bar is None or _below(candidate.trail, bar.trail)) and TAB_ELEMENT in comps(ctx, candidate):
            tabs.setdefault(candidate.trail, candidate)
    order = list(tabs.values())
    given = [candidate.values.get((comps(ctx, candidate)[TAB_ELEMENT], ELEMENT_ID)) for candidate in order]
    ids = given if all(isinstance(i, int) for i in given) and len(set(given)) == len(given) else list(range(len(order)))
    mine = ids[next((i for i, candidate in enumerate(order) if candidate.trail == hit.trail), 0)] if order else 0
    for candidate, i in zip(order, ids, strict=True):
        path = (comps(ctx, candidate)[TAB_ELEMENT], TAB_SELECTED)
        if i == mine or candidate.values.get(path) is not False:  # one already unselected is left as it is (and kept)
            out.kept.append((candidate.trail, path, i == mine))
    if bar is not None:
        write(ctx, frame, bar, (comps(ctx, bar)[TAB_BAR], SELECTED_TAB), mine, out)


def slider_range(hit: SHit) -> tuple[float, float]:
    """A slider's (minimum, maximum): 0 and 1 where it holds none (a stored 0 is a value, not a missing one)."""
    minimum, maximum = (hit.values.get((uid,)) for uid in (S_MIN, S_MAX))
    return float(0.0 if minimum is None else minimum), float(1.0 if maximum is None else maximum)


def slide(ctx, frame, hits: list[SHit], point: tuple[float, float]) -> SOutcome | None:
    """A slider pressed or dragged: its value where the pointer is along it, in its steps."""
    hit = next((candidate for candidate in reversed(hits) if "slider" in kinds(ctx, candidate)), None)
    if hit is None:
        return None
    fraction_x, fraction_y = local(hit, *point)
    width, height = hit.size
    # an upright slider grows upwards
    fraction = min(1.0, max(0.0, 1.0 - fraction_y if height > width * 1.5 else fraction_x))
    minimum, maximum = slider_range(hit)
    steps = int(hit.values.get((S_STEPS,)) or 0)
    out = SOutcome()
    if steps > 0:
        step = round(fraction * steps)
        write(ctx, frame, hit, (S_STEP,), step, out)
        fraction = step / steps
    write(ctx, frame, hit, (S_VALUE,), minimum + (maximum - minimum) * fraction, out)
    return out


def scroll(ctx, frame, hits: list[SHit], steps: int, first: int) -> tuple[Trail, int] | None:
    """The wheel over a list or a grid: (the list's trail, its new first shown element); a grid moves by rows."""
    hit = next((candidate for candidate in reversed(hits) if "list" in kinds(ctx, candidate)), None)
    reach = _reach(frame, hit, first) if hit is not None else None
    if reach is None:
        return None
    across, last = reach
    new = max(0, min(first + steps * across, last))
    return (hit.trail, new) if new != first else None


def marks_content(ctx):
    """The test for a scroll panel's content: a widget a ``ScrollGroup`` marks (``scrollpanel.read``)."""
    return lambda hit: SCROLL_GROUP in comps(ctx, hit)


def scroll_panel(ctx, frame, hit: SHit, steps: int) -> SOutcome | None:
    """The wheel over a scroll panel moves its content (``scrollpanel``); None for any other widget or at an end."""
    if "scrollpanel" not in kinds(ctx, hit):
        return None
    found = scrollpanel.wheeled(frame, hit, steps, marks_content(ctx))
    return SOutcome(kept=[found]) if found is not None else None


def _reach(frame, hit: SHit, first: int) -> tuple[int, int] | None:
    """A list's elements in a row (a grid's columns, else 1) and the last first shown element it scrolls to."""
    items = [
        candidate
        for candidate in frame.hits
        if len(candidate.trail) == len(hit.trail) + 1 and candidate.trail[:-1] == hit.trail
    ]
    if not items:
        return None
    row = apply(items[0].matrix, 0, 0)[1]
    across = max(1, sum(1 for candidate in items if abs(apply(candidate.matrix, 0, 0)[1] - row) < 0.5))
    total = getattr(items[0].scope, "play_total", None)  # the data source's count (``playstate.seed``)
    full = int(total) if isinstance(total, int) and total > 0 else first + len(items)
    return across, max(0, full - len(items))


# drags other than a slider's: a scroll bar's handle, a draggable button


def begin_drag(ctx, frame, hits: list[SHit], point: tuple[float, float]) -> SDrag | None:
    """A press that starts a drag: on a scroll bar, or on a draggable button (at its position then)."""
    for hit in reversed(hits):
        k = kinds(ctx, hit)
        if "scrollbar" in k:
            return SDrag("scrollbar", hit.trail, point)
        if "draggable" in k:
            position = hit.values.get((POSITION,), fields.get(hit.element.node, "Position", (0.0, 0.0, 0.0)))
            return SDrag("draggable", hit.trail, point, (float(position[0]), float(position[1])))
    return None


def drag_to(ctx, frame, drag: SDrag, point: tuple[float, float], scrolls: dict) -> SOutcome:
    """The pointer dragged to ``point``: a scroll bar's handle moves along it and scrolls the list its ``ScrollInfo``
    is bound to (``scrolls``: the lists' first shown elements now), a draggable button moves with the pointer within
    its range; the button's ``DragStarted`` is held by the caller while the drag lasts."""
    out, hit = SOutcome(), by_trail(frame, drag.trail)
    if hit is None:
        return out
    if drag.kind == "scrollbar":
        _scroll_bar(ctx, frame, hit, point, scrolls, out)
        return out
    start_x, start_y = apply(invert(hit.matrix), *drag.start)
    end_x, end_y = apply(invert(hit.matrix), *point)
    scale_x, scale_y = (
        float(component)
        for component in tuple(hit.values.get((SCALE,), fields.get(hit.element.node, "Scale", (1.0, 1.0))))[:2]
    )
    turn = math.radians(float(hit.values.get((ROTATION,), fields.get(hit.element.node, "RotationAngle", 0.0)) or 0.0))
    # the move in the parent's units: the widget's own scale and turn
    delta_x, delta_y = (end_x - start_x) * scale_x, (end_y - start_y) * scale_y
    x = drag.origin[0] + delta_x * math.cos(turn) - delta_y * math.sin(turn)
    y = drag.origin[1] + delta_x * math.sin(turn) + delta_y * math.cos(turn)
    min_position, max_position = hit.values.get((MIN_POS,)), hit.values.get((MAX_POS,))
    ranged = hit.values.get((RESTRICTION,), IN_RANGE) == IN_RANGE
    if (
        ranged
        and isinstance(min_position, (tuple, list))
        and isinstance(max_position, (tuple, list))
        and tuple(min_position) != tuple(max_position)
    ):
        x, y = (
            min(max(x, float(min_position[0])), float(max_position[0])),
            min(max(y, float(min_position[1])), float(max_position[1])),
        )
    old = hit.values.get((POSITION,), fields.get(hit.element.node, "Position", (0.0, 0.0, 0.0)))
    write(ctx, frame, hit, (POSITION,), (x, y, float(old[2]) if len(old) > 2 else 0.0), out)
    return out


def _scroll_bar(ctx, frame, bar: SHit, point, scrolls: dict, out: SOutcome) -> None:
    """The handle where the pointer is along the bar, and the bound list's first element at that fraction."""
    across = bool(bar.values.get((HORIZONTAL,)))
    fraction_x, fraction_y = local(bar, *point)
    handle = _handle(ctx, frame, bar)
    span = (bar.size[0] if across else bar.size[1]) - ((handle.size[0] if across else handle.size[1]) if handle else 0)
    fraction = min(1.0, max(0.0, fraction_x if across else fraction_y))
    if handle is not None and span > 0:  # the engine places the handle: inferred, along the bar from its start
        position = tuple(handle.values.get((POSITION,), fields.get(handle.element.node, "Position", (0.0, 0.0, 0.0))))
        moved = (fraction * span, float(position[1])) if across else (float(position[0]), fraction * span)
        out.kept.append((handle.trail, (POSITION,), (*moved, float(position[2]) if len(position) > 2 else 0.0)))
    listed = scrolled_by(frame, bar)
    owner = by_trail(frame, bar.trail[:-1]) if listed is None else None
    if owner is not None and "scrollpanel" in kinds(ctx, owner):  # a panel's own bar, bound to its ScrollInfo
        state = scrollpanel.read(frame, owner, marks_content(ctx))
        if state is not None:
            out.kept.append(scrollpanel.moved(state, fraction * state.limit))
        return
    reach = _reach(frame, listed, scrolls.get(listed.trail, 0)) if listed is not None else None
    if reach is not None:
        across_count, last = reach
        out.scrolls.append((listed.trail, round(fraction * last / across_count) * across_count))


def _handle(ctx, frame, bar: SHit) -> SHit | None:
    """The scroll bar's handle: the child its ``Handle`` names, else one named so."""
    named = bar.values.get((HANDLE,))
    kids = [
        candidate
        for candidate in frame.hits
        if len(candidate.trail) == len(bar.trail) + 1 and candidate.trail[:-1] == bar.trail
    ]
    found = next((candidate for candidate in kids if isinstance(named, str) and candidate.trail[-1][0] == named), None)
    return found or next((candidate for candidate in kids if "handle" in (candidate.element.name or "").lower()), None)


def scrolled_by(frame, bar: SHit) -> SHit | None:
    """The list a scroll bar scrolls: the instance beside it whose property its ``ScrollInfo`` is bound to."""
    scope, guid = bar.scope, bar.trail[-1][0]
    for binding in scope.m_graph.bindings:
        ends = [*binding.sources, *binding.targets]
        if not any(end.kind == "path" and end.instance == guid and end.ids[:1] == [SCROLL_INFO] for end in ends):
            continue
        for end in ends:
            if end.kind == "path" and end.mode == bindings.CHILD and end.instance and end.instance != guid:
                found = by_trail(frame, (*bar.trail[:-1], (end.instance, bar.trail[-1][1])))
                if found is not None:
                    return found
    return None


# a toggle's and a combo box's entries


def entries(ctx, hit: SHit, models=None) -> list[str]:
    """A toggle's or a combo box's entries, as the list shows them: the elements of the array its ``Entries`` holds
    (the game's data or the sample values; their names where the game's data has them), else the values of the
    enum of the field its index is bound to. At least two for a toggle (it flips)."""
    combo = "combo" in kinds(ctx, hit)
    value = hit.values.get((COMBO_ENTRIES if combo else SWITCH_ENTRIES,))
    found = _array(ctx, value.base if isinstance(value, SGivenObject) else value)
    if not found and not combo:
        found = _enum_entries(ctx, hit, models)
    return found or ([] if combo else [tr("ui.play_entry", n=1), tr("ui.play_entry", n=2)])


def _array(ctx, value) -> list[str]:
    if not isinstance(value, SGameObjectRef):
        return []
    game, key = getattr(ctx, "m_game_data", None), value.key
    nodes = game.elements(key) if game is not None and hasattr(game, "elements") else None
    if nodes:
        return [
            game.m_assets.name(node[0], ctx.m_language) or tr("ui.play_entry", n=i + 1) for i, node in enumerate(nodes)
        ]
    prefix, seen = f"{key}/", set()
    for sample_key in ctx.m_samples.given_under(prefix):
        part = sample_key[len(prefix) :].split("/", 1)[0]
        if len(part) == 8 and int(part, 16) >= ELEMENT:
            seen.add(int(part, 16) - ELEMENT)
    return [tr("ui.play_entry", n=i + 1) for i in range(max(seen) + 1)] if seen else []


def _enum_entries(ctx, hit: SHit, models) -> list[str]:
    """The names of the enum the toggle's index is written back to (its field's type in the game's data classes)."""
    from ..sources import enums117

    found = setting_for(ctx, None, hit, (SWITCH_INDEX,)) if models is not None else None
    name = found[0].rsplit(".", 1)[-1] if found else ""
    kind = next(
        (
            member.type
            for class_def in getattr(models, "m_classes", {}).values()
            for member in class_def.fields
            if member.name == name
        ),
        "",
    )
    space, _, enum = kind.partition(".")
    folder = {"halo": enums117.LUA_ENGINE, "datasets": enums117.LUA_DATASETS}.get(space)
    tree = getattr(ctx.m_files, "m_tree", None)
    if not folder or not enum or tree is None or not tree.exists(f"{folder}{enum}.lua"):
        return []
    parsed = enums117.read_lua_enum(tree.read(f"{folder}{enum}.lua").decode("utf-8", "replace"))
    return (
        [value_name for value_name, _ in parsed.values if value_name not in ("Invalid", "Count")]
        if parsed is not None
        else []
    )


def pick_entry(ctx, frame, combo: SHit, index: int) -> SOutcome:
    """A combo box's entry chosen from its list: its ``SelectedIndex`` (and the index property its placing binds two
    ways, which the file passes on), the list closed."""
    out = SOutcome()
    write(ctx, frame, combo, (COMBO_INDEX,), index, out)
    if not out.choices:
        for path in _two_way_paths(combo):
            write(ctx, frame, combo, path, index, out)
    write(ctx, frame, combo, (COMBO_OPEN,), False, out)
    return out


def _two_way_paths(hit: SHit) -> list[tuple]:
    """The own properties of an instance its placing binds two ways (an index the file passes on)."""
    out = []
    for binding in hit.scope.m_graph.bindings:
        if binding.operator == TWO_WAY and binding.sources and binding.targets:
            for end in (binding.sources[0], binding.targets[0]):
                if end.kind == "path" and end.instance == hit.trail[-1][0] and len(end.ids) == 1:
                    out.append(tuple(end.ids))
    return out


def wheel_focus(ctx, frame, point: tuple[float, float]) -> tuple[SHit, int] | None:
    """The radial wheel's element under the pointer, by its segment (the angle from the wheel's centre): the
    wheel's hit and the element's index."""
    for wheel in reversed(frame.hits if frame is not None else ()):
        if "wheel" not in kinds(ctx, wheel):
            continue
        items = [
            candidate
            for candidate in frame.hits
            if len(candidate.trail) == len(wheel.trail) + 1 and candidate.trail[:-1] == wheel.trail
        ]
        if not items:
            continue
        centre_x, centre_y = apply(wheel.matrix, 0, 0)
        spots = [
            (apply(candidate.matrix, candidate.size[0] / 2, candidate.size[1] / 2), candidate.trail[-1][1] or 0)
            for candidate in items
        ]
        reach = max(math.hypot(x - centre_x, y - centre_y) for (x, y), _ in spots)
        distance_to_centre = math.hypot(point[0] - centre_x, point[1] - centre_y)
        if reach <= 0 or distance_to_centre > reach * 1.6 or distance_to_centre < reach * 0.15:
            continue
        angle_rad = math.atan2(point[0] - centre_x, -(point[1] - centre_y))
        return wheel, min(
            spots,
            key=lambda spot, wheel_centre=(centre_x, centre_y), wheel_angle=angle_rad: _apart(
                spot[0], wheel_centre, wheel_angle
            ),
        )[1]
    return None


def _apart(spot: tuple[float, float], centre: tuple[float, float], angle_rad: float) -> float:
    """How far a point's angle around ``centre`` (from straight up, clockwise) lies from ``angle_rad``."""
    difference = abs(math.atan2(spot[0] - centre[0], -(spot[1] - centre[1])) - angle_rad) % (2 * math.pi)
    return min(difference, 2 * math.pi - difference)


# what a widget shows or starts


def tip(ctx, hits: list[SHit]) -> str:
    """The info tip of the topmost widget under the pointer that has one: its text line, the asset it is about (name
    and description from the game's data), else the definition's number."""
    for hit in reversed(hits):
        components = comps(ctx, hit)
        if INFO_TIP not in components:
            continue
        uid = components[INFO_TIP]
        text, ref, guid = (hit.values.get((uid, property_id)) for property_id in (TIP_TEXT, TIP_REF, TIP_GUID))
        lines = []
        if isinstance(text, str) and text.strip():
            lines.append(ctx.m_files.text_of(text.strip(), ctx.m_language) or text)
        game = getattr(ctx, "m_game_data", None)
        if isinstance(ref, int) and ref > 0 and game is not None:
            lines += [
                line_text
                for line_text in (
                    game.m_assets.name(ref, ctx.m_language),
                    game.m_assets.description(ref, ctx.m_language),
                )
                if line_text
            ]
        if not lines and isinstance(guid, int) and guid > 0:
            lines.append(tr("ui.play_tip_definition", guid=guid))
        if lines:
            return "\n".join(dict.fromkeys(lines))
    return ""


def scene_link(ctx, hit: SHit, current: str) -> tuple[str, str] | None:
    """Where a click of the widget goes: (a scene file to open, the note to show), or None when its release starts
    nothing in the game's data. A field ``Open<Name>`` names the scene ``<name>scene``; any other event is named."""
    mouse_component = _mouse(ctx, hit)
    events = [(ON_RELEASE,), *([(mouse_component, M_UP)] if mouse_component is not None else [])]
    for binding in hit.scope.m_graph.bindings:
        if not any(
            _on(source_end, hit.scope, hit.element.guid, event) for source_end in binding.sources for event in events
        ):
            continue
        for target_end in binding.targets:
            found = (
                _field(ctx, None, hit, target_end, 99)
                if target_end.kind == "path" and target_end.mode == bindings.SELF
                else None
            )
            if found is not None:
                return _scene_of(ctx, found[0], current)
    return None


def _scene_of(ctx, name: str, current: str) -> tuple[str, str]:
    parts = name.split(".")
    for part in reversed(parts):
        for verb in ("Open", "Show"):
            if part.startswith(verb) and len(part) > len(verb):
                base = part[len(verb) :].lower()
                for key in (f"{base}scene", base, f"{base.removesuffix('scene')}scene"):
                    entry = ctx.m_files.m_entries.get(key)
                    if entry is not None and entry.kind == "SC" and key != current:
                        return key, tr("ui.play_opens_scene", scene=key)
                return "", tr("ui.play_opens_not_scene", name=part[len(verb) :])
    return "", tr("ui.play_fires_event", name=".".join(parts[1:]) or name)
