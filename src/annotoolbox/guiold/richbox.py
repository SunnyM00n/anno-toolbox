"""What the rich-text layout gives (``richlayout``, ``richtables``): a laid-out part with its draw items and boxes,
and the box rules both share: a block's content width and what a box draws behind its content.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ..uicore.drawlist import SDrawItem, SPictureRef
from ..uicore.matrices import translate
from .richstyle import SComputed

ICON, PICTURE, BACKGROUND = "icon", "picture", "background"  # the origins of a picture item's reference


@dataclass(frozen=True)
class SRichBox:
    """A box the layout made, for the inspector and the tests: its kind (``block``, ``inline-block``, ``table``,
    ``cell``, ``line``), the element's name and its rectangle (border box; a line its line box)."""

    kind: str
    name: str
    rect: tuple[float, float, float, float]


@dataclass
class SLaid:
    """A laid-out part: its size, its draw items (in its own pixels from its top left) and its boxes."""

    width: float
    height: float
    items: list[SDrawItem] = field(default_factory=list)
    boxes: list[SRichBox] = field(default_factory=list)

    def moved(self, dx: float, dy: float) -> SLaid:
        """The same, ``dx``, ``dy`` further."""
        items = [
            replace(item, matrix=(*item.matrix[:4], item.matrix[4] + dx, item.matrix[5] + dy)) for item in self.items
        ]
        boxes = [replace(box, rect=(box.rect[0] + dx, box.rect[1] + dy, *box.rect[2:])) for box in self.boxes]
        return SLaid(self.width, self.height, items, boxes)

    def add(self, other: SLaid, dx: float = 0.0, dy: float = 0.0) -> None:
        """``other``'s items and boxes, ``dx``, ``dy`` further, after this one's."""
        moved = other.moved(dx, dy)
        self.items += moved.items
        self.boxes += moved.boxes


def content_width(style: SComputed, width: float | None, outside: float) -> float | None:
    """A block's content width: its own ``width``, a share of the width around it [I: of the content box], else what
    ``width`` leaves; held between ``min-width`` and ``max-width``; None where nothing bounds it."""
    if style.width is not None:
        inner = style.width
    elif style.share is not None and width is not None:
        inner = style.share * width - outside
    elif width is not None:
        inner = width - outside
    else:
        return None
    if style.max_width is not None:
        inner = min(inner, style.max_width)
    if style.min_width is not None:
        inner = max(inner, style.min_width)
    return max(0.0, inner)


def backdrop(style: SComputed, box: tuple[float, float, float, float]) -> list[SDrawItem]:
    """What a box draws behind its content: its ``background-color``, then its background picture, over its border
    box (its padding inside)."""
    x, y, width, height = box
    out = []
    if style.background_color is not None:
        out.append(SDrawItem("box", translate(x, y), (width, height), color=style.background_color))
    if style.background:
        out.append(
            SDrawItem("image", translate(x, y), (width, height), picture=SPictureRef(style.background, BACKGROUND))
        )
    return out
