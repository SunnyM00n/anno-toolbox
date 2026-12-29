"""The design-size placing a caller's panel builders and checks are written against (read from the dialogs'
data, not the game's rules): ``scene.build_design`` is the entry.

A reader moves to ``scene.build`` (the game's rules, ``placing``) dialog by dialog, as each passes against its
screenshots (docs/ui/old-gui-engine.md, decision 7); this module goes with the last one. It differs from ``placing``:
a child keeps its stored place and follows only its parent's growth, a client area is less the background's offsets
alone, ``AUTOSIZEORIENTATION`` 1 / 2 are vertical / horizontal, ``RESIZEPARENTWINDOW`` 1 / 3 are width / both.
"""

from __future__ import annotations

from ..sources.assetdb import decimal
from .gui2070 import REFERENCE_SIZE, is_on
from .labeltext import setting_of
from .placing import SNode, SPass

FOLLOWS = ("1", "3", "4")  # the modes by which a child follows its parent's size: fill, centre, far edge


def layout(run: SPass, root: SNode, screen: tuple[float, float]) -> None:
    """Give every node of a built tree its ``rect``; ``local`` stays what the dialog stored (a frame's: its design
    size)."""
    _frame(root, screen)
    _fill(run, root)


def client(node: SNode) -> tuple[float, float, float, float]:
    """The rectangle a node's children are placed in: its own, less the background's client area offsets."""
    x, y, width, height = node.rect
    left, top, right, bottom = node.look.offsets if node.look is not None else (0, 0, 0, 0)
    return x + left, y + top, max(0.0, width - left - right), max(0.0, height - top - bottom)


def _frame(root: SNode, screen: tuple[float, float]) -> None:
    """Where a frame sits on the screen, and the size it was designed at: fill and centre by its modes (a stale stored
    size is the reference's), otherwise its stored rectangle with its edges measured from the screen's near or far side
    as its edge anchors say."""
    rect, design = list(root.local), list(root.local[2:])
    axes = (("LAYOUTMODEH", "ALIGNMENT_LEFTHORIZONTAL", "ALIGNMENT_RIGHTHORIZONTAL"),
            ("LAYOUTMODEV", "ALIGNMENT_TOPVERTICAL", "ALIGNMENT_BOTTOMVERTICAL"))  # fmt: skip
    for axis, (mode, near, far) in enumerate(axes):
        how, grown = str(root.props.get(mode, "0")).strip(), screen[axis] - REFERENCE_SIZE[axis]
        if how == "1" or rect[axis + 2] < 1:
            rect[axis], rect[axis + 2], design[axis] = 0.0, screen[axis], REFERENCE_SIZE[axis]
        elif how == "3":
            rect[axis] = (screen[axis] - rect[axis + 2]) / 2
        else:
            start = rect[axis] + (grown if str(root.props.get(near, "1")).strip() == "2" else 0.0)
            stop = rect[axis] + rect[axis + 2] + (grown if str(root.props.get(far, "1")).strip() == "2" else 0.0)
            rect[axis], rect[axis + 2] = start, max(0.0, stop - start)
    root.rect = (rect[0], rect[1], rect[2], rect[3])
    root.local = (rect[0], rect[1], design[0], design[1])


def _fill(run: SPass, node: SNode) -> None:
    client_x, client_y, _width, _height = client(node)
    grown = (node.rect[2] - node.local[2], node.rect[3] - node.local[3])
    for kid in node.children:
        left, top, width, height = kid.local
        kid.rect = (client_x + left, client_y + top, width, height)
        if node.kind != "BOXLAYOUT":  # a box places its children itself
            _follow(kid, grown)
    for kid in node.children:
        _fill(run, kid)
    if node.kind == "BOXLAYOUT":  # after the children's own sizes: a box stacks them at the size they have
        _stack(node)
    placed = node.rect[2:]
    for kid in node.children:
        _resize_parent(node, kid)
    _autosize(node)
    _follow_size(node, (node.rect[2] - placed[0], node.rect[3] - placed[1]))
    _size_to_text(run, node)  # before its parent places it: a box stacks it at this size


def _mode(node: SNode, axis: int) -> str:
    return str(node.props.get(("LAYOUTMODEH", "LAYOUTMODEV")[axis], "0")).strip()


