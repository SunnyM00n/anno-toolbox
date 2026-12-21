"""Where the text fields stand in the preview picture: the areas a double click opens an editor over.

``uirender.CRenderer`` records one ``STextArea`` for each text field it draws (picture pixels, the unrotated box;
a turned field is recorded by the box that holds it); ``area_at`` gives the one under a point, the last drawn
(topmost) of those that hold it. ``SStageLines`` are the game texts the renderer draws in place of the fields' own
(``gametexts.stage_lines``). Qt-free, so the pick is tested without a window.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SStageLine:
    """A game text the stage draws in an instance's text fields: its text id, the text as drawn and, where the
    text is shown as written, the places of its placeholders (start, end), which are drawn marked."""

    key: str
    text: str
    marks: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class SStageLines:
    """The game texts of a picture: by (timeline, instance name), and ``first`` for the character drawn alone
    (a selected instance, which the picture places without its name)."""

    by_instance: dict[tuple[int, str], SStageLine] = field(default_factory=dict)
    first: SStageLine | None = None


@dataclass(frozen=True)
class STextArea:
    """A drawn text field: its character id (what an edit of its text names) and its box in picture pixels.
    ``line``: the id of the game text it shows, empty where it shows the movie's own text."""

    char_id: int
    left: float
    top: float
    width: float
    height: float
    is_wrapping: bool = False
    line: str = ""

    def holds(self, x: float, y: float) -> bool:
        return self.left <= x < self.left + self.width and self.top <= y < self.top + self.height


def area_at(areas: list[STextArea], x: float, y: float) -> STextArea | None:
    """The topmost area holding the point, None for none."""
    return next((area for area in reversed(areas) if area.holds(x, y)), None)
