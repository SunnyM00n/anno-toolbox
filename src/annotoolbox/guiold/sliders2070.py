"""Sliders of 2070's interface played: a ``SLIDER``'s value from the pointer and from the keys.

Start at ``value_at`` (a pointer on the track) and ``stepped`` (a key or the wheel). The property names are the
dialogs' [F] (``CURRENTVALUE``, ``RESOLUTION``, ``STEPSIZE``, ``PAGESIZE``, ``SLIDER_VERTICAL``, ``SLIDER_ENABLE_WHEEL``);
what they mean to the program is not read, so the rules are [I]: a value runs from 0 to ``RESOLUTION``, the thumb
follows the pointer along the slider's whole client area from the left (top), values are multiples of ``STEPSIZE``,
``THUMBJUMPMODE`` is ignored (docs/ui/old-gui-engine.md, "O6: what is built").
"""

from __future__ import annotations

from ..sources.assetdb import decimal
from . import placing
from .gui2070 import is_on
from .placing import SNode

DEFAULT_RESOLUTION = 100.0  # [I] a slider without ``RESOLUTION``
DEFAULT_STEP = 1.0  # [I] without ``STEPSIZE``


def maximum(node: SNode) -> float:
    found = decimal(node.props.get("RESOLUTION"), 0.0)
    return found if found > 0 else DEFAULT_RESOLUTION


def step_size(node: SNode) -> float:
    found = decimal(node.props.get("STEPSIZE"), 0.0)
    return found if found > 0 else DEFAULT_STEP


def page_size(node: SNode) -> float:
    found = decimal(node.props.get("PAGESIZE"), 0.0)
    return found if found > 0 else step_size(node)


def is_vertical(node: SNode) -> bool:
    return is_on(node.props, "SLIDER_VERTICAL")


def has_wheel(node: SNode) -> bool:
    return is_on(node.props, "SLIDER_ENABLE_WHEEL")


def clamped(node: SNode, value: float) -> float:
    return max(0.0, min(maximum(node), value))


def initial(node: SNode) -> float:
    """The value a slider starts with: its ``CURRENTVALUE``."""
    return clamped(node, decimal(node.props.get("CURRENTVALUE"), 0.0))


def value_at(node: SNode, x: float, y: float) -> float:
    """The value the thumb takes with the pointer at a point: its place along the client area, to a multiple of the
    step."""
    left, top, width, height = placing.client(node)
    length = height if is_vertical(node) else width
    share = ((y - top) if is_vertical(node) else (x - left)) / length if length > 0 else 0.0
    step = step_size(node)
    return clamped(node, round(max(0.0, min(1.0, share)) * maximum(node) / step) * step)


def stepped(node: SNode, value: float, direction: int, is_page: bool = False) -> float:
    """The value one ``STEPSIZE`` (``PAGESIZE``) up for 1, down for -1."""
    return clamped(node, value + direction * (page_size(node) if is_page else step_size(node)))
