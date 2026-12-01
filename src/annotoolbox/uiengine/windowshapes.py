"""The game windows a scene can be placed in: a shape's size in pixels and what the layout takes from it.

``SHAPES`` lists the shapes, the file's own reference first; ``apply(ctx, shape)`` sets the context's
``m_window_aspect`` and ``m_window_height_px`` (the root's stretch per axis, and what the Fixed cancel modes divide
by); ``find(name)`` gives a shape by its name. docs/ui/117/layout.md "The space" says what the window changes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SWindowShape:
    """A game window: its ratio's name and its size in pixels; 0 by 0 is the file's own reference (1920 x 1080)."""

    ratio: str
    width_px: int = 0
    height_px: int = 0

    @property
    def name(self) -> str:
        """What a setting keeps: the size, or "reference"."""
        return f"{self.width_px}x{self.height_px}" if self.height_px else REFERENCE

    @property
    def aspect(self) -> float:
        """The window's width over its height; 0 for the file's own."""
        return self.width_px / self.height_px if self.height_px else 0.0


REFERENCE = "reference"
# [I] common screen sizes of each ratio the game runs at; the capture rounds use 2560 x 1440, 2560 x 1080 and
# 1920 x 1200 (docs/ui/phoenix-engine.md section 4)
SHAPES = (
    SWindowShape("16:9"),
    SWindowShape("16:9", 1920, 1080),
    SWindowShape("16:9", 2560, 1440),
    SWindowShape("16:9", 3840, 2160),
    SWindowShape("21:9", 2560, 1080),
    SWindowShape("21:9", 3440, 1440),
    SWindowShape("32:9", 5120, 1440),
    SWindowShape("16:10", 1920, 1200),
    SWindowShape("16:10", 2560, 1600),
    SWindowShape("4:3", 1600, 1200),
)


def find(name: str) -> SWindowShape:
    """The shape of a kept name; the reference for a name no shape has."""
    return next((shape for shape in SHAPES if shape.name == name), SHAPES[0])


def apply(ctx, shape: SWindowShape) -> None:
    """Place in ``shape``: the root stretched to its ratio, the Fixed cancel modes dividing by its height."""
    ctx.m_window_aspect = shape.aspect
    ctx.m_window_height_px = float(shape.height_px)


def view_values(shape: SWindowShape) -> dict[str, float]:
    """The context's fields of a shape by their names without ``m_`` (a window's view switches)."""
    return {"window_aspect": shape.aspect, "window_height_px": float(shape.height_px)}
