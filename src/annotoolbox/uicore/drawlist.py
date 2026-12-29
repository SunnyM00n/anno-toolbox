"""The draw list both engines give: draw items with their masks, the boxes of the open file's elements, and the frame.

An engine places its widgets into an ``SFrame``; the drawing backends, the checks and the editor take it from there.
Matrices are ``matrices``'s, a picture's part is ``uvmap``'s, a text's style ``textstyle``'s.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum

from .matrices import IDENTITY, Matrix
from .textstyle import STextStyle
from .uvmap import WHOLE, SUv

SLOT = "placeholder:"  # the start of a picture name that stands for a slot the game fills at run time


class EMaskMode(IntEnum):
    """How a mask combines with the others: an engine maps its files' values to these (the numbers are not a file's)."""

    INTERSECTS = 0  # a mask on its own: what it covers shows only through it
    UNION_OPENS = 1  # the first of a run of masks that add up
    UNION_CLOSES = 2  # the last of such a run


@dataclass(frozen=True)
class SPictureRef:
    """A picture an engine has resolved: ``name`` is what its picture source finds (a game path, an image id, a slot's
    name after ``SLOT``; "" where nothing names one), ``origin`` what reports call it (None: named at run time)."""

    name: str
    origin: str | None = None

    @property
    def slot(self) -> str | None:
        """The slot's name where the picture is one the game fills at run time, else None."""
        return self.name[len(SLOT) :] if self.name.startswith(SLOT) else None


@dataclass
class SClip:
    """A mask over a draw item: its rectangle, and for a soft mask its picture and the soft mask's values."""

    matrix: Matrix
    size: tuple[float, float]
    picture: SPictureRef | None = None  # the mask's picture
    soft: dict | None = None  # a soft mask's values: the picture's alpha, smooth-stepped, multiplies
    mode: EMaskMode = EMaskMode.INTERSECTS  # a union's ends make one clip (``joined``)
    pieces: tuple[SClip, ...] = ()  # such a run: it passes where any piece does; matrix and size are their bounds
    uv: SUv = WHOLE  # the picture's part and what lies past its edge
    # a circular pie that cuts instead of the rectangle, in ``matrix``'s units: centre x, y, radius, start angle and
    # turn in degrees, from the right and against the clock (a circular bar's fill)
    pie: tuple[float, float, float, float, float] | None = None


class EBlend(IntEnum):
    """How an item is laid over what is under it: the drawing's own words, an engine maps its files' values to them."""

    NORMAL = 0
    ADD = 1
    MULTIPLY = 2
    NONE = 3  # nothing is written


@dataclass
class SDrawItem:
    """One thing a frame draws, in draw order: its box (``matrix``, ``size``), its look and the masks over it."""

    kind: str  # image, text, video, box, fill (a flat colour, drawn as it is: ``color``, ``alpha``)
    matrix: Matrix
    size: tuple[float, float]
    color: tuple[int, int, int] = (255, 255, 255)
    alpha: float = 1.0
    blend: EBlend = EBlend.NORMAL
    picture: SPictureRef | None = None
    nine: tuple[float, float, float, float] | None = None  # the border as fractions: left, top, right, bottom
    uv: SUv = WHOLE  # the picture's part (scaled, shifted, turned) and its address mode
    text: str = ""
    style: STextStyle | None = None
    clips: list[SClip] = field(default_factory=list)
    effects: dict[str, dict] = field(default_factory=dict)  # the picture's effects, by name
    owner: int = 0  # id() of the element of the open file the item belongs to
    is_mask: bool = False  # a mask widget: not drawn, it clips the masked siblings after it
    homography: tuple[float, ...] | None = None  # a plane projection after ``matrix``: 3 x 3 row-major on (x, y, 1)


@dataclass
class SBox:
    """Where an element of the open file stands, drawn or not: what the editor outlines, picks and moves."""

    matrix: Matrix
    size: tuple[float, float]
    is_visible: bool = True
    is_counted: bool = True  # whether its container measures it
    parent: Matrix = IDENTITY  # the parent's matrix: a move in the preview is a move in the parent's units
    is_mask: bool = False  # a mask widget: it takes no input


@dataclass(frozen=True)
class SGhost:
    """What the design view outlines where nothing is placed [ours]: a list the game did not fill (the list file's
    rectangle and its item template at the first place) or a loader whose value is set at run time (its box, twice).
    It draws nothing; ``owner``: id() of the open file's element a click on it selects."""

    list_matrix: Matrix
    list_size: tuple[float, float]
    matrix: Matrix
    size: tuple[float, float]
    owner: int
    name: str
    is_set_at_run_time: bool = False  # a loader without a value, not an empty list


@dataclass
class SFrame:
    """A placed file: what an engine gives and the backends, the checks and the editor read."""

    size: tuple[float, float]
    items: list[SDrawItem] = field(default_factory=list)
    boxes: dict[int, SBox] = field(default_factory=dict)
    ghosts: list[SGhost] = field(default_factory=list)  # design view only: never drawn, saved or counted
    notes: list[str] = field(default_factory=list)
    hits: list = field(default_factory=list)  # the areas Play mode's input reaches, drawn order (the engine's records)
    spans: list = field(default_factory=list)  # where each placed file's items and hits are (the engine's records)
    picks: list = field(
        default_factory=list
    )  # every area a design view can select, drawn order: the hits and the plain ones
