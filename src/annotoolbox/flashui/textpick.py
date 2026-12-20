"""Where the text fields stand in the preview picture: the areas a double click opens an editor over.

``uirender.CRenderer`` records one ``STextArea`` for each text field it draws (picture pixels, the unrotated box;
a turned field is recorded by the box that holds it); ``area_at`` gives the one under a point, the last drawn
(topmost) of those that hold it. Qt-free, so the pick is tested without a window.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class STextArea:
    """A drawn text field: its character id (what an edit of its text names) and its box in picture pixels."""

    char_id: int
    left: float
    top: float
    width: float
    height: float
    is_wrapping: bool = False

    def holds(self, x: float, y: float) -> bool:
        return self.left <= x < self.left + self.width and self.top <= y < self.top + self.height


def area_at(areas: list[STextArea], x: float, y: float) -> STextArea | None:
    """The topmost area holding the point, None for none."""
    return next((area for area in reversed(areas) if area.holds(x, y)), None)
