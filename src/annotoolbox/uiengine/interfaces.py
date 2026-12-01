"""The two seams of the engine core: what text takes (metrics) and what a frame is drawn through (the canvas).

The core places and draws no pixels itself. A metrics provider answers how large a text is; a canvas backend takes the
placed draw items (``layout.SFrame``). The Toolbox's Qt painter is the first of each (``uiedit.fonts``,
``uiedit.canvas``); the plan for the later providers and backends is in docs/ui/phoenix-engine.md, sections 3.2 and 3.3.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from .labels import STextStyle
from .layouttypes import SClip, SDrawItem
from .matrices import Matrix
from .pictures import SPicture

# What ``layoutcontext.CContext`` holds today (``m_measure``, ``m_fonts``): the two calls of IMetrics as functions.
TMeasure = Callable[[str, STextStyle, float], tuple[float, float]]
TFamily = Callable[[str | None, str], tuple[str | None, float]]


class IMetrics(Protocol):
    """What the layout asks of the text: a text's size in its style, and the family drawing a localized font."""

    def measure(self, text: str, style: STextStyle, width_px: float) -> tuple[float, float]:
        """The size a text takes: one line, or wrapped at ``width_px`` (a wrapped text is as wide as its widest line)."""
        ...

    def family(self, font: str | None, language: str) -> tuple[str | None, float]:
        """The family that draws a localized font and its size factor; ``None``: a stand-in."""
        ...


class ICanvas(Protocol):
    """The calls a drawing backend answers; matrices map a widget's own units into the reference space."""

    def quad(self, item: SDrawItem, picture: SPicture | None) -> None: ...

    def effected(self, picture: SPicture | None, fx: dict, seconds: float = 0.0) -> SPicture | None:
        """A picture with an item's effects, in the colour space this backend draws in."""
        ...

    def text(self, item: SDrawItem) -> None: ...

    def outline(
        self, matrix: Matrix, size_px: tuple[float, float], color: tuple[int, int, int], width_px: float
    ) -> None: ...

    def layered(
        self, item: SDrawItem, masks: list[tuple[SClip, SPicture | None]], draw: Callable[[ICanvas], None]
    ) -> None: ...
