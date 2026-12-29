"""The old interface's layout pass, Qt-free: the screen's virtual size, a frame's edge anchors, client areas, layout
modes, box and card layouts, autosize and a label that sizes its parent (docs/ui/old-gui.md "Placing").

``SNode`` is a widget of a dialog (``scene.build`` makes the tree) and ``layout(run, root, screen)`` fills each node's
``rect``. The rules are those of docs/ui/old-gui-engine.md 1.3; what is inferred is marked [I].
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import IntEnum

from ..sources.assetdb import decimal
from ..uicore.matrices import Rect
from . import labeltext, richtext, sizerules2070
from .files import SFont, SLook, STile
from .gui2070 import REFERENCE_SIZE, SWidget, extent, is_on

Measure = Callable[[str, SFont | None, float, richtext.SStyle | None], tuple[float, float]]  # wrap width or 0 -> size
PADDINGS = ("PADDINGLEFT", "PADDINGTOP", "PADDINGRIGHT", "PADDINGBOTTOM")
MODES = ("LAYOUTMODEH", "LAYOUTMODEV")
FILL, NEAR, CENTRE, FAR = "1", "2", "3", "4"  # the layout modes; "0" is none
RESIZES = {1: (0, 1), 2: (1,), 3: (0,)}  # RESIZEPARENTWINDOW -> the axes the label takes from its text
# a frame's edge anchor -> the share of the screen's growth that edge moves by (1 or another code: it stays)
ANCHOR_SHARES = {"2": 1.0, "0": 0.5}
AUTOSIZE_AXES = {"0": (0,), "1": (1,), "2": (0, 1)}  # AUTOSIZEORIENTATION -> the axes autosize sets
PASSES = 8  # the pass runs until nothing moves; [I] the game runs it again, how often is not read


class EUiScaleMode(IntEnum):
    """``Engine.ini``'s ``UIScaleMode``: which virtual screen the interface is placed on."""

    SCREEN = 0  # the screen itself
    SCALED = 1  # 1024 lines at a ``UIScalePercentage`` of 100
    AT_LEAST_REFERENCE = 2  # the screen's lines, but at least 1024


def screen_space(
    width_px: float, height_px: float, mode: EUiScaleMode = EUiScaleMode.AT_LEAST_REFERENCE, percent: float = 100.0
) -> tuple[float, float]:
    """The virtual screen frames are placed on, by ``UIScaleMode`` and ``UIScalePercentage`` (any other mode is taken
    as ``SCALED``), in whole numbers as the game keeps it. The factor to screen pixels is ``height_px`` divided by the
    second value."""
    divisor = max(20.0, percent) / 100.0
    if mode == EUiScaleMode.SCREEN:  # only seen at 100 %: the percentage is not applied here
        lines = height_px
    elif mode == EUiScaleMode.AT_LEAST_REFERENCE:
        lines = max(height_px, REFERENCE_SIZE[1]) / divisor  # the percentage acts here (interface-scaling.md)
    else:
        lines = REFERENCE_SIZE[1] / divisor
    lines = math.floor(lines + 1e-6)  # 819.2 lines are 819, a width of 2275.55 is 2275
    return float(math.floor(lines * width_px / height_px + 1e-6)), float(lines)


@dataclass(eq=False)
class SNode:
    widget: SWidget
    props: dict  # effective: own over the templates'
    rect: Rect  # absolute, in the virtual screen's space, before any scale or rotation
    text: str = ""
    background: str = ""
    look: SLook | None = None
    is_visible: bool = True
    children: list[SNode] = field(default_factory=list)
    text_color: tuple[int, int, int] | None = None  # None: the font's colour
    font: SFont | None = None
    style: richtext.SStyle | None = None  # the style sheet's class its ``STYLESELECTOR`` names
    selector: str = ""  # that class's name: the outermost element its text's rules see
    style_align: tuple[str, str] = ("", "")  # the classes' ``text-align`` and ``vertical-align`` (``own_alignment``)
    icon: STile | None = None
    icon_rect: Rect | None = None  # absolute, as ``rect``
    is_sized_by_text: bool = (
        True  # a label that resizes takes its text's size (off: ``build(should_size_to_text=False)``)
    )
    local: Rect = (0.0, 0.0, 0.0, 0.0)  # its extent in its parent's client area (a frame: on the screen)
    is_settled: bool = True  # on a root: False where the last pass ``layout`` allows still moved something
    size_rules: list[sizerules2070.SAssign] = field(default_factory=list)  # its Tick script, read as data
    change_rules: list[sizerules2070.SAssign] = field(default_factory=list)  # its ExtentChanged script
    is_even_sized: bool = False  # its script shares its width among its visible children
    # how far the virtual screen moves it from the 1280 x 1024 frame (set by a caller that places both)
    screen_shift: tuple[float, float] = (0.0, 0.0)

    @property
    def name(self) -> str:
        return self.widget.path_id or self.widget.kind

    @property
    def kind(self) -> str:
        return self.widget.kind

    @property
    def around(self) -> tuple[richtext.Step, ...]:
        """What its text sits in for the sheet's rules: its class (the label's ``STYLESELECTOR``)."""
        return (("", (self.selector.lower(),)),) if self.selector else ()

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


