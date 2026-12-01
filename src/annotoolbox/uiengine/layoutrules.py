"""The placing rules that need no state: the cancel modes of a scale above a widget, the draw order of a container's
children, which masks cover each of them, and the small readers of a size (docs/ui/117/layout.md). ``layout.CPlacer``
applies them."""

from __future__ import annotations

from ..formats import phoenixedit
from . import arrange, fields
from .layouttypes import SPaint
from .scope import CScope, component_default

STRETCH_BY_ANCESTORS, STRETCHED = "630a2417", 0x7E83E9AE  # NineSliceStretchByAncestors, its StretchedByAncestors
SCALED = 1e-3  # how far from 1 an ancestors' scale is a scale [I]: the program's own threshold is not read


def paint_key(paint: SPaint) -> tuple:
    """What of a ``SPaint`` decides the items drawn under it (the masks as their rectangles and pictures)."""
    clips = tuple((clip.matrix, clip.size, clip.image, clip.image_id, repr(clip.soft)) for clip in paint.clips)
    return paint.color, paint.alpha, clips, repr(sorted(paint.effects.items()))


def scalar(value, default: float) -> float:
    """``value`` as one number (the first part of a vector, ``default`` for anything else)."""
    if isinstance(value, (tuple, list)):
        value = value[0] if value else default
    return float(value) if isinstance(value, (int, float)) else float(default)


def cancel(
    modes: dict[str, int], position, scale, ancestors: tuple[float, float], parent: tuple[float, float] = (1.0, 1.0)
):
    """Position and scale with the modes that undo a scale above the widget applied: per axis Fixed (1) divides by
    the product of all ancestors' scales and FixedToParent (2) by the ``parent``'s own scale, and the aspect ratio
    (1 fit the smaller axis, 2 follow the width, 3 the height) (docs/ui/117/layout.md "Position, anchor and pivot")."""
    ancestor_x, ancestor_y = (max(abs(component), 1e-6) for component in ancestors)
    divisors = {1: (ancestor_x, ancestor_y), 2: tuple(max(abs(component), 1e-6) for component in parent)}
    position, scale = list(position), list(scale)
    for i, (move_mode, size_mode) in enumerate(
        (("XRepositioning", "WidthResizing"), ("YRepositioning", "HeightResizing"))
    ):
        if modes[move_mode] in divisors:
            position[i] = float(position[i]) / divisors[modes[move_mode]][i]
        if modes[size_mode] in divisors:
            scale[i] = float(scale[i]) / divisors[modes[size_mode]][i]
    aspect = modes["AspectRatio"]
    if aspect == 1:
        low = min(ancestor_x, ancestor_y)
        scale[0], scale[1] = float(scale[0]) * low / ancestor_x, float(scale[1]) * low / ancestor_y
    elif aspect == 2:
        scale[1] = float(scale[1]) * ancestor_x / ancestor_y
    elif aspect == 3:
        scale[0] = float(scale[0]) * ancestor_y / ancestor_x
    return tuple(position), tuple(scale)


def is_stretched(ctx, node: dict, overrides: dict, ancestors: tuple[float, float]) -> bool:
    """Whether a picture's nine-slice is turned off: its ``NineSliceStretchByAncestors`` says so and an ancestor is
    scaled (``ancestors``: their product below the window's stretch), so the whole picture stretches (layout.md "Scale
    is the size")."""
    uid = arrange.components(node).get(STRETCH_BY_ANCESTORS)
    if uid is None or all(abs(abs(axis) - 1.0) <= SCALED for axis in ancestors):
        return False
    value = overrides.get((uid, STRETCHED))
    return bool(component_default(ctx, node, (uid, STRETCHED)) if value is None else value)


def unslice(ctx, item, node: dict, overrides: dict, parent_scale: tuple[float, float]) -> None:
    """Drop a picture item's nine-slice where ``is_stretched`` says so; ``parent_scale``: its parent's world scale,
    of which the root's window stretch is not an ancestor's scale [I]."""
    ancestors = tuple(axis / max(root, 1e-6) for axis, root in zip(parent_scale, ctx.m_root_scale, strict=True))
    if is_stretched(ctx, node, overrides, ancestors):
        item.nine = None


def nine_slice(ctx, image: str | None) -> tuple[float, float, float, float] | None:
    """The border of an image asset as fractions (left, top, right, bottom), None for a plain picture."""
    image_root = ctx.root(image)
    found = phoenixedit.objects(image_root, "NineSliceScaling") if image_root is not None else []
    if not found:
        return None
    top_left = fields.get(found[0], "TopLeft", (0.0, 0.0))
    bottom_right = fields.get(found[0], "BottomRight", (1.0, 1.0))
    if tuple(top_left) == (0.0, 0.0) and tuple(bottom_right) == (1.0, 1.0):
        return None
    return (top_left[0], top_left[1], 1.0 - bottom_right[0], 1.0 - bottom_right[1])


def is_mask_widget(node: dict) -> bool:
    return int(fields.get(node, "MaskMode", 0) or 0) != 0


def draw_order(children: list, is_mask, receives, zindex) -> list:
    """A container's children in the order the game draws them (layout.md "Draw order"): the file's order with each run
    of masks moved in front of the siblings it covers, then, from the first child with a ``ZIndex`` on, sorted by it as
    an unsigned 32-bit number (stable)."""
    draw, run, insert_at = [], [], 0
    for i, child in enumerate(children):
        if is_mask(child):
            run.append(child)
            continue
        if run:
            draw[insert_at:insert_at] = run
            run, insert_at = [], i
        draw.append(child)
        if not receives(child):
            insert_at += 1
    if run:
        draw[insert_at:insert_at] = run
    first = next((i for i, candidate in enumerate(children) if zindex(candidate)), None)
    if first is not None:
        draw[first:] = sorted(draw[first:], key=lambda candidate: zindex(candidate) & 0xFFFFFFFF)
    return draw


def mask_cover(draw: list, is_mask, receives) -> list[tuple]:
    """The masks that cover each child of a draw list (``draw_order``), the container's own left out: a run of masks
    is one chain, a child that takes masks gets the current chain, one that does not ends it, a mask gets none
    (clipping-and-masks.md "Which widgets a mask covers")."""
    out: list[tuple] = []
    chain: list = []
    previous_mask = False
    for child in draw:
        if is_mask(child):
            chain = chain + [child] if previous_mask else [child]
            previous_mask = True
            out.append(())
            continue
        previous_mask = False
        if receives(child):
            out.append(tuple(chain))
        else:
            chain = []
            out.append(())
    return out


def is_size(value) -> bool:
    """Whether a value is a usable size (two numbers or more)."""
    return (
        isinstance(value, (tuple, list))
        and len(value) >= 2
        and all(isinstance(number, (int, float)) for number in value[:2])
    )


def settled(scope: CScope, inputs: dict) -> dict:
    """A file's own values after its bindings, where they are given or computed (not a default nobody set): what a
    list lays its items out by (a tab bar's own binding makes it one row)."""
    given = {uid: scope.m_own[uid] for uid in inputs if uid in scope.m_own}
    return {**inputs, **given, **scope.computed()}
