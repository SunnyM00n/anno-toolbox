"""The game windows a screen can be placed in: a shape's ratio and size in pixels.

``find(shapes, name)`` gives a shape by the name a setting keeps, ``view_values`` the values a view takes from one.
Each engine lists its own shapes, its reference first.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

REFERENCE = "reference"


@dataclass(frozen=True)
class SWindowShape:
    """A game window: its ratio's name and its size in pixels; 0 by 0 is the engine's own reference."""

    ratio: str
    width_px: int = 0
    height_px: int = 0

    @property
    def name(self) -> str:
        """What a setting keeps: the size, or "reference"."""
        return f"{self.width_px}x{self.height_px}" if self.height_px else REFERENCE

    @property
    def aspect(self) -> float:
        """The window's width over its height; 0 for the engine's reference."""
        return self.width_px / self.height_px if self.height_px else 0.0


def find(shapes: Sequence[SWindowShape], name: str) -> SWindowShape:
    """The shape of a kept name among ``shapes``; the first, the reference, for a name no shape has."""
    return next((shape for shape in shapes if shape.name == name), shapes[0])


def view_values(shape: SWindowShape) -> dict[str, float]:
    """The values of a shape by the names of a placing context's fields without ``m_`` (a window's view switches)."""
    return {"window_aspect": shape.aspect, "window_height_px": float(shape.height_px)}