def prop(node: SNode, name: str, default: str = "0") -> str:
    value = node.props.get(name)
    return default if value in (None, "") else str(value).strip()


def scale_of(node: SNode) -> tuple[float, float]:
    """``SCALEX`` / ``SCALEY``, the widget's own."""
    return decimal(node.props.get("SCALEX"), 1.0), decimal(node.props.get("SCALEY"), 1.0)


def insets(node: SNode) -> tuple[float, float, float, float]:
    """Left, top, right and bottom between a widget and its client area: its background state's offsets plus its
    ``PADDING*``, times its scale."""
    offsets = node.look.offsets if node.look is not None else (0, 0, 0, 0)
    scale_x, scale_y = scale_of(node)
    left, top, right, bottom = (
        offset + decimal(node.props.get(name), 0.0) for offset, name in zip(offsets, PADDINGS, strict=True)
    )
    return left * scale_x, top * scale_y, right * scale_x, bottom * scale_y


def client_size(node: SNode) -> tuple[float, float]:
    left, top, right, bottom = insets(node)
    return max(0.0, node.local[2] - left - right), max(0.0, node.local[3] - top - bottom)


def raw_client_size(node: SNode) -> tuple[float, float]:
    """``client_size`` without the floor at 0: a parent narrower than its margins leaves a negative area, which a
    child placed against the far edge follows (measured in the game, 2026-12-21)."""
    left, top, right, bottom = insets(node)
    return node.local[2] - left - right, node.local[3] - top - bottom


def client(node: SNode) -> Rect:
    """The rectangle a node's children are placed in, absolute."""
    x, y, width, height = node.rect
    left, top, right, bottom = insets(node)
    return x + left, y + top, max(0.0, width - left - right), max(0.0, height - top - bottom)


def _bounds(value) -> tuple[float, float]:
    """``"w; h"`` (``MINSIZE``, ``MAXSIZE``), 0 for no bound."""
    parts = [decimal(part, 0.0) for part in str(value or "").split(";")] + [0.0, 0.0]
    return parts[0], parts[1]


def _clamped(node: SNode, axis: int, size: float) -> float:
    low, high = _bounds(node.props.get("MINSIZE"))[axis], _bounds(node.props.get("MAXSIZE"))[axis]
    size = max(size, low) if low > 0 else size
    return min(size, high) if high > 0 else size


def _set(node: SNode, x: float, y: float, width: float, height: float) -> None:
    """Store an extent; every extent set is held between ``MINSIZE`` and ``MAXSIZE``."""
    node.local = (x, y, _clamped(node, 0, width), _clamped(node, 1, height))


def apply_modes(node: SNode, area: tuple[float, float]) -> None:
    """``LAYOUTMODEH`` / ``V`` against the parent's client area (``area``, from 0,0, negative where the parent is
    narrower than its margins): fill takes all of it, left / top and right / bottom put the widget against that
    edge whatever its own place, centre centres it."""
    place = list(node.local)
    for axis, name in enumerate(MODES):
        how = prop(node, name)
        if how == FILL:
            place[axis], place[axis + 2] = 0.0, max(0.0, area[axis])
        elif how == NEAR:
            place[axis] = 0.0
        elif how == CENTRE:
            place[axis] = (max(0.0, area[axis]) - _clamped(node, axis, place[axis + 2])) / 2
        elif how == FAR:
            place[axis] = area[axis] - _clamped(node, axis, place[axis + 2])
    _set(node, *place)


