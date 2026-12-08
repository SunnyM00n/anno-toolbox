"""A widget of 2070's interface and its state as draw items: the background in that state, the icon, a picture box's
picture, a progress bar, and a button's overlay.

Start at ``widget_pictures`` (``SSubject`` in, ``SPictures`` out: what lies under the widget's text and what lies over
it); the tiles are ``backgrounds``, the tints ``color2070``. The rules are in docs/ui/old-gui-engine.md §1.5.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace

from ..sources.assetdb import decimal
from ..uicore.matrices import Rect
from . import backgrounds
from .backgrounds import SItem, SWedge
from .color2070 import ColorReader, EShader, SPaint, paint_of
from .files import SLook, STile
from .gui2070 import is_on

GAUGES = ("PB_Background", "PB_Bar", "PB_Overlay")  # the background states a gauge is drawn from
GAUGE_KINDS = ("PROGRESSBAR", "CIRCULARLYPROGRESSBAR")  # the widget kinds that are gauges
ENDINGS = {
    "A1": 0.0,
    "B1": 360.0,
    "A2": 360.0,
    "B2": 360.0,
}  # a circular bar's angles, as ``DEFAULT_TEMPLATE`` has them
DISABLED_ICON_ALPHA = 0.4  # [E] a disabled widget's icon is grey and at most this opaque
LookReader = Callable[[str], Mapping[str, SLook]]  # ``files.COldGui.background``


@dataclass(frozen=True)
class SSubject:
    """A placed widget and the state it is drawn in: what its pictures need."""

    kind: str
    props: dict
    background: str
    rect: Rect
    client: Rect  # where its content goes: ``rect`` less the state's client area offsets
    icon: STile | None = None
    state: str = "Normal"  # the page's state (``scene.STATES``)
    alpha: float = 1.0
    scale: tuple[float, float] = (1.0, 1.0)  # the scale the widget is drawn with, which ``ICONSCALE`` weighs
    is_disabled: bool = False  # by an ancestor (its own ``DISABLE`` is read from ``props``)


@dataclass
class SPictures:
    """A widget's quads in draw order, around its text."""

    under: list[SItem] = field(default_factory=list)
    over: list[SItem] = field(default_factory=list)
    look: SLook | None = None  # the background state drawn
    frame: list[SItem] = field(default_factory=list)  # the widget's own rectangle alone: its background layers


@dataclass(frozen=True)
class SPictureSources:
    """What the pictures are read from: a background's states by path, and the colour reader."""

    looks: LookReader
    color: ColorReader


def is_disabled(props: dict, is_ancestor_disabled: bool = False) -> bool:
    return is_ancestor_disabled or is_on(props, "DISABLE")


def _states(sources: SPictureSources, placed: SSubject) -> Mapping[str, SLook]:
    return sources.looks(placed.background) if placed.background else {}


def asked_state(placed: SSubject) -> str:
    """The state name the widget asks its background for; a drop zone's ``DZ_`` state is asked as it is."""
    if placed.state.startswith("DZ_"):
        return placed.state
    return backgrounds.state_name(
        placed.state, placed.kind, is_on(placed.props, "TOGGLEBUTTON"), is_disabled(placed.props, placed.is_disabled)
    )


def background_items(
    sources: SPictureSources, placed: SSubject, previous: str = "", elapsed_ms: float | None = None
) -> tuple[list[SItem], SLook | None]:
    """The background's quads in the widget's state, and that state. With ``previous`` (a state name) and
    ``elapsed_ms``, a ``BLEND_BKG`` button draws the old picture over the new one, fading out."""
    looks = _states(sources, placed)
    if placed.kind in GAUGE_KINDS and any(name in looks for name in GAUGES):
        return [], None  # ``progress_items`` draws a gauge's three states
    wanted = asked_state(placed)
    last = backgrounds.shown_look(looks, previous) if previous else None
    look = backgrounds.shown_look(looks, wanted, last)
    if look is None:
        return [], None
    paint = paint_of(sources.color, placed.props, look.tint, placed.alpha)
    items = backgrounds.tile_items(look, placed.rect, paint)
    fades = (
        elapsed_ms is not None
        and last is not None
        and placed.kind == "BUTTON"
        and is_on(placed.props, "BLEND_BKG", True)
        and backgrounds.blends(previous, wanted)
    )
    if fades and last is not None and elapsed_ms is not None:
        old = paint_of(sources.color, placed.props, last.tint, placed.alpha * backgrounds.old_alpha(elapsed_ms))
        if old.alpha > 0:
            items += backgrounds.tile_items(last, placed.rect, old)
    return items, look


