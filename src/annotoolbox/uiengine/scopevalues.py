"""What the preview's bindings pass around while a template is placed: the ids and limits of the engine's built-in
properties (``SIZE``, ``ALPHA``, the Animator's), a game object's reference and the fields written into it
(``SGameObjectRef``, ``SGivenObject``), a list item's slot, the axis helpers of a vector value, and the keys under which
a placing is kept (``canon``, ``inputs_key``). ``scope.CScope`` evaluates the bindings; ``scopeinfo`` reads one file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from ..formats import phoenixedit
from . import fields
from .viewmodels import CSamples

ENUM_BOOLEAN, ENUM_VALUE = "d7ef3d58", "6c4a2404"  # the enum operators that read an enum asset
ENUM_CONVERTERS = (ENUM_BOOLEAN, ENUM_VALUE)
TWO_WAY = "bba41a31"  # TwoWayAssign
EVENT_FLAGS = ("c32c7054", "130e634e")  # EventToTrue, EventToFalse
# below FADED the design view shows the widget (layout.HIDDEN_ALPHA)
ALPHA, FADED = phoenixedit.BUILTIN["AlphaTint"], 0.01
ANIMATOR = "d2506d55"  # the Animator component: StartValue, EndValue, CurrentValue (docs/ui/117/components.md)
ANIM_START, ANIM_END, ANIM_CURRENT = 0x71047B15, 0x7BEB711E, 0x7FB90677
ANIM_GO, ADDED = 0x78773C49, phoenixedit.BUILTIN["AddedToScene"]  # the Animator's Start action; fired at opening
ANIM_RAN = (0x7B18ECA5, 0x7631EFBB)  # the Animator's Started and Completed events (Tween's)
ANIMATION, START = 2, phoenixedit.BUILTIN_ANIMATION["Start"]  # an end on an animation (DataMode 2) and its Start action
UI_SCALING = "b94942af"  # the UIScaling component, by its template GUID's first part
POINTER_WORDS = ("enter", "leave", "hover", "press", "release", "click", "focus")  # what the pointer or focus fires
# the mouse handler's OnMouseEnter and OnMouseLeave, the button's OnEnter: read by path, so no name to match
POINTER_EVENTS = frozenset({0x70993B24, 0x74A6DB95, 0x37FBD979})
# FalseToTrueChange, TrueToFalseChange, ValueChange: events of a game value changing, not of the scene's opening
SELECTION_ANIMATIONS = ("select", "deselect")  # what a widget plays when picked and let go (files: "DeSelect" too)
# [I] words of an animation's name for a state the design view does not assume (ui-editor.md "The design view"); a
# "Default" or "Unlocked" look is the widget at rest and is not among them. "enabled" is, though a widget at rest is
# enabled: it is the way back from "Disabled", and without it the shipped disabled overlays would show
STATE_WORDS = frozenset({"disabled", "enabled", "locked", "press", "pressed", "selected", "deselected"})
CHANGE_EVENTS = ("f8fa428f", "5b0e8ff5", "4c9ce34d")

SIZE, SCALE = phoenixedit.BUILTIN["Size"], phoenixedit.BUILTIN["Scale"]
DATA_SOURCE, DATA_ITEM = 0x30000001, 0x30000002  # a list's array; the element (or its index) an item gets
COMPUTED = (SIZE, phoenixedit.BUILTIN["BoundingBoxSize"])  # read from the placed widget, not from its stored fields
# a label's DisplayedText and DisplayedSize: its text as laid out
DISPLAYED = (phoenixedit.BUILTIN["DisplayedText"], phoenixedit.BUILTIN["DisplayedSize"])
PASSES = 12  # a value one binding writes may be another one's source: passes until nothing changes, at most
SHARES = 8  # exchanges of shared objects' fields with the placed files, at most (``Scope._share``)
GIVEN, OWN = "<given>", "<own>"  # who wrote an object's fields besides the placed instances (``Scope.shared``)
STORED = "<stored>"  # what the placing instance stores below the property: this file reads it, it is not shared
MISSING = object()
ALL = ("child", "*")  # in ``Scope._plan``: what reads a computed size, which every write to a child may change
OWN_TYPES = {0: "bool", 1: "int", 2: "int", 3: "float", 4: "string", 18: "color"}  # PropertyType -> value type
BLANK = "<a game object holding no given value>"  # ``canon``
# PropertyType AnyGameObject and ObjectReference (docs/formats/phoenix-scene-format.md)
GAME_OBJECT_TYPES = (16, phoenixedit.PROPERTY_TYPES["gameobject"])
FIRES_DEPTH = (
    6  # bindings followed back from an Animator's start to the scene's opening (``openingevents.COpeningEvents.fires``)
)


@dataclass(frozen=True)
class SGameObjectRef:
    """A game object as the preview knows it: the sample key its fields are read under. ``holder``: inside a file,
    the instance whose own object it is (two instances of one widget file own objects of one key); never passed on."""

    key: str
    holder: str | None = None


@dataclass(frozen=True)
class SListSlot:
    """The element a list's item stands for: its game object and its index in the array."""

    element: SGameObjectRef
    index: int
    item: str | None  # the GUID of the item instance (the list file's one child)
    given: tuple[tuple[tuple[int, ...], object], ...] = ()  # what the game gives the item over all items (compares)