def anchor_shift(anchor: object, grown: float) -> float:
    """How far a frame's edge with the anchor code ``anchor`` moves when the screen grows by ``grown`` over the
    1280 x 1024 reference space (``place_frame``'s rule: 1 or none stays, 2 the whole growth, 0 half of it)."""
    return grown * ANCHOR_SHARES.get(str(anchor).strip() if anchor not in (None, "") else "1", 0.0)


def place_frame(node: SNode, screen: tuple[float, float]) -> None:
    """A frame on the virtual screen: its layout modes against the whole screen, then each edge moved by its own
    anchor (1 or none: stays; 2: keeps its distance from the far screen edge; 0: its place around the centre)."""
    apply_modes(node, screen)
    place = list(node.local)
    edges = (("ALIGNMENT_LEFTHORIZONTAL", "ALIGNMENT_RIGHTHORIZONTAL"),
             ("ALIGNMENT_TOPVERTICAL", "ALIGNMENT_BOTTOMVERTICAL"))  # fmt: skip
    for axis, names in enumerate(edges):
        if place[axis + 2] < 1:  # [I] no stored size and no fill mode: the preview gives the frame the screen
            place[axis], place[axis + 2] = 0.0, screen[axis]
            continue
        grown = screen[axis] - REFERENCE_SIZE[axis]
        near, far = (anchor_shift(prop(node, name, "1"), grown) for name in names)
        place[axis], place[axis + 2] = place[axis] + near, max(0.0, place[axis + 2] + far - near)
    _set(node, *place)


@dataclass
class SPass:
    """What a layout pass needs besides the tree: the text measure and the stored extents the dialog wrote."""

    measure: Measure
    stored: dict[SNode, Rect] = field(default_factory=dict)  # a node -> its extent as written
    parents: dict[SNode, SNode] = field(default_factory=dict)  # the size rules' ``..``


def layout(run: SPass, root: SNode, screen: tuple[float, float]) -> None:
    """Place a dialog's tree on the virtual screen ``screen`` and give every node its absolute ``rect``."""
    for node in root.walk():
        run.stored[node] = node.local
        run.parents.update((child, node) for child in node.children)
        _set(node, *node.local)
    for _ in range(PASSES):
        before = [node.local for node in root.walk()]
        _pass(run, root, None, screen)
        if before == [node.local for node in root.walk()]:
            break
    else:
        root.is_settled = False
    _settle(root, 0.0, 0.0)


def _pass(run: SPass, node: SNode, parent: SNode | None, screen: tuple[float, float]) -> None:
    """One widget's pass: its modes, its children's passes, a box's placing, then its autosize and its modes again."""

    if parent is None:
        _set(node, *run.stored[node])
        place_frame(node, screen)
    else:
        apply_modes(node, raw_client_size(parent))
    area = screen if parent is None else raw_client_size(parent)
    if node.kind == "CARDLAYOUT":
        _size_cards(run, node)
    for child in node.children:  # the hidden ones too: they stand where they would when code shows them
        _pass(run, child, node, screen)
    _apply_size_rules(run, node, node.size_rules)  # the frame's Tick: before the box stacks, after its children's sizes
    if node.is_even_sized:
        _share_width(node)
    if node.kind == "BOXLAYOUT":
        _stack(node)
    if is_on(node.props, "AUTOSIZE"):
        _autosize(node)
        apply_modes(node, area)
        if parent is None:
            _keep_fitted_size(run, node)
    if resize_axes(node):  # before its parent places it: a box stacks it at this size
        _size_to_text(run, node)
        apply_modes(node, area)
    _apply_size_rules(run, node, node.change_rules)  # its ExtentChanged: once it has its size


def _keep_fitted_size(run: SPass, frame: SNode) -> None:
    """An aligned frame starts the next pass at the size it took from its content, so its children's modes act on it."""
    place = list(run.stored[frame])
    for axis, name in enumerate(MODES):
        if prop(frame, name) in (CENTRE, FAR):
            place[axis + 2] = frame.local[axis + 2]
    run.stored[frame] = (place[0], place[1], place[2], place[3])


def _share_width(row: SNode) -> None:
    """``MakeChildrenEvenSized``: each visible child takes the width over their number, the last one 2 px less."""
    shown = [child for child in row.children if child.is_visible]
    for index, child in enumerate(shown):
        x, y, _, height = child.local
        _set(child, x, y, row.local[2] / len(shown) - (2 if index == len(shown) - 1 else 0), height)


