"""Which sound a widget of 2070's interface plays on which event, as data: a GUID per role, listed and not played.

Start at ``guid_of(node, role)`` and ``cue(node, role, now_ms)``. The properties are the dialogs' own (``SOUNDGUIDCLICK``
...; docs/ui/2070/sounds.md); which sample a GUID stands for is the sound data's, still open, so a played dialog
collects ``SCue`` records and nothing is heard. Hover has no property, so nothing plays on it.
"""

from __future__ import annotations

from dataclasses import dataclass

from .placing import SNode

STANDARD_CLICK = 98800  # ``BUTTON_TEMPLATE``'s click: a button that names none clicks with it [F]

# role -> (property, the widget kinds that carry it; empty: any)
ROLES: dict[str, tuple[str, tuple[str, ...]]] = {
    "click": ("SOUNDGUIDCLICK", ("BUTTON",)),
    "click_off": ("SOUNDGUIDCLICKOFF", ("BUTTON",)),
    "right_click": ("SOUNDGUIDRCLICK", ("BUTTON",)),
    "click_disabled": ("SOUNDGUIDCLICKDISABLED", ("BUTTON",)),
    "drag": ("SOUNDGUIDDNDDRAG", ()),
    "drop_ok": ("SOUNDGUIDDNDDROPOK", ()),
    "drop_fail": ("SOUNDGUIDDNDDROPFAIL", ()),
    "show": ("SOUNDGUIDSHOW", ()),
    "hide": ("SOUNDGUIDHIDE", ()),
    "press": ("SOUNDGUIDPRESS", ("SLIDER",)),
    "release": ("SOUNDGUIDRELEASE", ("SLIDER",)),
    "move": ("SOUNDGUIDMOVE", ("SLIDER",)),
}


@dataclass(frozen=True)
class SCue:
    """A sound a played dialog asks for: the GUID, the role, the widget's name and when (ms)."""

    guid: int
    role: str
    widget: str
    at_ms: float


def guid_of(node: SNode, role: str) -> int:
    """The sound GUID of a widget for a role; 0 for none (a role its kind lacks, an unset or zero property)."""
    name, kinds = ROLES[role]
    if kinds and node.kind not in kinds:
        return 0
    text = str(node.props.get(name) or "").strip()
    if not text:
        return STANDARD_CLICK if role == "click" else 0
    return int(text) if text.isdigit() else 0


def cue(node: SNode, role: str, now_ms: float) -> SCue | None:
    """What a role of a widget plays at a moment, None when it is silent."""
    guid = guid_of(node, role)
    return SCue(guid, role, node.name, now_ms) if guid else None
