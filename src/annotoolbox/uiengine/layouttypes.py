"""The records the placer hands between its steps: what a widget passes down, how one template is placed, a child, a
list being placed. ``layout`` places the widgets; the draw items and the frame it makes are ``uicore.drawlist``'s."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..uicore.drawlist import SClip
from . import arrange, elements
from .scope import CScope


@dataclass(frozen=True)
class SPaint:
    """What a widget hands down to everything under it: colour, alpha, the masks that cover it and its effects."""

    color: tuple[int, int, int] = (255, 255, 255)
    alpha: float = 1.0
    clips: tuple[SClip, ...] = ()
    effects: dict = field(default_factory=dict)  # drawn effects of the containers above (effects.drawn)
    # the input's view of what is above: their boxes (matrix, size), and whether one of them takes nothing under it
    # (a ``Scale`` axis of 0, a ``HitArea`` of shape None); input.md "The hit test"
    reach: tuple = ()
    is_cut: bool = False


@dataclass(frozen=True)
class STemplateRun:
    """How one template is placed: ``is_measure_only`` (boxes only, nothing painted), the ``stack`` of template keys
    above it, the ``owner`` element, the ``paint`` it inherits and ``data_owner``, the key a list's data is read by."""

    is_measure_only: bool = False
    stack: tuple = ()
    owner: object = None
    paint: SPaint | None = None
    data_owner: str | None = None
    scale: tuple[float, float] = (1.0, 1.0)  # the placing container's own scale (what FixedToParent divides by)
    trail: tuple | None = ()  # the placing instances from the open file down (``playstate.Trail``; None: a measure)
    placing: str = ""  # the baseline's key of the placing container (``Placer._placing_key``)
    groups: tuple = ()  # the placing container's ``RadialGroupLayout`` groups, for a wheel (``listlayout.radial_groups``)
    box: tuple | None = None  # the placing container's box: (where it starts, its size)
    name: str = ""  # the placing container's name, for an outline in its place


@dataclass
class SChild:
    """A child of a group or template with its own values, before the group's rule moves it."""

    element: elements.SElement
    overrides: dict
    is_visible: bool
    is_counted: bool
    inputs: dict
    slot: arrange.SSlot
    origin: tuple[float, float] = (0.0, 0.0)  # where its box starts from its own origin (a label's text)


@dataclass(frozen=True)
class SListFile:
    """A list file and what the scopes of its items are made of, as ``CPlacer.scope`` takes it."""

    key: str
    root: dict
    inputs: dict
    owner_key: str
    is_kept: bool


@dataclass
class SListed:
    """A list file being placed: its kind, its item child, its element count and keys, what it is given (the item
    count with it), the scope of its first item and what every item is given from all of them (``_compared``)."""

    kind: str
    item: elements.SElement
    count: int
    element: Callable[[int], str]
    inputs: dict
    scope: CScope
    given: tuple = ()
