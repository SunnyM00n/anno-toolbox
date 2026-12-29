"""Loaders show one child: an enum loader the children whose ``EnumEntry`` is its current value (plus those with no
entry), a game object loader the child of one class of game object.

``loader_kind(files, root)`` tells a loader file; ``chosen(kind, children, inputs, design)`` the children to place
and ``is_set_at_run_time`` whether an enum loader's value is not known.
docs/ui/117/lists-grids-tabs-pages.md "Pages: loaders that select a widget by value"; the game holds exactly these
children, and nothing for a value no child matches (docs/ui/117/layout.md "Lists, grids and loaders in the game").
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..formats import phoenixfields
from . import listlayout

ENUM_LOADER, OBJECT_LOADERS = "c0222ddb", ("f521d20f", "374d2a35")  # widget types by their GUID's first part
CURRENT_ENUM_VALUE = 0x30000004


def loader_kind(files, root: dict) -> str | None:
    """ "enum" or "object" for a widget file of a loader type, else None."""
    for type_name in listlayout.type_chain(files, root):
        if type_name == ENUM_LOADER:
            return "enum"
        if type_name in OBJECT_LOADERS:
            return "object"
    return None


def _entry(element) -> int:
    return int(phoenixfields.get(element.node, "EnumEntry", 0) or 0)


def is_set_at_run_time(kind: str, children: list, inputs: dict) -> bool:
    """Whether an enum loader with entries has no value here: neither its placing stores one nor a binding gives
    one, so what it shows is only known as the game runs."""
    return kind == "enum" and _value(inputs) is None and any(_entry(child) for child in children)


def _value(inputs: dict) -> int | None:
    value = inputs.get(CURRENT_ENUM_VALUE)
    return value if isinstance(value, int) and not isinstance(value, bool) else None


@dataclass(frozen=True)
class SLoaderProblem:
    """A child of an object loader the game draws nothing for: ``is_unclassed`` (no ``GameObjectTemplate``) or a
    second child of the class ``template``; ``child`` is its name."""

    child: str
    template: str | None
    is_unclassed: bool


def object_loader_problems(children: list) -> list[SLoaderProblem]:
    """The children of an object loader that never show: it builds only the child whose ``GameObjectTemplate`` is
    the class of its game object, so a child without one is never built and of two children of one class only one is
    (docs/ui/117/tooltips.md; the editor's preview shows the first classed child)."""
    out, seen = [], set()
    for child in children:
        template = phoenixfields.get(child.node, "GameObjectTemplate")
        if not template:
            out.append(SLoaderProblem(child.name, None, True))
        elif template in seen:
            out.append(SLoaderProblem(child.name, str(template), False))
        seen.add(template)
    return out


def chosen(kind: str, children: list, inputs: dict, is_design: bool, pick: Callable | None = None) -> list:
    """The children a loader instantiates. An enum loader keeps the children with no entry and those whose entry is
    the current value, none of them for a value no child has or for none: the file's stored value is its value from
    the start, and there is no first-entry fallback (read: layout.md "Lists, grids and loaders"). An object loader
    shows the child made for the class of its game object: ``select(classed children)`` names it where the game's
    data knows the class (``gamedata.object_child``), else the design view shows the first."""
    if not children:
        return []
    if kind == "object":
        classed = [child for child in children if phoenixfields.get(child.node, "GameObjectTemplate")]
        found = pick(classed) if pick is not None and classed else None
        first = [found] if found is not None else classed[:1] if is_design else []
        return [child for child in children if child not in classed or child in first]
    value = _value(inputs)
    return [child for child in children if not _entry(child) or _entry(child) == value]
