"""Which fill plan writes which dialog: ``fill`` runs it and returns the filled dialog.

``PLANS`` is the registration: a new dialog is a module of this package and a line here; nothing else names it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..files import COldGui
from ..gui2070 import SWidget
from ..values import ESource, SFill
from ..valuesapply import apply
from . import (
    buildmenuplan2070,
    homeplan2070,
    hudplan2070,
    infobarplan2070,
    objectbuttonsplan2070,
    productionplan2070,
)
from .planinput import SPlanInput

PLANS: dict[str, Callable[[SPlanInput], list[SFill]]] = {
    "main_menu_00_home": homeplan2070.fill_page,
    "main_menu_overlay": homeplan2070.fill_overlay,
    "buildmenu": buildmenuplan2070.fill,
    "infobar": infobarplan2070.fill,
    "minimap": hudplan2070.fill_minimap,
    "menubuttons": hudplan2070.fill_menubuttons,
    "objectmenu_manufactory": productionplan2070.fill,
    "objectmenu_buttons": objectbuttonsplan2070.fill,
}


@dataclass(frozen=True)
class SFilled:
    """A dialog with its plan's values written, the fills and those that named no window."""

    dialog: SWidget
    fills: tuple[SFill, ...] = ()
    missed: tuple[SFill, ...] = field(default=())

    def counts(self) -> dict[str, int]:
        """How many written values come from each source (``ESource`` names)."""
        out = {source.name: 0 for source in ESource}
        for item in self.fills:
            if item not in self.missed:
                out[item.source.name] += 1
        return {name: count for name, count in out.items() if count}


def fill(files: COldGui, name: str, dialog: SWidget, plan: SPlanInput) -> SFilled:
    """The dialog ``name`` filled by its plan; a dialog without a plan is returned as it is."""
    run = PLANS.get(name)
    if run is None:
        return SFilled(dialog)
    fills = run(plan)
    tree, missed = apply(files, dialog, fills)
    return SFilled(tree, tuple(fills), tuple(missed))


def describe(filled: SFilled) -> str:
    """One line per fill: window, property, value, source, mark and note (the baseline report and the editor)."""
    lines = []
    for item in filled.fills:
        value = "(placeholder)" if item.value is None else str(item.value)
        gone = " [no such window]" if item in filled.missed else ""
        lines.append(f"{item.window} {item.prop} = {value} | {item.source.name} [{item.mark}] {item.note}{gone}")
    return "\n".join(lines)
