"""Placeholder data for the preview: where a binding reads a game value the sample values do not hold, a value of
the kind the binding needs is made up - text of a fitting length, a plausible number, a neutral picture named after
its slot - so a scene the game fills at run time previews whole and coherent. A flag is not made up: it takes the
typical state a name or the file says, else nothing is written (``flag_for``).

``guess(binding, index, describe, locked)`` gives the value for one source of a binding; ``Samples.placeholder`` keeps
it, marked as generated. docs/apps/ui-editor.md "Sample values and placeholders".
"""

from __future__ import annotations

import re
from collections.abc import Callable

from ..formats import phoenixedit, phoenixfields
from ..uicore.drawlist import SLOT
from . import fieldtypes, operators, previewdefaults, scrollpanel, textnumbers
from .measured import listrules

PICTURE = SLOT  # a DynamicImageId the canvas draws as a named stand-in
# [I] sample texts of our own, plainly marked as samples (no game text exists for what the game writes at run time), in
# three lengths to suit a header, a line and a description
TEXTS = {
    "short": "Sample text",
    "medium": "Sample text of a label line",
    "long": "Sample text of a longer description that wraps over several lines in a wide label of the panel.",
}
TIME_WORDS = ("timer", "time", "duration", "countdown", "remaining")  # a text that shows a time
SAMPLE_TIME = "12:30"
# [I] sample values of our own, by the words of a property's name: no game value exists for them
NUMBERS = (("percent", 75.0), ("progress", 0.6), ("ratio", 0.6), ("factor", 1.0), ("count", 12),
           ("amount", 250), ("money", 1500), ("cost", 1500), ("price", 1500), ("index", 0), ("level", 3),
           ("tier", 3))  # fmt: skip
FILLERS = frozenset((*TEXTS.values(), SAMPLE_TIME))  # the texts the preview makes up
COUNT_WORDS = ("amount", "count", "money", "cost", "price", "percent", "level", "tier", "quantity", "population")
ID_NAMES = ("id", "guid", "assetguid", "refguid")
# a text slot's picture
PICTURE_WORDS = ("icon", "image", "picture", "portrait", "artwork", "emblem", "logo", "model2d")
PICTURE_TEXT_WORDS = ("text", "label", "name", "title", "caption", "tooltip", "desc", "header", "info")
BOOL_FAMILIES = {"Logical"}
NUMBER_FAMILIES = {"Numerical", "Maths", "Comparison"}
TEXT_IDS = {phoenixedit.BUILTIN["Text"]}  # a label's Text
PICTURE_IDS = {phoenixedit.BUILTIN["DynamicImageId"]}  # an image's DynamicImageId
# a label's TextPlane: a layout object nobody fills holds 0 in the game, and a plane of 0 takes the text's size
# (the options tabs' texts: layout.md "Values the game gives at run time")
PLANE_IDS = {phoenixedit.BUILTIN["TextPlane"]}
FIXED = {"AlphaTint": 1.0, "LocalizationId": None, "ZIndex": None, "Repeat": None}  # not filled by kind
# [I] ours, by name: flags whose typical state is off: the overlay or message they show is the exception (a lock is ``is_locked``)
EXCEPTIONS = ("disable", "error", "warning", "invalid", "blocked", "forbid", "fail", "denied", "unavailable",
              "insufficient", "notenough", "missing", "empty", "editactive", "editmode")  # fmt: skip
USUAL = ("enable", "available", "valid")  # their opposites, checked after them ("invalid" holds "valid")
# a designer's switch the game never turns on: its magenta stand-ins (the object menus' "Holder"s) stay hidden
TEST_WORDS = frozenset({"test", "debug", "dummy", "testing"})
SELECTED = ("selected", "seleted")  # a selection flag; the game's tab data spells it "IsSeleted"
ELEMENT = 0x90000000  # a list's element i in a sample key (``listlayout.ELEMENT``)


def is_filler(value) -> bool:
    """Whether a label's text is one the preview made up: a filler text or a typed sample number."""
    return isinstance(value, textnumbers.CTypedSample) or value in FILLERS


def is_locked(ctx, key: str | None = None) -> bool:
    """Whether the preview shows what is locked as locked: the preview's defaults decide (all unlocked by default,
    ``previewdefaults``); under the game object ``key`` a GUID given there that the defaults lock shows its lock.
    ``ctx`` is the ``layout.Context``."""
    defaults = previewdefaults.current(ctx)
    if key and defaults.locked and ctx is not None:
        samples = ctx.m_samples
        for k in samples.given_under(key + "/"):
            value = samples.m_values.get(k)
            if isinstance(value, int) and not isinstance(value, bool) and defaults.is_locked(value):
                return True
    return defaults.is_locked()