def _follow(kid: SNode, grown: tuple[float, float]) -> None:
    """A child's modes when its parent is ``grown`` larger than stored: fill grows by it, centre moves by half, right /
    bottom by all of it."""
    x, y, width, height = kid.rect
    for axis in (0, 1):
        how, growth = _mode(kid, axis), grown[axis]
        if not growth:
            continue
        if how == "1":
            width, height = (width + growth, height) if axis == 0 else (width, height + growth)
        elif how in ("3", "4"):
            move = growth / 2 if how == "3" else growth
            x, y = (x + move, y) if axis == 0 else (x, y + move)
    kid.rect = (x, y, width, height)


def _resizes(label: SNode) -> tuple[int, ...]:
    """The axes a label takes from its text (1 width, 2 height, 3 both)."""
    axes = {1: (0,), 2: (1,), 3: (0, 1)}.get(setting_of(label.props).resize, ())
    return axes if label.is_visible and label.text and label.is_sized_by_text else ()


def _size_to_text(run: SPass, label: SNode) -> None:
    axes = _resizes(label)
    if not axes:
        return
    wrap_px = label.rect[2] if setting_of(label.props).is_wrapping else 0.0
    measured = run.measure(label.text, label.font, wrap_px, label.style)
    rect = list(label.rect)
    for axis in axes:
        rect[axis + 2] = measured[axis]
    label.rect = (rect[0], rect[1], rect[2], rect[3])


def _resize_parent(node: SNode, label: SNode) -> None:
    """The parent of a label sized to its text follows it, keeping the stored margin at the far edge."""
    rect = list(node.rect)
    for axis in _resizes(label):
        margin = (node.rect[axis] + node.local[axis + 2]) - (label.rect[axis] + label.local[axis + 2])
        rect[axis + 2] = label.rect[axis] + label.rect[axis + 2] + max(0.0, margin) - rect[axis]
    node.rect = (rect[0], rect[1], rect[2], rect[3])


def _follow_size(node: SNode, grown: tuple[float, float]) -> None:
    """The children of a widget whose size changed after they were placed (its autosize, a resizing label) follow the
    difference by their modes; a box places its children itself."""
    if node.kind == "BOXLAYOUT" or not any(grown):
        return
    for kid in node.children:
        for axis in (0, 1):
            how, growth = _mode(kid, axis), grown[axis]
            if not growth or how not in FOLLOWS or axis in _resizes(kid):  # it made the change
                continue
            if how == "1":
                x, y, width, height = kid.rect
                kid.rect = (x, y, width + growth, height) if axis == 0 else (x, y, width, height + growth)
                _follow_size(kid, (growth, 0.0) if axis == 0 else (0.0, growth))
            else:
                move = growth / 2 if how == "3" else growth
                _shift(kid, move if axis == 0 else 0.0, move if axis == 1 else 0.0)


def _autosize(node: SNode) -> None:
    """``AUTOSIZE`` on one axis: the extent of the visible children that do not follow its size, plus the padding,
    bounded by ``MINSIZE`` / ``MAXSIZE``; ``AUTOSIZEALIGN_*`` 1 keeps the far end where it was."""
    node_props = node.props
    axis = {"1": 1, "2": 0}.get(str(node_props.get("AUTOSIZEORIENTATION", "0")).strip())
    # a child that follows the size on this axis does not make it (``_follow_size`` moves it after)
    kids = [k.rect for k in node.children if k.is_visible and (axis is None or _mode(k, axis) not in FOLLOWS)]
    if not is_on(node_props, "AUTOSIZE") or axis is None or not kids:
        return
    rect = list(node.rect)
    end = "PADDINGRIGHT" if axis == 0 else "PADDINGBOTTOM"  # the children already sit past the client offsets
    size = _held(
        node_props,
        axis,
        max(kid[axis] + kid[axis + 2] for kid in kids) - rect[axis] + decimal(node_props.get(end), 0.0),
    )
    align = "AUTOSIZEALIGN_HORIZONTAL" if axis == 0 else "AUTOSIZEALIGN_VERTICAL"
    if str(node_props.get(align, "0")).strip() == "1":  # the far end stays: the widget and what it holds move
        moved = rect[axis + 2] - size
        for kid in node.children:
            _shift(kid, moved if axis == 0 else 0.0, moved if axis == 1 else 0.0)
        rect[axis] += moved
    rect[axis + 2] = size
    node.rect = (rect[0], rect[1], rect[2], rect[3])


