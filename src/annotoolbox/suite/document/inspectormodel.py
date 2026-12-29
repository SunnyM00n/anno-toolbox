"""What an inspector's rows say about how a value is edited, without Qt: the kinds of editor, ``SEditor``, and how a
number is written and read as text.

``suite.widgets.inspectorkit`` draws the editors from these and re-exports them; an app's row logic (``uiengine.inspectdata``)
builds ``SEditor`` values without importing a widget toolkit. docs/tool-suite.md, "The inspector kit".
"""

from __future__ import annotations

from dataclasses import dataclass

NUMBER, WHOLE, CHOICE, VECTOR, TEXT = "number", "whole", "choice", "vector", "text"
DECIMALS = 6  # of a number box [I]: as many as a row shows of a number
REACH = 1.0e9  # a number box takes values up to this either way [I]


@dataclass(frozen=True)
class SEditor:
    """How a row's value is edited. ``kind``: ``NUMBER``, ``WHOLE``, ``CHOICE`` (``choices``: the texts a row may
    show), ``VECTOR`` (``count`` numbers, written "x, y, z"), ``TEXT``. ``has_chooser``: a button beside the line
    that asks the app for a value (a colour, a file)."""

    kind: str = TEXT
    choices: tuple[str, ...] = ()
    count: int = 0
    has_chooser: bool = False
    low: float = -REACH
    high: float = REACH


def number_text(value: float) -> str:
    """A number as a row shows it: no trailing zeros, no exponent for the sizes an interface has."""
    return f"{value:.{DECIMALS}f}".rstrip("0").rstrip(".") if abs(value) < REACH else f"{value:g}"


def numbers_of(text: str, count: int) -> list[float]:
    """The numbers of "x, y, z" (commas or spaces), ``count`` of them: missing ones are 0, what is no number too."""
    found = []
    for part in text.replace(",", " ").split():
        try:
            found.append(float(part))
        except ValueError:
            found.append(0.0)
    return (found + [0.0] * count)[:count]