def axis(value, field: int):
    """One part of a value: ``field`` 1 the whole, 2 / 3 / 4 x / y / z."""
    if field == 1 or not isinstance(value, (tuple, list)):
        return value
    return value[field - 2] if field - 2 < len(value) else None


def with_axis(old, field: int, value, size: int = 3):
    """``old`` with one part (or the whole, ``field`` 1) replaced by ``value``."""
    if field == 1:
        return value
    if isinstance(value, (tuple, list)):  # a whole vector into one axis: that axis of it
        value = value[field - 2] if field - 2 < len(value) else (value[0] if value else 0.0)
    base = list(old) if isinstance(old, (tuple, list)) else [0.0] * size
    while len(base) < field - 1:
        base.append(0.0)
    base[field - 2] = value
    return tuple(base)


def scaled_axes(node: dict, written, sized: tuple[float, float]) -> tuple[float, float]:
    """A picture's scale when both its ``Size`` (``sized``: as a scale) and its ``Scale`` (``written``) are written:
    each axis from the scale where it differs from the stored one (it was written), else from the size [I]: a write
    of one axis keeps the other as stored (layout.md "Scale is the size")."""
    stored = fields.get(node, "Scale") or (1.0, 1.0, 1.0)
    return tuple(
        scale if isinstance(scale, (int, float)) and abs(scale - float(kept)) > 1e-6 else by_size
        for scale, kept, by_size in zip(written[:2], stored[:2], sized, strict=True)
    )


def builtin_value(node: dict, uid: int):
    """The stored value behind a built-in property of an instance (its field of the same name)."""
    builtin = fields.BUILTIN_BY_ID.get(uid)
    if builtin is None or builtin.kind != "property":
        return None
    return fields.get(node, builtin.name)


def animated_end(node: dict, path: tuple[int, ...], stored: dict, written: dict, default=lambda _uid: None):
    """In the design view, what an instance's ``Animator`` holds once its animation has run: its ``EndValue`` for a
    read of its ``CurrentValue`` while the instance stores the start there (the main menu's panels slide in from
    -30 to 40: layout.md "Values the game gives at run time"), or stores neither and the component declares them
    alike (``default``: a property id -> its declared default). None for any other read."""
    if len(path) != 2 or path[1] != ANIM_CURRENT:
        return None
    animators = {int(fields.get(component, "UniqueId", 0) or 0) for component in phoenixedit.objects(node, "Components")
                 if (fields.get(component, "ComponentTemplate") or "").startswith(ANIMATOR)}  # fmt: skip
    if path[0] not in animators:  # an instance may hold several (a text's show and hide)
        return None
    start, now = stored.get((path[0], ANIM_START), default(ANIM_START)), stored.get(path, default(ANIM_CURRENT))
    if now is None or now != start:
        return None
    return written.get((path[0], ANIM_END), stored.get((path[0], ANIM_END)))