def _shift(node: SNode, offset_x: float, offset_y: float) -> None:
    """Move a placed widget and everything it holds (its rectangles are absolute)."""
    for child in node.walk():
        x, y, width, height = child.rect
        child.rect = (x + offset_x, y + offset_y, width, height)


def _bounds(value) -> tuple[float, float]:
    """``"w; h"`` (``MINSIZE``, ``MAXSIZE``), 0 for no bound."""
    parts = [decimal(part, 0.0) for part in str(value or "").split(";")] + [0.0, 0.0]
    return parts[0], parts[1]


def _stack(box: SNode) -> None:
    """A box's children line after line (or column after column), ``LINECOLUMNCOUNT`` to a line, from its client area
    plus ``PADDINGLEFT`` / ``PADDINGTOP``; a hidden child leaves no gap."""
    client_x, client_y, _width, _height = client(box)
    client_x += decimal(box.props.get("PADDINGLEFT"), 0)
    client_y += decimal(box.props.get("PADDINGTOP"), 0)
    spacing_x, spacing_y = decimal(box.props.get("XSPACE"), 5), decimal(box.props.get("YSPACE"), 5)
    per = max(1, int(decimal(box.props.get("LINECOLUMNCOUNT"), 1)))
    by_line = str(box.props.get("LINE_ORDER", "1")).strip() == "0"
    line_size, count, x, y = 0.0, 0, client_x, client_y
    kids = [k for k in box.children if k.is_visible]
    for kid in kids:
        width, height = kid.rect[2], kid.rect[3]
        _shift(kid, x - kid.rect[0], y - kid.rect[1])
        count += 1
        if by_line:
            x += width + spacing_x
            line_size = max(line_size, height)
            if count % per == 0:
                x, y, line_size = client_x, y + line_size + spacing_y, 0.0
        else:
            y += height + spacing_y
            line_size = max(line_size, width)
            if count % per == 0:
                x, y, line_size = x + line_size + spacing_x, client_y, 0.0
    _mirror(box, kids)


def _held(props: dict, axis: int, size: float) -> float:
    """``size`` held between ``MINSIZE`` and ``MAXSIZE`` on ``axis``."""
    low, high = _bounds(props.get("MINSIZE"))[axis], _bounds(props.get("MAXSIZE"))[axis]
    size = max(size, low) if low else size
    return min(size, high) if high else size


def _mirror(box: SNode, kids: list[SNode]) -> None:
    """A box with ``LEFT_TO_RIGHT`` or ``TOP_TO_BOTTOM`` 0 stacks from its right or bottom edge as ``placing._stack`` does:
    the children placed from the left and top stand mirrored in the area between the paddings (not inside a padding), and
    in the size an autosizing box will have, not the one it has before."""
    mirrored = (not is_on(box.props, "LEFT_TO_RIGHT", True), not is_on(box.props, "TOP_TO_BOTTOM", True))
    if not any(mirrored) or not kids:
        return
    left, top, width, height = client(box)
    pads = [
        decimal(box.props.get(name), 0.0) for name in ("PADDINGLEFT", "PADDINGTOP", "PADDINGRIGHT", "PADDINGBOTTOM")
    ]
    origin = (left + pads[0], top + pads[1])
    area = [max(0.0, width - pads[0] - pads[2]), max(0.0, height - pads[1] - pads[3])]
    fit = {"1": 1, "2": 0}.get(str(box.props.get("AUTOSIZEORIENTATION", "0")).strip())
    if fit is not None and mirrored[fit] and is_on(box.props, "AUTOSIZE"):
        offsets = box.look.offsets if box.look is not None else (0, 0, 0, 0)
        end = max(kid.rect[fit] + kid.rect[fit + 2] for kid in kids)
        whole = _held(box.props, fit, end - box.rect[fit] + pads[fit + 2])
        area[fit] = max(0.0, whole - offsets[fit] - offsets[fit + 2] - pads[fit] - pads[fit + 2])
    for kid in kids:
        place = [
            origin[axis] + area[axis] - (kid.rect[axis] - origin[axis]) - kid.rect[axis + 2]
            if mirrored[axis]
            else kid.rect[axis]
            for axis in (0, 1)
        ]
        _shift(kid, place[0] - kid.rect[0], place[1] - kid.rect[1])
