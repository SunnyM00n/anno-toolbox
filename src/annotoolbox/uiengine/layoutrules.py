"""The placing rules that need no state: the cancel modes of a scale above a widget, the draw order of a container's
children, which masks cover each of them, and the small readers of a size (docs/ui/117/layout.md). ``layout.CPlacer``
applies them."""

from __future__ import annotations

import math

from ..formats import phoenixedit
from ..uicore import uvmap
from ..uicore.drawlist import (
    MASK_INTERSECTS,
    MASK_UNION_CLOSES,
    MASK_UNION_OPENS,
    EBlend,
    SClip,
    SPictureRef,
)
from ..uicore.matrices import apply
from ..uicore.uvmap import SUv
from . import arrange, effects, fields
from .layouttypes import SPaint
from .scope import CScope
from .scopeinfo import component_default, pointer_hidden
from .scopevalues import ALPHA, FADED, fades_in

STRETCH_BY_ANCESTORS, STRETCHED = "630a2417", 0x7E83E9AE  # NineSliceStretchByAncestors, its StretchedByAncestors
VISIBLE, CONSIDER_SIZE = phoenixedit.BUILTIN["Visible"], phoenixedit.BUILTIN["ConsiderSize"]
SCALE, ZINDEX = phoenixedit.BUILTIN["Scale"], phoenixedit.BUILTIN["ZIndex"]
COLOR_TINT = phoenixedit.BUILTIN["ColorTint"]
UV_OFFSET, UV_SCALE = phoenixedit.BUILTIN["UVOffset"], phoenixedit.BUILTIN["UVScale"]
UV_ROTATION, UV_AFTER_SCALE = phoenixedit.BUILTIN["UVRotation"], phoenixedit.BUILTIN["UVApplyRotationAfterScale"]
ADDRESS_MODE = phoenixedit.BUILTIN["TextureAddressingMode"]
SCALED = 1e-3  # how far from 1 an ancestors' scale is a scale [I]: the program's own threshold is not read
# 117's stored ``BlendingMode`` and ``TextureAddressingMode`` as the drawing's own (ui-117.md section 3)
BLEND_MODES = {0: EBlend.NORMAL, 2: EBlend.ADD, 3: EBlend.MULTIPLY, 4: EBlend.NONE}
# the others stored (2 pictures hold 4, a gradient): clamp [I]
ADDRESS_MODES = {0: uvmap.BORDER, 1: uvmap.CLAMP, 2: uvmap.REPEAT}


def blend_of(value) -> EBlend:
    """The blend of a widget's stored ``BlendingMode`` (``Normal`` for none or an unknown one)."""
    return BLEND_MODES.get(int(value or 0), EBlend.NORMAL)


def paint_key(paint: SPaint) -> tuple:
    """What of a ``SPaint`` decides the items drawn under it (the masks as their rectangles and pictures)."""
    clips = tuple((clip.matrix, clip.size, clip.picture, repr(clip.soft), repr(clip.pieces), clip.uv)
                  for clip in paint.clips)  # fmt: skip
    return paint.color, paint.alpha, clips, repr(sorted(paint.effects.items()))


def picture_ref(ctx, asset: str | None, image_id: str | None) -> SPictureRef | None:
    """A widget's picture for the draw list: the name given at run time, else the image asset's ``ImageId``."""
    if not asset and not image_id:
        return None
    root = ctx.root(asset) if asset and not image_id else None
    return SPictureRef(image_id or (fields.get(root, "ImageId") if root is not None else None) or "", asset)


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


def drawn_alpha(ctx, scope: CScope, element, overrides: dict) -> float:
    """An instance's alpha as drawn. In the design view one stored at 0 that the file fades in (``fades_in``) shows,
    unless only a pointer's animation does (a hover overlay). One an animation that ran left at 0 stays there."""
    alpha = scalar(overrides.get((ALPHA,), fields.get(element.node, "AlphaTint", 1.0)), 1.0)
    if not ctx.m_is_design_view or alpha >= FADED or element.guid in scope.m_run_alpha:
        return alpha
    never = pointer_hidden(ctx, scope.m_root) if getattr(scope, "m_root", None) is not None else frozenset()
    return 1.0 if fades_in(getattr(scope, "m_graph", None), element.guid, never) else alpha