def icon_rect(placed: SSubject, icon: STile) -> Rect:
    """Where a widget's icon goes [E]. ``ICONSTRETCH`` 1: the client area less ``ICONSPACE`` (``ICONLEFT`` and
    ``ICONTOP``, then ``ICONWIDTH`` and ``ICONHEIGHT`` as the right and bottom insets). 0: the icon at its own size
    with its top left at ``ICONLEFT`` and ``ICONTOP``. ``ICONSCALE`` k draws it at the scale 1 + (window scale - 1) x
    k; the rectangle is before the widget's own scale, which the painter applies."""
    space = placed.props.get("ICONSPACE")
    space = space if isinstance(space, dict) else {}

    def inset(name: str) -> float:  # 2070 names the fields ``ICONLEFT`` ..., 1404 and 1701 ``LEFT`` ...
        return decimal(space.get(f"ICON{name}", space.get(name)), 0.0)

    x, y, width, height = placed.client
    left, top, right, bottom = inset("LEFT"), inset("TOP"), inset("WIDTH"), inset("HEIGHT")
    area = (x + left, y + top, width - left - right, height - top - bottom)
    if is_on(placed.props, "ICONSTRETCH"):
        out = (area[0], area[1], max(0.0, area[2]), max(0.0, area[3]))
    else:
        own_width, own_height = float(icon.w), float(icon.h)
        out = (area[0], area[1], own_width, own_height)
    weight = decimal(placed.props.get("ICONSCALE"), 1.0)
    factors = [(1.0 + (scale - 1.0) * weight) / scale if scale else 1.0 for scale in placed.scale]
    grown_x, grown_y = out[2] * (factors[0] - 1.0), out[3] * (factors[1] - 1.0)
    return out[0] - grown_x / 2, out[1] - grown_y / 2, out[2] + grown_x, out[3] + grown_y


def _disabled_paint(paint: SPaint) -> SPaint:
    """[E] A disabled widget's icon, whatever its background: the widget's colour turned grey (saturation 0, its value
    kept) and the alpha at most ``DISABLED_ICON_ALPHA``."""
    if paint.shader is EShader.HSV:
        grey = (paint.color[0], 0.0, paint.color[2])
    else:
        top = max(paint.color)
        grey = (top, top, top)
    return SPaint(paint.shader, grey, min(paint.alpha, DISABLED_ICON_ALPHA))


def icon_items(sources: SPictureSources, placed: SSubject, look: SLook | None) -> list[SItem]:
    """The icon's quad: tinted by the state's ``m_IconColor`` (a disabled widget's by ``_disabled_paint`` alone), past
    the parent's clip with ``ICONCLIP`` 0."""
    icon = placed.icon
    if icon is None or not icon.atlas or icon.w <= 0 or icon.h <= 0:
        return []
    target = icon_rect(placed, icon)
    if target[2] <= 0 or target[3] <= 0:
        return []
    is_greyed = is_disabled(placed.props, placed.is_disabled) or placed.state.endswith("Disabled")
    tint = look.icon_tint if look is not None and not is_greyed else None
    paint = paint_of(sources.color, placed.props, tint, placed.alpha)
    if is_greyed:
        paint = _disabled_paint(paint)
    source = (float(icon.x), float(icon.y), float(icon.w), float(icon.h))
    return [SItem(icon.atlas, source, target, paint, is_unclipped=not is_on(placed.props, "ICONCLIP", True))]


def picture_items(placed: SSubject, size: tuple[float, float] | None) -> list[SItem]:
    """A picture box's loose picture (``size`` its pixels). [I] Stretched over the widget for every
    ``PICTURESCALEMODE``: what the modes 0 to 5 do is not read, and the shipped fixed pictures have their box's size."""
    path = str(placed.props.get("PICTURE") or "").strip()
    if placed.kind != "PICTUREBOX" or not path or size is None:
        return []
    return [SItem(path, (0.0, 0.0, float(size[0]), float(size[1])), placed.rect, SPaint(alpha=placed.alpha))]


