"""The layout rules of a group: a stack's order, spacing and cross-axis alignment, and a background layout that
stretches the first child round the others, as read from the program (docs/ui/117/layout.md "Layout components").

``read_rule(comps, overrides)`` is the rule of a group instance (None: its children keep their own places);
``mark_background`` names the background child and ``arrange(rule, slots)`` moves the slots, one per child in the
file's order, to where the rule puts them, giving the group's box where a component sets it.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..formats import phoenixedit
from ..uicore.matrices import Bounds, Matrix
from . import fields

STACK, ALIGN, PADDING, BACKGROUND = "d5481210", "b973e271", "60a1f9fe", "33ee79a6"  # components, first GUID part
STACK_ORIENTATION, STACK_SPACE, VERTICAL = 2086100441, 2115500691, 1410225626
STACK_INVERT, STACK_MARGIN, STACK_ALIGN = 0x71ADECBB, 0x75274045, 0x7E2576CB
ALIGN_VALUE, PADDING_VALUE, BACKGROUND_MARGIN = 0x7869C5A7, 652292905, 0x7D19BB74
BEGIN, MIDDLE, END, INHERITED = 1403909053, 1503000153, 1378142755, 1449164074  # the LayoutAlignment enum
INFO_TIP, REFERENCE_WIDGET = "d2efb1b6", 0x71FFEDC5  # the InfoTip component of a widget file, its sibling reference


@dataclass
class SRule:
    """What a group's components ask for: a stack (``flow``), a background, or both."""

    is_flow: bool = False
    is_vertical: bool = False
    space: float = 0.0
    is_inverted: bool = False
    margin: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # left, top, right, bottom
    align: int = BEGIN
    background: tuple[float, float, float, float] | None = None  # the first child, stretched, with this margin


@dataclass
class SSlot:
    """One child of a group, placed by itself: ``local`` and ``size`` are what the rule may change."""

    guid: str | None
    local: Matrix
    size: tuple[float, float]
    rect: Bounds  # its place in the group, under ``local``
    does_flow: bool  # visible and counted by its container
    pad: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # PaddingUtility: left, top, right, bottom
    align: int = INHERITED  # AlignmentUtility
    is_background: bool = False
    does_hold: bool | None = None  # ``ConsiderSize``, hidden or not: a stack gives it room (None: ``does_flow``)


def components(node: dict) -> dict[str, int]:
    """The instance's components: the first part of the template GUID -> the instance's component id."""
    out = {}
    for component in phoenixedit.objects(node, "Components"):
        template = fields.get(component, "ComponentTemplate") or ""
        out[template[:8]] = int(fields.get(component, "UniqueId", 0) or 0)
    return out


def vector(value, default: tuple) -> tuple:
    """``value`` as a vector of floats as long as ``default`` (a missing or unusable part from ``default``)."""
    parts = list(value) if isinstance(value, (tuple, list)) else []
    return tuple(
        float(parts[i]) if i < len(parts) and isinstance(parts[i], (int, float)) else float(fallback)
        for i, fallback in enumerate(default)
    )


def read_rule(comps: dict[str, int], overrides: dict) -> SRule | None:
    """The rule of a group instance from its components and its values of their properties."""
    if STACK not in comps and BACKGROUND not in comps:
        return None
    rule = SRule()
    if STACK in comps:
        stack = comps[STACK]
        rule.is_flow = True
        rule.is_vertical = overrides.get((stack, STACK_ORIENTATION)) == VERTICAL
        rule.space = float(overrides.get((stack, STACK_SPACE), 0) or 0)
        rule.is_inverted = bool(overrides.get((stack, STACK_INVERT)))
        rule.margin = vector(overrides.get((stack, STACK_MARGIN)), (0.0,) * 4)
        rule.align = int(overrides.get((stack, STACK_ALIGN), BEGIN) or BEGIN)
    if BACKGROUND in comps:
        rule.background = vector(overrides.get((comps[BACKGROUND], BACKGROUND_MARGIN)), (0.0,) * 4)
    return rule


def read_child(comps: dict[str, int], overrides: dict) -> tuple[tuple[float, float, float, float], int]:
    """A child's padding and its alignment override (``INHERITED``: the group's)."""
    pad = vector(overrides.get((comps[PADDING], PADDING_VALUE)), (0.0,) * 4) if PADDING in comps else (0.0,) * 4
    align = int(overrides.get((comps[ALIGN], ALIGN_VALUE), INHERITED) or INHERITED) if ALIGN in comps else INHERITED
    return pad, align


def reference_of(placed_root: dict | None, overrides: dict) -> str | None:
    """The sibling an instance hangs on when the widget file it places has an ``InfoTip`` component: its
    ``ReferenceWidget`` (an instance GUID), else None."""
    comp = components(placed_root).get(INFO_TIP) if placed_root is not None else None
    reference = overrides.get((comp, REFERENCE_WIDGET)) if comp is not None else None
    return reference if isinstance(reference, str) and reference else None


def hang(tip: SSlot, reference: SSlot) -> None:
    """An info tip's area takes its reference's rectangle: placed at its corner, as large as it (layout.md "Info
    tips")."""
    x0, y0, x1, y1 = reference.rect
    tip.size, tip.local, tip.rect = (x1 - x0, y1 - y0), (1.0, 0.0, 0.0, 1.0, x0, y0), reference.rect