def _size_cards(run: SPass, cards: SNode) -> None:
    """[I] A card with no stored width or height takes the card layout's client size on that axis: the game shows
    what such a card holds (the main menu's page titles, the production menu's resource cards)."""
    width, height = client_size(cards)
    for card in cards.children:
        x, y, card_width, card_height = card.local
        stored = run.stored[card]
        _set(card, x, y, width if stored[2] <= 0 else card_width, height if stored[3] <= 0 else card_height)


def _window(run: SPass, node: SNode, path: str) -> SNode | None:
    """``GetWindow(path)`` from ``node``: ``..`` goes up, a name to the child of that path id; None where there is none."""
    found: SNode | None = node
    for part in (part for part in path.split("/") if part):
        if found is None:
            return None
        if part == "..":
            found = run.parents.get(found)
        else:
            found = next((child for child in found.children if child.widget.path_id == part), None)
    return found


EXTENT_AXES = {"Left": 0, "Top": 1, "Width": 2, "Height": 3}


def _apply_size_rules(run: SPass, node: SNode, rules: list[sizerules2070.SAssign]) -> None:
    """The extent assignments of one of the widget's scripts (``sizerules2070``, e.g. the object menus' head: its left
    piece takes the width the right piece leaves, which the box then stacks); an assignment with a window that is
    not there is skipped."""
    for rule in rules:
        target = _window(run, node, rule.target)
        total, is_complete = 0.0, target is not None
        for sign, term in rule.terms:
            if not isinstance(term, sizerules2070.SOperand):
                total += sign * term
                continue
            source = _window(run, node, term.path)
            if source is None:
                is_complete = False
                break
            total += sign * source.local[EXTENT_AXES[term.prop]]
        if target is not None and is_complete:
            place = list(target.local)
            place[EXTENT_AXES[rule.prop]] = max(0.0, total)
            _set(target, *place)


def _stack(box: SNode) -> None:
    """A box places its visible children in ``ZORDER``: rows (``LINE_ORDER`` 0) or columns of ``LINECOLUMNCOUNT``,
    ``XSPACE`` / ``YSPACE`` apart, from the right or bottom edge with ``LEFT_TO_RIGHT`` / ``TOP_TO_BOTTOM`` 0. With
    ``BOXLAYOUT_BEHAVIOUR`` 1 a line ends where the next child would cross the client area, whatever the count."""
    rows = prop(box, "LINE_ORDER", "1") == "0"
    wraps = prop(box, "BOXLAYOUT_BEHAVIOUR") == "1"
    per = max(1, int(decimal(box.props.get("LINECOLUMNCOUNT"), 1)))
    spacing = (decimal(box.props.get("XSPACE"), 5), decimal(box.props.get("YSPACE"), 5))
    mirrored = (not is_on(box.props, "LEFT_TO_RIGHT", True), not is_on(box.props, "TOP_TO_BOTTOM", True))
    area = client_size(box)
    along, across = (0, 1) if rows else (1, 0)
    cursor, largest, edge, count = [0.0, 0.0], 0.0, 0.0, 0
    placed: list[tuple[SNode, list[float]]] = []  # from the left and top; mirrored below
    for child in box.children:
        if not child.is_visible:
            continue
        size = child.local[2:]
        if wraps and count and cursor[along] + size[along] > area[along]:
            cursor[across] = max(edge, cursor[across] + largest) + spacing[across]
            cursor[along], largest, count = 0.0, 0.0, 0
        placed.append((child, list(cursor)))
        edge = max(edge, cursor[across] + size[across])
        largest = max(largest, size[across])
        cursor[along] += size[along] + spacing[along]
        count += 1
        if not wraps and count % per == 0:
            cursor[across] += largest + spacing[across]
            cursor[along], largest = 0.0, 0.0
    for axis in AUTOSIZE_AXES.get(prop(box, "AUTOSIZEORIENTATION"), ()) if is_on(box.props, "AUTOSIZE") else ():
        if mirrored[axis] and placed:  # a box that fits its content mirrors in the size it will have
            area = _with_axis(area, axis, _fitted(box, axis, max(p[axis] + c.local[axis + 2] for c, p in placed)))
    for child, start in placed:
        size = child.local[2:]
        place = [area[axis] - start[axis] - size[axis] if mirrored[axis] else start[axis] for axis in (0, 1)]
        _set(child, place[0], place[1], size[0], size[1])