def drawn_tint(ctx, node: dict, overrides: dict) -> tuple[int, int, int]:
    """An instance's ``ColorTint`` as drawn: a written colour (a binding, the placing file, its own file), else the
    stored one."""
    written = ctx.written_rgb(overrides.get((COLOR_TINT,)))
    return ctx.tint(node) if written is None else written


def follow_scale(graph, element, overrides: dict, placed: tuple[float, float]) -> dict:
    """``overrides`` with the ``UVScale`` a picture's file copies from the picture's own ``Scale`` (a plain Assign, so
    a stretched pattern repeats) taken from ``placed``, the scale the layout gave it: the bindings ran before the
    layout, which the game's values include (clipping-and-masks.md "A picture's part")."""
    if graph is None or element.kind != "image" or not element.guid:
        return overrides
    sign = arrange.vector(overrides.get((SCALE,), fields.get(element.node, "Scale")), (1.0, 1.0))
    scale = [math.copysign(axis, own) for axis, own in zip(placed, sign, strict=True)]
    uv = list(arrange.vector(overrides.get((UV_SCALE,), fields.get(element.node, "UVScale")), (1.0, 1.0)))
    is_followed = False
    for binding in graph.touching(element.guid):
        if binding.op_name != "Assign" or len(binding.sources) != 1:
            continue
        source = binding.sources[0]
        if source.kind != "path" or source.instance != element.guid or source.ids != [SCALE]:
            continue
        for target in binding.targets:
            if target.kind != "path" or target.instance != element.guid or target.ids != [UV_SCALE]:
                continue
            for axis in (0, 1) if target.field == 1 else (target.field - 2,):
                if axis in (0, 1):
                    uv[axis] = scale[axis if source.field == 1 else min(max(source.field - 2, 0), 1)]
                    is_followed = True
    return {**overrides, (UV_SCALE,): (uv[0], uv[1])} if is_followed else overrides


def uv_part(ctx, node: dict, overrides: dict) -> SUv:
    """The part of its picture a widget shows and what lies past the picture's edge (``uvmap.uv_map``: ``UVOffset``,
    ``UVScale``, ``UVRotation``, ``UVApplyRotationAfterScale``, ``TextureAddressingMode``), as written or stored: a
    mask's as a picture's."""
    offset = arrange.vector(overrides.get((UV_OFFSET,), fields.get(node, "UVOffset")), (0.0, 0.0))
    scale = arrange.vector(overrides.get((UV_SCALE,), fields.get(node, "UVScale")), (1.0, 1.0))
    rotation = scalar(overrides.get((UV_ROTATION,), fields.get(node, "UVRotation", 0.0)), 0.0)
    is_after = overrides.get((UV_AFTER_SCALE,), fields.get(node, "UVApplyRotationAfterScale", True))
    address = overrides.get((ADDRESS_MODE,), fields.get(node, "TextureAddressingMode"))
    asset = ctx.root(fields.get(node, "Image"))  # the offset is in the picture's units
    size = fields.get(asset, "Size", (64.0, 64.0)) if asset is not None else (64.0, 64.0)
    mode = uvmap.CLAMP if address is None else ADDRESS_MODES.get(int(address), uvmap.CLAMP)
    return uvmap.uv_map(offset, scale, rotation, bool(True if is_after is None else is_after), size, mode)


def read_effects(ctx, node: dict, overrides: dict) -> dict[str, dict[str, object]]:
    """``effects.read`` of an instance, its colours as drawn."""
    found = effects.read(node, overrides, ctx.root)
    return {kind: {name: ctx.resolved(value) for name, value in values.items()} for kind, values in found.items()}