def _shift(slot: SSlot, delta_x: float, delta_y: float) -> None:
    matrix_a, matrix_b, matrix_c, matrix_d, translate_x, translate_y = slot.local
    slot.local = (matrix_a, matrix_b, matrix_c, matrix_d, translate_x + delta_x, translate_y + delta_y)
    x0, y0, x1, y1 = slot.rect
    slot.rect = (x0 + delta_x, y0 + delta_y, x1 + delta_x, y1 + delta_y)


def _counts(slot: SSlot) -> bool:
    """Whether a child has ``ConsiderSize``: visibility is not asked."""
    return slot.does_flow if slot.does_hold is None else slot.does_hold


def _across(rule: SRule, slot: SSlot, extent: float) -> float:
    """Where the child's cross-axis edge goes, from the group's cross-axis start: its own alignment, an inherited one
    the stack's, inside the widest padded child ``extent``. The margin moves no child."""
    is_vertical = rule.is_vertical
    pad_begin, pad_end = (slot.pad[0], slot.pad[2]) if is_vertical else (slot.pad[1], slot.pad[3])
    length = (slot.rect[2] - slot.rect[0]) if is_vertical else (slot.rect[3] - slot.rect[1])
    align = rule.align if slot.align in (INHERITED, 0) else slot.align
    if align == MIDDLE:
        return (extent - length - pad_begin - pad_end) / 2 + pad_begin
    if align == END:
        return extent - length - pad_end
    return pad_begin


def mark_background(rule: SRule, slots: list[SSlot], kinds: list[str]) -> None:
    """Name a background layout's background: the file's first child, unless it is a label or the only child."""
    if rule.background is not None and len(slots) > 1 and kinds[0] != "label":
        slots[0].is_background = True


def arrange(rule: SRule, slots: list[SSlot]) -> Bounds | None:
    """Run the stack, then the background layout, over the children in the file's order. The group's box where a
    component sets one (the background's last [I]), None where the children's union is its box."""
    others = [slot for slot in slots if not slot.is_background]
    box = _stack(rule, others) if rule.is_flow else None
    if rule.background is not None:
        box = _stretch(rule.background, slots, [slot for slot in others if _counts(slot)]) or box
    return box


def _stack(rule: SRule, slots: list[SSlot]) -> Bounds:
    """Walk the children from the last to the first (``InvertOrder``: first to last), each at the cursor; only one with
    ``ConsiderSize`` moves it on. The box: the length and the widest, grown by the margin from (-left, -top)."""
    is_vertical = rule.is_vertical
    along = 1 if is_vertical else 0
    counted = [slot for slot in slots if _counts(slot)]
    widest = max((_padded(slot, 1 - along) for slot in counted), default=0.0)
    cursor = 0.0
    for slot in slots if rule.is_inverted else reversed(slots):
        lead = slot.pad[along]
        across = _across(rule, slot, widest)
        x0, y0 = slot.rect[0], slot.rect[1]
        if is_vertical:
            _shift(slot, across - x0, cursor + lead - y0)
        else:
            _shift(slot, cursor + lead - x0, across - y0)
        if _counts(slot):
            cursor += _padded(slot, along) + rule.space
    length = cursor - rule.space if counted else 0.0
    left, top, right, bottom = rule.margin
    width_px, height_px = (widest, length) if is_vertical else (length, widest)
    width_px, height_px = max(width_px + left + right, 0.0), max(height_px + top + bottom, 0.0)
    return (-left, -top, width_px - left, height_px - top)


def _padded(slot: SSlot, axis: int) -> float:
    """A child's box along ``axis`` (0 x, 1 y) with both paddings of that axis."""
    return slot.rect[axis + 2] - slot.rect[axis] + slot.pad[axis] + slot.pad[axis + 2]


def _stretch(margin_px: tuple[float, float, float, float], slots: list[SSlot], content: list[SSlot]) -> Bounds | None:
    """The background takes the union of the other children with ``ConsiderSize`` (none: its own box) grown by the
    margin, rotation 0, moved by its own padding [I]. The group's box: the margin rectangle with the union where the
    background has ``ConsiderSize``, else the union without the margin."""
    back = next((slot for slot in slots if slot.is_background), None)
    if back is None:
        return None
    rects = [slot.rect for slot in content] or [back.rect]
    x0, y0 = min(rect[0] for rect in rects), min(rect[1] for rect in rects)
    x1, y1 = max(rect[2] for rect in rects), max(rect[3] for rect in rects)
    left, top, right, bottom = margin_px
    back.size = (max(x1 - x0 + left + right, 0.0), max(y1 - y0 + top + bottom, 0.0))
    corner_x, corner_y = x0 - left + back.pad[0], y0 - top + back.pad[1]
    back.local = (1.0, 0.0, 0.0, 1.0, corner_x, corner_y)
    back.rect = (corner_x, corner_y, corner_x + back.size[0], corner_y + back.size[1])
    if not _counts(back):
        return (x0, y0, x1, y1)
    return (min(x0 - left, x0), min(y0 - top, y0), max(x1 + right, x1), max(y1 + bottom, y1))