def named(binding, index: int, describe: Callable[[object], tuple[str, str]], defaults):
    """What the preview's defaults give a source whose name, or its target's, names a value of the player's game
    (a character's name, money, a gamepad or multiplayer flag: ``previewdefaults``); None for any other."""
    names = [describe(binding.sources[index])[1], *(describe(end)[1] for end in binding.targets)]
    for target in binding.targets:
        text = target.kind == "path" and target.ids and target.ids[-1] in TEXT_IDS
        vtype = "string" if text else describe(target)[0]
        for name in filter(None, names):
            found = {"string": previewdefaults.text_for, "bool": previewdefaults.bool_for}.get(
                vtype, previewdefaults.number_for if vtype in ("int", "float") else None
            )
            value = found(name, defaults) if found else None
            if value is not None:
                return value
    return None


def state_for(name: str, is_locked: bool = False) -> bool | None:
    """The typical state of a flag of this name: off for a lock (unless ``locked``), an error, a warning, an empty
    list or a designer's test switch (a whole word: ``ActivateTest``, not ``Latest``), on for their opposites; None
    where the name says nothing."""
    if TEST_WORDS & {word.lower() for word in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", name)}:
        return False
    low = name.lower().replace("_", "").replace("-", "")
    if "unlock" in low:
        return not is_locked
    if "lock" in low:
        return is_locked
    if any(word in low for word in EXCEPTIONS):
        return False
    if any(word in low for word in USUAL):
        return True
    return None


def closed_for(names: list[str]) -> bool | int | None:
    """The typical state of what stands closed by default. An info corner popup (``CInfocornerPopupData``) is not open:
    its ``IsVisible`` is off and its ``Data.InfotipGUID`` names no info tip. A picture's pagination is not active (the
    game's recordings hold only the single picture). None for any other path of field names."""
    low = [name.lower().lstrip("-") for name in names]
    if low[-2:] == ["imagepagination", "isactive"]:
        return False
    if not any("infocorner" in name and ("data" in name or "popup" in name) for name in low[:-1]):
        return None
    return {"isvisible": False, "infotipguid": 0}.get(low[-1]) if low else None


def selection_for(name: str, key: str, first_of: Callable[[int], bool | None] = lambda _: None,
                  index_of: Callable[[str], int | None] = lambda _: None) -> bool | None:  # fmt: skip
    """The typical state of a selection flag of this name read at the sample key ``key``: one of a group is
    selected, the first, as the game opens a tab bar or a menu on its first entry. The nearest group above the flag
    decides: a list (its element 0, or the one ``index_of(the list's key)`` names: a tab Play mode selected) or
    child objects of one class side by side (``first_of(field id)``, the data classes' order: a menu's first access
    button); none: off. None where the name says nothing (layout.md "Values the game gives at run time")."""
    low = name.lower().replace("_", "")
    if not any(word in low for word in SELECTED):
        return None
    parts = key.split("/")
    ids = [(i, int(part, 16)) for i, part in enumerate(parts) if i and len(part) == 8]
    for at, uid in reversed(ids[:-1]):
        if uid >= ELEMENT:
            chosen = index_of("/".join(parts[:at]))
            return listrules.opens_selected(uid - ELEMENT) if chosen is None else uid - ELEMENT == chosen
        if (first := first_of(uid)) is not None:
            return first and listrules.opens_selected(0)
    return False


def _through(binding, is_wanted: bool) -> bool | None:
    """The flag that gives a binding's target ``want`` through its operator (an inverted flag is the opposite)."""
    for candidate in (True, False):
        out = operators.evaluate(binding.operator, [candidate] * len(binding.sources))
        if out and out[0] is not None and bool(out[0]) == is_wanted:
            return candidate
    return None


def _named_state(binding, index: int, describe, is_locked: bool) -> bool | None:
    """The flag the names say for source ``index``: its own name, else a target's through the operator."""
    own = state_for(describe(binding.sources[index])[1], is_locked)
    if own is not None:
        return own
    for target in binding.targets:
        want = state_for(describe(target)[1], is_locked)
        if want is not None and (found := _through(binding, want)) is not None:
            return found
    return None


def flag_for(binding, index: int, describe: Callable[[object], tuple[str, str]], is_locked: bool,
             stored: Callable[[object], object] | None = None, readers: tuple = ()) -> bool | None:  # fmt: skip
    """A flag for source ``index``: the typical state its own name or a target's name says (``state_for``), else
    what the names say at the other bindings reading the same game value (``readers``: (binding, index) pairs; one
    value, one state: an edit mode's flag hides its info panel too), else the flag a target stores (a layer the file
    keeps hidden, shown by the game at times: a drag hint), through the binding's operator. None without any of these:
    nothing is made up, and what the flag feeds keeps its stored or declared default."""
    for reader, i in ((binding, index), *readers):
        found = _named_state(reader, i, describe, is_locked)
        if found is not None:
            return found
    for target in binding.targets if stored is not None else ():
        if isinstance(kept := stored(target), bool) and (found := _through(binding, kept)) is not None:
            return found
    return None


def text_for(name: str) -> str:
    """A filler text whose length suits a property of this name (a header short, a description long)."""
    low = name.lower()
    if any(word in low for word in TIME_WORDS):
        return SAMPLE_TIME
    if any(word in low for word in ("header", "title", "name", "caption", "button", "label")):
        return TEXTS["short"]
    if any(word in low for word in ("desc", "info", "tooltip", "hint", "body", "paragraph")):  # a bare "Text": medium
        return TEXTS["long"]
    # a number shown as text: the value the game counts at run time
    if low in ID_NAMES or any(word in low for word in COUNT_WORDS):
        return str(number_for(name))
    return TEXTS["medium"]


def number_for(name: str):
    low = name.lower()
    return next((number for word, number in NUMBERS if word in low), 42)


def is_picture_name(name: str) -> bool:
    """Whether a text property of this name holds a picture's name (``Icon``, ``Model2D``), not the text shown with
    one (``IconText``)."""
    low = name.lower()
    return any(word in low for word in PICTURE_WORDS) and not any(word in low for word in PICTURE_TEXT_WORDS)


def _by_type(vtype: str, name: str):
    if name in FIXED:
        return FIXED[name]
    if vtype == "bool":
        return True
    if vtype in ("float", "int"):
        return number_for(name)
    if vtype == "string":
        return PICTURE + name if is_picture_name(name) else text_for(name)
    return None  # a colour among them: a made-up one would replace the stored tint


def by_game_type(value, names: list[str]):
    """``value``, a guess made from names, corrected where the game's class tables type the field (``fieldtypes``) as
    something else: a flag for a bool field, a number for a number, a text for a string; unchanged where they say
    nothing, where it fits, or where it is a picture's name."""
    if isinstance(value, str) and value.startswith(PICTURE):
        return value
    path = tuple(names[1:] if names[:1] == ["SceneData"] else names)
    kind = fieldtypes.kind_of(fieldtypes.roots_with({path[0]}), path) if path else None
    if kind == "bool" and not isinstance(value, bool):
        return True
    if kind == "number" and (value is None or isinstance(value, (bool, str)) and not str(value).isdigit()):
        return number_for(path[-1])
    if kind == "string" and (value is None or isinstance(value, (bool, int, float))):
        return text_for(path[-1])
    return value


def target_kind(uid: int) -> tuple[str, str]:
    """(value type, name) of a built-in property a binding writes (``fields.BUILTINS``)."""
    builtin = phoenixfields.BUILTIN_BY_ID.get(uid)
    return (builtin.vtype, builtin.name) if builtin is not None else ("value", "")


CONDITION_INPUT = {"IfTrueAssign": 1, "IfFalseAssign": 1, "IfTrueFalseAssign": 2}  # the one input that is the flag


def condition_input(op_name: str) -> int | None:
    """Which input of the operator ``op_name`` is the flag it chooses by (``IfTrueAssign`` and ``IfFalseAssign``: the
    second, ``IfTrueFalseAssign``: the third); None for an operator with no such single input. The logical operators
    take every input as a flag (``condition_inputs``)."""
    return CONDITION_INPUT.get(op_name)


def condition_inputs(op_name: str, count: int) -> tuple[int, ...]:
    """The inputs of the operator ``op_name`` (with ``count`` inputs) that are flags."""
    found = condition_input(op_name)
    if found is not None:
        return (found,) if found < count else ()
    op = next((op for op in operators.OPERATORS.values() if op.name == op_name), None)
    return tuple(range(count)) if op is not None and op.family in BOOL_FAMILIES else ()


def _is_condition(op, index: int) -> bool:
    """Whether input ``index`` of the operator is a flag it chooses by."""
    return condition_input(op.name) == index or op.family in BOOL_FAMILIES


def _compared(binding, index: int, describe: Callable[[object], tuple[str, str]], name: str):
    """A placeholder for source ``index`` of an equality, typed by the text or picture it is held against (a constant's
    type, an own property's type), not by the flag the comparison writes. None for any other: a number or a flag
    compared stays as the target's flag makes it - typed as numbers, two equal samples (a scroll's content and
    visible size) compare equal and the elements they decide went 45 wrong in 10 scenes against the running game."""
    op = operators.OPERATORS.get(binding.operator)
    if op is None or op.name not in ("Equal", "NotEqual"):
        return None
    for other in (end for i, end in enumerate(binding.sources) if i != index):
        if other.kind == "constant" and isinstance(other.value, tuple):
            vtype = "string" if isinstance(other.value[1], str) else "value"
        else:
            vtype = describe(other)[0]
        if vtype == "picture":
            return PICTURE + (name or "picture")
        if vtype == "string":
            return _by_type(vtype, name)
    return None


def guess(binding, index: int, describe: Callable[[object], tuple[str, str]], is_locked: bool = False, defaults=None,
          stored: Callable[[object], object] | None = None, readers: tuple = ()):  # fmt: skip
    """A placeholder for source ``index`` of ``binding``: what the preview's ``defaults`` give its name (``named``),
    else by the operator's family where it decides the kind, else by the target; ``describe(end)`` gives (value
    type, name) of a target end (``target_kind`` for built-ins), ``locked`` whether what is locked shows as locked
    (``is_locked``), ``stored(end)`` what a target end stores and ``readers`` the other bindings reading the same
    value (a flag's typical state, ``flag_for``)."""
    if scrollpanel.is_position_read(binding.sources[index]):
        return 0.0  # a scroll panel or bar at rest (``scrollpanel``)
    if defaults is not None and (value := named(binding, index, describe, defaults)) is not None:
        return value
    op = operators.OPERATORS.get(binding.operator)
    family = op.family if op is not None else ""
    source_name = describe(binding.sources[index])[1]
    if defaults is not None and op is not None and _is_condition(op, index):
        # a condition is a flag whatever its target's type is (``named`` types a source by the target)
        if (flag := previewdefaults.bool_for(source_name, defaults)) is not None:
            return flag
    if family == "Comparison" and (compared := _compared(binding, index, describe, source_name)) is not None:
        return compared  # typed by what it is compared with, not by the flag the comparison writes
    if op is not None and op.name == "IfTrueFalseAssign" and index == 2:  # the condition: names only
        state = state_for(source_name, is_locked)
        others = (_named_state(reader, i, describe, is_locked) for reader, i in readers)
        return next((candidate for candidate in (state, *others) if candidate is not None), None)
    if family in BOOL_FAMILIES:
        return flag_for(binding, index, describe, is_locked, stored, readers)
    if op is not None and op.name in ("NumberToString", "NumberToBool"):
        return number_for(source_name)
    if op is not None and op.name.startswith("EnumTo"):
        return None  # an enum's values are UniqueIds; the first one is the template's
    if any(end.kind == "path" and end.ids and end.ids[-1] in PLANE_IDS for end in binding.targets):
        return 0.0
    for target in binding.targets:
        if target.kind == "path" and target.ids and target.ids[-1] in PICTURE_IDS:
            return PICTURE + (source_name or "picture")
        if target.kind == "path" and target.ids and target.ids[-1] in TEXT_IDS:
            return text_for(source_name)
        vtype, name = describe(target)
        if vtype == "picture":  # a text property its file feeds into a picture
            return PICTURE + (source_name or name or "picture")
        if name in FIXED:  # what the target is decides, whatever the source is called
            if FIXED[name] is not None:
                return FIXED[name]
            continue
        if vtype == "bool" and family not in NUMBER_FAMILIES and (source_name or name) not in FIXED:
            return flag_for(binding, index, describe, is_locked, stored, readers)
        value = _by_type(vtype, source_name or name)
        if value is not None:
            return value
    if family in NUMBER_FAMILIES:
        return number_for(source_name)
    return None