def progress_share(props: dict, is_clamped: bool = True) -> float:
    """The filled share of a progress bar by its ``CURRENTVALUE`` and ``MAXVALUE``; a circular bar's is not limited."""
    most = decimal(props.get("MAXVALUE"), 0.0)
    share = decimal(props.get("CURRENTVALUE"), 0.0) / most if most > 0 else 0.0
    return max(0.0, min(1.0, share)) if is_clamped else share


def sector_edges(props: dict, share: float) -> tuple[float, float]:
    """The two angles a circular bar's fill lies between at ``share``, the lower first [E]: one end moves from ``A1``
    to ``B1``, the other from ``A2`` to ``B2``."""
    angles = {name: decimal(props.get(name), default) for name, default in ENDINGS.items()}
    start = angles["A1"] + (angles["B1"] - angles["A1"]) * share
    end = angles["A2"] + (angles["B2"] - angles["A2"]) * share
    return min(start, end), max(start, end)


def _bar_items(placed: SSubject, items: list[SItem]) -> list[SItem]:
    """``PB_Bar``'s quads cut at the value [E]: a straight bar's from the left (a vertical one's from the bottom, none
    with a ``MAXVALUE`` below 2), a circular bar's to its wedge, angle 0 up and clockwise."""
    x, y, width, height = placed.rect
    if placed.kind == "CIRCULARLYPROGRESSBAR":
        start, end = sector_edges(placed.props, progress_share(placed.props, is_clamped=False))
        if end - start >= 360.0:
            return items
        wedge = SWedge((x + width / 2, y + height / 2), start, end)
        return [replace(item, wedge=wedge) for item in items] if end > start else []
    if decimal(placed.props.get("MAXVALUE"), 0.0) < 2:
        return []
    share = progress_share(placed.props)
    if is_on(placed.props, "PROGRESSBAR_VERTICAL"):
        return backgrounds.cut_items(items, (x, y + height * (1.0 - share), width, height * share))
    return backgrounds.cut_items(items, (x, y, width * share, height))


def progress_items(sources: SPictureSources, placed: SSubject, names: tuple[str, ...] = GAUGES) -> list[SItem]:
    """``PB_Background``, ``PB_Bar`` cut at the value (not stretched), ``PB_Overlay``; those of ``names``."""
    if placed.kind not in GAUGE_KINDS:
        return []
    looks = _states(sources, placed)
    out = []
    for name in names:
        look = looks.get(name)
        if look is None:
            continue
        items = backgrounds.tile_items(
            look, placed.rect, paint_of(sources.color, placed.props, look.tint, placed.alpha)
        )
        out += _bar_items(placed, items) if name == "PB_Bar" else items
    return out


def overlay_items(sources: SPictureSources, placed: SSubject, look: SLook | None) -> list[SItem]:
    """A button's ``Overlay_<state>``, drawn over its content when the background has one."""
    if placed.kind != "BUTTON" or look is None:
        return []
    overlay = _states(sources, placed).get(f"Overlay_{look.name}")
    if overlay is None:
        return []
    return backgrounds.tile_items(overlay, placed.rect, paint_of(sources.color, placed.props, overlay.tint, placed.alpha))  # fmt: skip


def widget_pictures(
    sources: SPictureSources,
    placed: SSubject,
    picture_size: tuple[float, float] | None = None,
    previous: str = "",
    elapsed_ms: float | None = None,
) -> SPictures:
    """A widget's quads in the game's order: background, then content (icon, picture, gauge), then, after the text, a
    button's overlay. ``picture_size`` is the pixel size of a picture box's picture; ``previous`` (a state of the page)
    and ``elapsed_ms`` are a cross-fade's."""
    before = asked_state(replace(placed, state=previous)) if previous else ""
    under, look = background_items(sources, placed, before, elapsed_ms)
    frame = under + progress_items(sources, placed, (GAUGES[0], GAUGES[2]))
    under = under + picture_items(placed, picture_size) + progress_items(sources, placed)
    under += icon_items(sources, placed, look)
    return SPictures(under, overlay_items(sources, placed, look), look, frame)
