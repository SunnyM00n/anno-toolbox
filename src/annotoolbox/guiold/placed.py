"""What a painter of the old interface draws: one plain record per shown widget, in draw order, with its rectangle, the
rectangle it is cut to, its alpha, scale and rotation (docs/ui/old-gui.md "Placing"). Qt-free.

``frame_of(root)`` is the entry, on a tree ``scene.build`` placed; ``stack(roots)`` orders several frames, and
``select(entries, x, y)`` finds the widget drawn on top at a point. Within a widget the painter draws ``LAYERS`` in that
order; its children follow as entries of their own.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from ..sources.assetdb import decimal
from ..uicore.matrices import IDENTITY, Matrix, Rect, bounds, mul, translate
from . import placing, tilt2070
from .gui2070 import is_on
from .placing import SNode

LAYERS = ("background", "focus", "icon", "text", "overlay")  # a widget's own, then its children
STENCILS = "EFFECTPANEL"  # its subtree is cut by its own clip only


@dataclass(frozen=True)
class SPlaced:
    node: SNode
    rect: Rect  # absolute, before scale and rotation
    client: Rect  # where its children are placed, as ``rect``
    matrix: Matrix  # from ``rect``'s space to the screen: its own and its ancestors' scale and rotation
    clip: Rect | None  # the screen rectangle its pictures are cut to; None: the whole screen
    alpha: float  # its own times its ancestors'
    scale: tuple[float, float]  # likewise
    rotation: float  # degrees, summed down the tree
    order: int  # its draw position among the frame's entries
    projection: tilt2070.Homography | None = None  # the tilts of its effect panels, applied after ``matrix``

    @property
    def drawn(self) -> Rect:
        """The bounds of ``rect`` as it appears on the screen."""
        if self.projection is None:
            return transformed(self.matrix, self.rect)
        whole = tilt2070.compose(self.projection, tilt2070.from_affine(self.matrix))
        return tilt2070.outline(whole, self.rect) or (0.0, 0.0, 0.0, 0.0)


def transformed(matrix: Matrix, rect: Rect) -> Rect:
    """The bounds of ``rect`` after ``matrix``, as a rectangle again."""
    x, y, width, height = rect
    left, top, right, bottom = bounds(mul(matrix, translate(x, y)), width, height)
    return left, top, right - left, bottom - top


def intersect(first: Rect | None, second: Rect) -> Rect:
    """The part both cover (a width or height of 0 where they do not meet); None covers everything."""
    if first is None:
        return second
    left, top = max(first[0], second[0]), max(first[1], second[1])
    right = min(first[0] + first[2], second[0] + second[2])
    bottom = min(first[1] + first[3], second[1] + second[3])
    return left, top, max(0.0, right - left), max(0.0, bottom - top)


def _own_matrix(node: SNode) -> tuple[Matrix, tuple[float, float], float]:
    """A widget's scale about its centre (``SCALECENTER``) or its top left, and its ``ROTATION`` about its centre [I],
    scale first [I]."""
    scale_x, scale_y = placing.scale_of(node)
    degrees = decimal(node.props.get("ROTATION"), 0.0)
    if (scale_x, scale_y) == (1.0, 1.0) and not degrees:
        return IDENTITY, (1.0, 1.0), 0.0
    x, y, width, height = node.rect
    centre = (x + width / 2, y + height / 2)
    scale_at = centre if is_on(node.props, "SCALECENTER") else (x, y)
    scaled = (scale_x, 0.0, 0.0, scale_y, scale_at[0] * (1 - scale_x), scale_at[1] * (1 - scale_y))
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    turned = (
        cosine,
        sine,
        -sine,
        cosine,
        centre[0] - cosine * centre[0] + sine * centre[1],
        centre[1] - sine * centre[0] - cosine * centre[1],
    )
    return mul(turned, scaled), (scale_x, scale_y), degrees


@dataclass(frozen=True)
class _SInherited:
    matrix: Matrix = IDENTITY
    clip: Rect | None = None
    alpha: float = 1.0
    scale: tuple[float, float] = (1.0, 1.0)
    rotation: float = 0.0
    is_stencilled: bool = False  # inside an effect panel: no further cuts
    projection: tilt2070.Homography | None = None


def screen_rects(root: SNode) -> dict[int, Rect]:
    """Each window with a ``UNIQUEID``: its rectangle on the screen, after its own and its ancestors' scale and rotation
    (``tilt2070`` finds a vanishing window by it)."""
    out: dict[int, Rect] = {}

    def walk(node: SNode, above: Matrix) -> None:
        matrix = mul(above, _own_matrix(node)[0])
        if node.widget.uid:
            out[node.widget.uid] = transformed(matrix, node.rect)
        for child in node.children:
            walk(child, matrix)

    walk(root, IDENTITY)
    return out


def _tilted(
    node: SNode, matrix: Matrix, above: tilt2070.Homography | None, find: Callable[[int], Rect | None]
) -> tuple[bool, tilt2070.Homography | None]:
    """(whether the widget is drawn, the projection it and its subtree take): an effect panel's tilt after its
    ancestors' [I]; a panel with a corner behind the camera is not drawn."""
    tilt = tilt2070.tilt_of(node)
    if tilt is None:
        return True, above
    screen = transformed(matrix, node.rect)
    own = tilt2070.homography(tilt, screen, tilt2070.vanishing_of(tilt, find))
    if tilt2070.outline(own, screen) is None:
        return False, above
    return True, own if above is None else tilt2070.compose(above, own)