def is_state_animation(name: str) -> bool:
    """Whether an animation's name is one of a widget state (``Disabled``, ``LockedState``, ``SelectedPress``,
    ``Deselect``), by its words."""
    words = {word.lower() for word in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", name)}
    return name.lower() in SELECTION_ANIMATIONS or bool(words & STATE_WORDS)


def pointer_ends(graph, found: list, names: dict[int, str], field_name=lambda _uid: "") -> frozenset[int]:
    """The ends the design view must not fade in: those only animations drive that the pointer starts (a hover
    overlay: from an own property ``-Enter``, ``-Leave``, a mouse handler's events or a field of one such as
    ``-Events.Leave``, named by ``field_name``, whatever else starts them waiting for a value to change) or that
    play a widget state (``is_state_animation``). An animation the opening does start still writes its values.
    ``found``: the file's animations; ``names``: its own properties by id."""
    changes = {end.ids[0] for b in graph.bindings if b.operator in CHANGE_EVENTS for end in b.targets
               if end.kind == "own"}  # fmt: skip

    def named(end) -> str:
        if end.kind == "own":
            return names.get(end.ids[0], "")
        return field_name(end.ids[-1]) if end.kind == "path" and len(end.ids) > 1 and end.ids[0] in names else ""

    def by_pointer(end) -> bool:
        if end.kind == "path" and end.ids and end.ids[-1] in POINTER_EVENTS:
            return True
        return any(word in (named(end) or "").lower() for word in POINTER_WORDS)

    starts: dict[str, list[tuple[bool, bool]]] = {}  # per animation: (by the pointer, by a changed value) per start
    for binding in graph.bindings:
        hover = any(by_pointer(end) for end in binding.sources)
        changed = any(end.kind == "own" and end.ids[0] in changes for end in binding.sources)
        for end in binding.targets:
            if end.mode == ANIMATION and end.ids[-1:] == [START] and end.steps:
                starts.setdefault(end.steps[-1][1], []).append((hover, changed))
    pointer, other = set(), set()
    for animation in found:
        held = starts.get(animation.guid, [])
        overlay = any(hover for hover, _ in held) and all(hover or changed for hover, changed in held)
        overlay = overlay or is_state_animation(animation.name)
        (pointer if overlay else other).update(track.end for track in animation.tracks)
    return frozenset(pointer - other)


def fades_in(graph, guid: str | None, never: frozenset[int] = frozenset()) -> bool:
    """Whether the file writes the ``AlphaTint`` of its instance ``guid``: a binding's target or an animation track's
    end (an end no binding only reads). An alpha of 0 nothing writes is a helper the game never shows (the object
    menus' ``ui_mask``), which the design view leaves hidden, as it does the ends ``never`` (``pointer_ends``);
    without a graph or an instance, True (as before)."""
    if graph is None or not guid:
        return True
    read = {end.index for binding in graph.bindings for end in binding.sources}
    written = {end.index for binding in graph.bindings for end in binding.targets}
    return any(
        end.kind == "path" and end.instance == guid and end.ids[:1] == [ALPHA]
        and (end.index in written or end.index not in read) and end.index not in never
        for end in graph.ends
    )  # fmt: skip


def truthy(value) -> bool:
    """A value read as a flag: none, false, zero and the empty text are off."""
    return value not in (None, False, 0, 0.0, "")


def first_entry(ctx, enum: str | None) -> int | None:
    """The first entry of an enum asset (its UniqueId): what an enum the game fills reads in the design view while its
    value is unknown (a popup's state: closed), as an enum loader shows its first entry."""
    root = ctx.root(enum) if enum else None
    entries = phoenixedit.objects(root, "EnumEntries") if root is not None else []
    found = int(fields.get(entries[0], "UniqueId", 0) or 0) if entries else 0
    return found or None


@dataclass(frozen=True)
class SGivenObject:
    """A game object property of a placed widget file with fields the placing file wrote into it (the text plane,
    alignment and sizing of a text file's layout object): the placed file reads these fields as written."""

    base: object  # the value passed for the property itself (a ``SGameObjectRef``), None if none
    fields: tuple[tuple[tuple[int, ...], object], ...]  # (path below the property, value), sorted
    local: tuple[tuple[tuple[int, ...], object], ...] = ()  # what the instance stores there: read, not shared


def inputs_of(overrides: dict, node: dict | None = None) -> dict[int, object]:
    """The values an instance passes into its widget file's own properties (the ids below the built-ins); fields
    written below one of them come as a ``SGivenObject``, those the instance only stores (an author's preview text)
    as its ``local`` ones. ``node``: the instance, whose own components' values are not passed."""
    out: dict[int, object] = {
        path[0]: value for path, value in overrides.items() if len(path) == 1 and path[0] < 0x80000000
    }
    comps = (
        {int(fields.get(component, "UniqueId", 0) or 0) for component in phoenixedit.objects(node, "Components")}
        if node
        else ()
    )
    stored = fields.property_values(node) if node else {}
    nested: dict[int, list] = {}
    for path, value in overrides.items():
        if len(path) > 1 and path[0] < 0x80000000 and path[0] not in comps:
            nested.setdefault(path[0], []).append((tuple(path[1:]), value))
    for uid, given in nested.items():
        base = out.get(uid)
        if isinstance(base, SGivenObject):  # an object handed on with fields its file wrote: those win
            given, base = list({**dict(given), **dict(base.fields)}.items()), base.base
        local = [(path, value) for path, value in given if stored.get((uid, *path), MISSING) == value]
        written = [entry for entry in given if entry not in local]
        out[uid] = SGivenObject(base, tuple(sorted(written, key=lambda entry: entry[0])),
                               tuple(sorted(local, key=lambda entry: entry[0])))  # fmt: skip
    return out


def passed(reference: SGameObjectRef, known: dict[tuple[int, ...], object]):
    """A game object as a file passes it on (into a placed file, or back as an output): its key, with the fields
    written into it that the receiver does not know yet, as a ``SGivenObject`` (layout.md "Values the game gives at
    run time": objects are shared)."""
    base = SGameObjectRef(reference.key)
    return SGivenObject(base, tuple(sorted(known.items(), key=lambda kv: kv[0]))) if known else base


def canon(samples: CSamples, element: SGameObjectRef) -> object:
    """A list's element as a part of what is kept: one under which no value is given stands for any such, since every
    value read under it is made up the same way (the elements of a list the game fills share their bindings;
    docs/tool-suite.md section 20, "Speed")."""
    return BLANK if samples.blank(element.key) else element


def inputs_key(samples: CSamples, inputs: dict[int, object]) -> str:
    """What a file is given, as a part of what is kept: a game object in it holding no given value as any such
    (``canon``), so the elements of a list share what they pass into their widget files too."""

    def one(value):
        if isinstance(value, SGivenObject):
            return replace(value, base=one(value.base))
        return canon(samples, value) if isinstance(value, SGameObjectRef) else value

    return repr(sorted(((k, one(value)) for k, value in inputs.items()), key=lambda kv: kv[0]))