def _with_axis(area: tuple[float, float], axis: int, value: float) -> tuple[float, float]:
    return (value, area[1]) if axis == 0 else (area[0], value)


def _fit(node: SNode, axis: int, content: float) -> float:
    """The size ``AUTOSIZE`` gives on ``axis`` to content ``content`` long: held between ``MINSIZE`` / ``MAXSIZE``,
    plus the client margins; no content takes no margins (a panel of nothing is 0 long)."""
    if content <= 0:
        return _clamped(node, axis, 0.0)
    margins = insets(node)
    return _clamped(node, axis, _clamped(node, axis, content) + margins[axis] + margins[axis + 2])


def _fitted(box: SNode, axis: int, content: float) -> float:
    """The client size on ``axis`` that ``_autosize`` gives a box whose content ends at ``content``."""
    margins = insets(box)
    return max(0.0, _fit(box, axis, content) - margins[axis] - margins[axis + 2])


def _autosize(node: SNode) -> None:
    """``AUTOSIZE``: the size of the visible children without a layout mode on the axis (``AUTOSIZEORIENTATION`` 0
    width, 1 height, 2 both), held between ``MINSIZE`` / ``MAXSIZE``, plus the widget's own client margins.
    ``AUTOSIZEALIGN_*`` 0 grows to the right or down, 1 to the left or up; another value changes nothing."""
    axes = AUTOSIZE_AXES.get(prop(node, "AUTOSIZEORIENTATION"), ())
    place = list(node.local)
    for axis in axes:
        align = prop(node, ("AUTOSIZEALIGN_HORIZONTAL", "AUTOSIZEALIGN_VERTICAL")[axis])
        if align not in ("0", "1"):
            continue
        spans = [
            (child.local[axis], child.local[axis] + child.local[axis + 2])
            for child in node.children
            if child.is_visible and prop(child, MODES[axis]) == "0"
        ]
        content = max([0.0, *(end for _, end in spans)]) - min([0.0, *(start for start, _ in spans)])
        size = _fit(node, axis, content)
        if align == "1":
            place[axis] += place[axis + 2] - size
        place[axis + 2] = size
    _set(node, *place)


def resize_axes(node: SNode) -> tuple[int, ...]:
    """The axes a label takes from its text (``RESIZEPARENTWINDOW`` 1 both, 2 the height, 3 the width); none for a
    hidden or empty one."""
    if not (node.is_visible and node.text and node.is_sized_by_text):
        return ()
    return RESIZES.get(labeltext.setting_of(node.props).resize, ())


def wrap_width(label: SNode, axes: tuple[int, ...]) -> float:
    """Where a resizing label's text wraps (0: nowhere): with ``ENABLE_LINEBREAK``, at its text box's width when the
    box keeps its width; a box that takes its width from the text drops it for its ``MAXSIZE`` [R], so the text wraps
    there, else nowhere [I: the box's maximum is the label's]."""
    if not labeltext.setting_of(label.props).is_wrapping:
        return 0.0
    left, _top, right, _bottom = insets(label)
    if 0 not in axes:
        return max(1.0, label.local[2] - left - right)
    widest = _bounds(label.props.get("MAXSIZE"))[0]
    return max(1.0, widest - left - right) if widest > 0 else 0.0


def _size_to_text(run: SPass, label: SNode) -> None:
    """A resizing label takes its text's size on its axes (in its font and class, wrapped at ``wrap_width``), its
    client margins around it [I: the text box is the client area]; its own modes then place it at that size."""
    axes = resize_axes(label)
    measured = run.measure(label.text, label.font, wrap_width(label, axes), label.style)
    margins = insets(label)
    place = list(label.local)
    for axis in axes:
        place[axis + 2] = measured[axis] + margins[axis] + margins[axis + 2]
    _set(label, *place)


def _settle(node: SNode, origin_x: float, origin_y: float) -> None:
    """Absolute rectangles from the local ones: each in its parent's client area."""
    x, y, width, height = node.local
    node.rect = (origin_x + x, origin_y + y, width, height)
    left, top, _, _ = insets(node)
    for child in node.children:
        _settle(child, node.rect[0] + left, node.rect[1] + top)


def stored_extent(props: dict) -> Rect:
    left, top, width, height = extent(props)
    return float(left), float(top), float(width), float(height)