def counted_by_visible(graph, guid: str | None, found: dict) -> dict:
    """``found`` (what the baseline sets on an instance) with ``ConsiderSize`` following a corrected ``Visible`` where
    the file copies the instance's ``Visible`` into it: the copy ran on the value the preview made up."""
    visible = found.get((VISIBLE,))
    if visible is None or not any(
        [(end.instance, end.ids) for end in binding.sources] == [(guid, [VISIBLE])]
        and [(end.instance, end.ids) for end in binding.targets] == [(guid, [CONSIDER_SIZE])]
        for binding in graph.bindings
    ):
        return found
    return {**found, (CONSIDER_SIZE,): visible}


def info_tips(ctx, in_file: list) -> list[tuple]:
    """The children that place an info tip, each with the sibling it hangs on; they count for no size (the game's
    placings have ``ConsiderSize`` off: layout.md "Info tips")."""
    by_guid = {kid.element.guid: kid for kid in in_file}
    out = []
    for kid in in_file:
        placed = ctx.root(kid.element.template) if kid.element.kind == "container" else None
        reference = by_guid.get(arrange.reference_of(placed, kid.overrides))
        if reference is not None and reference is not kid:
            kid.is_counted = kid.slot.does_flow = kid.slot.does_hold = False
            out.append((kid, reference))
    return out


def is_mask_widget(node: dict) -> bool:
    return int(fields.get(node, "MaskMode", 0) or 0) != 0


def zindex_of(kid) -> int:
    """A child's ``ZIndex`` as placed: what a binding or its own file wrote, else its stored one."""
    value = kid.overrides.get((ZINDEX,))
    return int((fields.get(kid.element.node, "ZIndex", 0) if value is None else value) or 0)


def is_intersecting(node: dict) -> bool:
    """Whether a mask widget is one of mode 7 (file value 1 or 7): its covered widgets show only through it."""
    return int(fields.get(node, "MaskMode", 0) or 0) in (1, MASK_INTERSECTS)  # a file's 1 is an alias of 7


def is_undrawn(ctx, scope: CScope, kid) -> bool:
    """Whether a placed child is not drawable: hidden, its alpha under 0.001 or a part of its scale zero
    (clipping-and-masks.md "Visibility rules")."""
    if not kid.is_visible or drawn_alpha(ctx, scope, kid.element, kid.overrides) < 0.001:
        return True
    value = kid.overrides.get((SCALE,))
    return isinstance(value, (tuple, list)) and any(part == 0 for part in value[:2])


def joined(chain: list) -> list:
    """A mask chain whose last mask (mode 3) closes a run a mode 5 mask opened: the run's pieces become one clip that
    passes where any of them does (``SClip.pieces``; clipping-and-masks.md "Combining masks")."""
    if not chain or chain[-1] is None or chain[-1].mode != MASK_UNION_CLOSES:
        return chain
    start = next(
        (i for i in range(len(chain) - 2, -1, -1) if chain[i] is not None and chain[i].mode == MASK_UNION_OPENS), None
    )
    if start is None:
        return chain
    pieces = tuple(piece for piece in chain[start:] if piece is not None and min(piece.size) > 0)
    if not pieces:
        return chain
    corners = [
        apply(piece.matrix, x, y) for piece in pieces for x in (0.0, piece.size[0]) for y in (0.0, piece.size[1])
    ]
    left, top = min(x for x, _ in corners), min(y for _, y in corners)
    size = (max(x for x, _ in corners) - left, max(y for _, y in corners) - top)
    return [*chain[:start], SClip((1.0, 0.0, 0.0, 1.0, left, top), size, pieces=pieces)]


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
    has_previous_mask = False
    for child in draw:
        if is_mask(child):
            chain = chain + [child] if has_previous_mask else [child]
            has_previous_mask = True
            out.append(())
            continue
        has_previous_mask = False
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