def frame_of(root: SNode) -> list[SPlaced]:
    """The shown widgets of a placed dialog in draw order: each before its children, the children in ``ZORDER``."""
    out: list[SPlaced] = []
    screen: dict[int, Rect] | None = None  # built when a tilt names a vanishing window

    def find(uid: int) -> Rect | None:
        nonlocal screen
        screen = screen_rects(root) if screen is None else screen
        return screen.get(uid)

    def walk(node: SNode, above: _SInherited) -> None:
        if not node.is_visible:
            return
        own, scale, degrees = _own_matrix(node)
        matrix = mul(above.matrix, own)
        is_drawn, projection = _tilted(node, matrix, above.projection, find)
        if not is_drawn:
            return
        alpha = max(0.0, min(1.0, decimal(node.props.get("ALPHA"), 1.0)))  # [I] the product down the tree
        here = _SInherited(
            matrix,
            above.clip,
            above.alpha * alpha,
            (above.scale[0] * scale[0], above.scale[1] * scale[1]),
            above.rotation + degrees,
            above.is_stencilled,
            projection,
        )
        entry = SPlaced(node, node.rect, placing.client(node), here.matrix, here.clip, here.alpha, here.scale,
                        here.rotation, len(out), projection)  # fmt: skip
        out.append(entry)
        for child in node.children:
            walk(child, _passed_on(entry, child, here))

    walk(root, _SInherited())
    return out


def _passed_on(parent: SPlaced, child: SNode, here: _SInherited) -> _SInherited:
    """What a child is drawn with: cut to its parent's client area within the parent's rectangle and the parent's own
    clip [I]; with ``CLIPPINGDISABLED`` the clip its parent got. An effect panel's subtree keeps the panel's."""
    stencilled = here.is_stencilled or parent.node.kind == STENCILS
    clip = here.clip
    if not stencilled and not is_on(child.props, "CLIPPINGDISABLED"):
        within = intersect(transformed(here.matrix, parent.client), parent.drawn)
        clip = intersect(clip, within)
    return _SInherited(here.matrix, clip, here.alpha, here.scale, here.rotation, stencilled, here.projection)


def stack(roots: Iterable[SNode]) -> list[SNode]:
    """Several frames in draw order: by ``ZORDER``, the highest on top; ties keep their order [I]."""
    return sorted(roots, key=lambda root: int(decimal(root.props.get("ZORDER"), 0)))


def _covers(rect: Rect, x: float, y: float) -> bool:
    return rect[0] <= x < rect[0] + rect[2] and rect[1] <= y < rect[1] + rect[3]


def pick(entries: list[SPlaced], x: float, y: float) -> SNode | None:
    """The widget drawn last at a point, of those whose drawn rectangle and clip hold it."""
    for entry in reversed(entries):
        if _covers(entry.drawn, x, y) and (entry.clip is None or _covers(entry.clip, x, y)):
            return entry.node
    return None
