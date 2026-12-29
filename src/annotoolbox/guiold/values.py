"""The records of a 2070 dialog's values: what a fill plan writes into which window, from which source and by which rule.

A plan (``fillplans``) returns ``SFill`` records; ``valuesapply.apply`` writes them into a copy of the dialog
(docs/ui/old-gui-engine.md 3.4).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

from . import measured


class ESource(IntEnum):
    """Where a value comes from, the most trusted first."""

    GAME_DATA = 0  # assets, balancing, texts and icons through the install's archive order
    SAVED_GAME = 1
    GIVEN = 2  # a game state the caller described (a state file)
    STORED = 3  # the dialog's own stored value
    PLACEHOLDER = 4  # nothing knows it: the dialog's stored value stays, marked
    SAMPLE = 5  # our own sample value, never game data (a plan added by a tool writes them)


# where a value comes from: the shipped files, the game's rule, inferred, or measured on a screenshot (a
# record of ``measured``, never proof)
FILES, GAME_RULE, INFERRED, MEASURED = "F", "R", "I", "M"


class CLiteralText(str):
    """A text written by a plan: it is shown as it is, never looked up as a text id."""


@dataclass(frozen=True)
class SFill:
    """One window property a plan writes.

    ``window`` is the end of the window's PATHID path (``GROUP_BOX1/BUTTON_BOX/BUTTON_DRAG1``), inside a component
    too. ``value`` None writes nothing: the window keeps what the dialog stores (a marked placeholder).
    """

    window: str
    # VISIBLE, TEXT, TEXTGUID, ICONGUID, TEMPLATE, STATE, ALPHA, WIDTH, LEFT, BACKGROUND, CARD, TOGGLED, SCALEX, SCALEY,
    # SCALEFIXED, SCROLLX, SCROLLY, ORDER (the children's keys in their order, ``valuesapply.child_keys``), PAGE (a card
    # layout's page first, the other cards kept: ``CARD`` drops them)
    prop: str
    value: object
    source: ESource
    mark: str = INFERRED  # FILES, GAME_RULE, INFERRED or MEASURED: how the rule is known
    note: str = ""


def shown(window: str, is_shown: bool, source: ESource, mark: str, note: str) -> SFill:
    return SFill(window, "VISIBLE", is_shown, source, mark, note)


def measured_fill(window: str, prop: str, value: object, source: ESource, ident: str, why: str) -> SFill:
    """A value that rests on the measured record ``ident``, which the note leads with (``KeyError``: no record)."""
    if not measured.known(ident):
        raise KeyError(f"no measured record {ident!r}")
    return SFill(window, prop, value, source, MEASURED, f"{ident}: {why}")


def placeholder(window: str, prop: str, note: str) -> SFill:
    """A window the code writes whose value nothing offline knows."""
    return SFill(window, prop, None, ESource.PLACEHOLDER, INFERRED, note)
