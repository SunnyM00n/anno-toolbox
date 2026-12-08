"""The size scripts of 2070's dialogs, read as data: no Lua runs (docs/ui/old-gui-engine.md §1.8).

A ``Tick`` or ``Show`` script such as ``AdjustBackgroundHeadSize(arg.Sender)`` calls a function of
``data/scripts/fastgui.lua``; an ``ExtentChanged`` script holds the statements itself (the text bar's
``right.Position = Point(arg.Sender.Size.X, 0)``). ``read_functions(text)`` takes the functions whose every statement
sets an extent from others (the rest are listed as unread, never applied), ``rules_of(events, functions)`` the
assignments a widget's events make, each window a path from the widget; ``guiold.placing`` applies them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .gui2070 import SEvent

LUA_PATH = "data/scripts/fastgui.lua"
SENDER = "arg.Sender"
PER_FRAME = ("Tick", "Show")  # [I] a script on Show does the same work once
ON_CHANGE = ("ExtentChanged",)
PROPS = ("Left", "Top", "Width", "Height")
_NAME = rf"(?:{re.escape(SENDER)}|\w+)"
_FIELD = rf"(?:(?P<prop>{'|'.join(PROPS)})|(?P<group>Size|Position)\.(?P<axis>[XY]))"
_FUNCTION = re.compile(r"^function\s+(?P<name>\w+)\s*\(\s*(?P<param>\w+)\s*\)(?P<body>.*?)^end\b", re.M | re.S)
_LOCAL = re.compile(rf'local\s+(?P<name>\w+)\s*=\s*(?P<base>{_NAME}):GetWindow\("(?P<path>[^"]*)"\)$')
_ASSIGN = re.compile(
    rf"(?P<name>{_NAME})\.(?:(?P<prop>{'|'.join(PROPS)})|(?P<group>Size|Position))\s*=\s*"
    rf"(?:(?P<make>Point|Size)\((?P<pair>.+)\)|(?P<expression>.+))$"
)
_LOCAL_VALUE = re.compile(r"local\s+(?P<name>\w+)\s*=\s*(?P<expression>.+)$")
_TERM = re.compile(
    rf"\s*(?P<sign>[-+]?)\s*(?:(?P<number>\d+(?:\.\d+)?)|(?P<name>{_NAME})(?P<up>(?:\.Parent)*)\.{_FIELD}|(?P<alias>\w+))"
)
_INLINE = re.compile(rf'(?P<base>{_NAME}):GetWindow\("(?P<path>[^"]*)"\)\.')  # a window looked up where it is set
_EXTENT = re.compile(rf"(?P<name>{_NAME})\.Extent\s*=\s*(?P<from>{_NAME})\.Extent$")
_CALL = re.compile(rf"(?P<name>\w+)\(\s*{re.escape(SENDER)}\s*\)$")
_AXIS = {("Size", "X"): "Width", ("Size", "Y"): "Height", ("Position", "X"): "Left", ("Position", "Y"): "Top"}
_PAIR = {"Point": ("Left", "Top"), "Size": ("Width", "Height")}
_EVEN = re.compile(rf"MainMenuUtils\.MakeChildrenEvenSized\(\s*{re.escape(SENDER)}\s*\)")


@dataclass(frozen=True)
class SOperand:
    """One property of one window: ``path`` leads from the widget the event fired on ("" for itself, ``..`` up)."""

    path: str
    prop: str


@dataclass(frozen=True)
class SAssign:
    """``<target>.<prop> = <terms summed>``: each term is a (sign, operand or constant) pair."""

    target: str
    prop: str
    terms: tuple[tuple[int, SOperand | float], ...]


@dataclass
class SFunction:
    param: str
    assigns: list[SAssign] = field(default_factory=list)


@dataclass
class SFunctions:
    known: dict[str, SFunction] = field(default_factory=dict)
    unread: list[str] = field(default_factory=list)  # functions with a statement that is not an extent assignment


def _join(base: str, path: str) -> str:
    return "/".join(part for part in (base, path) if part)


Terms = tuple[tuple[int, SOperand | float], ...]


def _terms(expression: str, windows: dict[str, str], values: dict[str, Terms] | None = None) -> Terms | None:
    """The terms of ``a.Width - b.Width - 30``; ``values`` are the script's numeric locals, spliced in. None for
    anything else (a call, a product)."""
    terms: list[tuple[int, SOperand | float]] = []
    position = 0
    text = expression.strip().rstrip(";").strip()
    while position < len(text):
        found = _TERM.match(text, position)
        if found is None or (position and not found["sign"]):
            return None
        sign = -1 if found["sign"] == "-" else 1
        if found["number"] is not None:
            terms.append((sign, float(found["number"])))
        elif found["alias"] is not None:
            if found["alias"] not in (values or {}):
                return None
            terms += [(sign * inner, term) for inner, term in (values or {})[found["alias"]]]
        elif found["name"] in windows:
            prop = found["prop"] or _AXIS[(found["group"], found["axis"])]
            path = _join(windows[found["name"]], "/".join([".."] * found["up"].count(".Parent")))
            terms.append((sign, SOperand(path, prop)))
        else:
            return None
        position = found.end()
    return tuple(terms) or None


def _statements(body: str) -> list[str]:
    text = re.sub(r"--\[\[.*?\]\](?:--)?", " ", body, flags=re.S)
    text = re.sub(r"--[^\n]*", " ", text)
    return [part.strip() for line in text.split("\n") for part in line.split(";") if part.strip()]


def _assigns(found: re.Match, windows: dict[str, str], values: dict[str, Terms]) -> list[SAssign] | None:
    """The assignments of one statement: ``w.Width = ...``, or a ``Point`` / ``Size`` pair setting two properties."""
    target = windows[found["name"]]
    if found["make"] is None:
        terms = _terms(found["expression"], windows, values)
        return None if terms is None or found["prop"] is None else [SAssign(target, found["prop"], terms)]
    wanted = {"Position": "Point", "Size": "Size"}.get(found["group"] or "")
    pair = found["pair"].split(",")
    if wanted != found["make"] or len(pair) != 2:
        return None
    parts = [_terms(part, windows, values) for part in pair]
    if any(part is None for part in parts):
        return None
    return [SAssign(target, prop, part) for prop, part in zip(_PAIR[found["make"]], parts, strict=True) if part]


def _in_place(statement: str, windows: dict[str, str]) -> str:
    """The statement with a target it looks up in place (``w:GetWindow("p").X = ...``) named like a local."""
    found = _INLINE.match(statement)
    if found is None or found["base"] not in windows:
        return statement
    name = f"window{len(windows)}"
    windows[name] = _join(windows[found["base"]], found["path"])
    return f"{name}.{statement[found.end() :]}"


def _function(param: str, body: str) -> SFunction | None:
    windows = {param: ""}
    values: dict[str, Terms] = {}
    out = SFunction(param)
    for line in _statements(body):
        statement = _in_place(line, windows)
        if (found := _EXTENT.match(statement)) and found["name"] in windows and found["from"] in windows:
            source = windows[found["from"]]
            out.assigns.extend(SAssign(windows[found["name"]], prop, ((1, SOperand(source, prop)),)) for prop in PROPS)
        elif found := _LOCAL.match(statement):
            if found["base"] not in windows:
                return None
            windows[found["name"]] = _join(windows[found["base"]], found["path"])
        elif found := _LOCAL_VALUE.match(statement):
            terms = _terms(found["expression"], windows, values)
            if terms is None:
                return None
            values[found["name"]] = terms
        elif (found := _ASSIGN.match(statement)) and found["name"] in windows:
            made = _assigns(found, windows, values)
            if made is None:
                return None
            out.assigns.extend(made)
        else:
            return None
    return out


def read_functions(text: str) -> SFunctions:
    """The functions of a Lua file whose every statement is a ``local w = parent:GetWindow("path")`` or an extent
    assignment of sums (``w.Width = a.Width - b.Width - 30``, ``w.Size = Size(a.Size.X, w.Size.Y)``)."""
    out = SFunctions()
    for found in _FUNCTION.finditer(text):
        function = _function(found["param"], found["body"])
        if function is None:
            out.unread.append(found["name"])
        else:
            out.known[found["name"]] = function
    return out


def rules_of(events: list[SEvent], functions: SFunctions, types: tuple[str, ...] = PER_FRAME) -> list[SAssign]:
    """The assignments a widget's scripts of the event ``types`` make, in order: a call of a read function, or (for
    ``ON_CHANGE``) the statements of the script itself. A script of any other shape, or a call of a function that is
    not read, adds none."""
    out: list[SAssign] = []
    for event in events:
        if event.type not in types:
            continue
        if event.type in ON_CHANGE:
            own = _function(SENDER, event.script or "")
            out.extend(own.assigns if own is not None else [])
            continue
        for statement in _statements(event.script or ""):
            found = _CALL.match(statement)
            function = functions.known.get(found["name"]) if found else None
            if function is not None:
                out.extend(function.assigns)
    return out


def is_even_sizing(events: list[SEvent]) -> bool:
    """Whether the row shares its width among its visible children (a loop and a division: no ``SAssign`` says it)."""
    return any(event.type in ON_CHANGE and _EVEN.search(event.script or "") for event in events)
