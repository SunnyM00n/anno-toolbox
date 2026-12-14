"""Blocks of 117's ambient and engine settings files, whose values close with the shorthand ``</>``.

``block`` is the text inside the first ``<name>``, ``block_number`` and ``block_vector`` read the number or the x, y, z of
one. No Qt: the sky, sea and cloud readers of the renderer and the island builder's flood lake share them.
"""

from __future__ import annotations

import re

_TAG = re.compile(r"<(/?)(\w*)>")


def block(text: str, name: str) -> str:
    """The text inside the first ``<name>`` of an ambient file (whose values close with ``</>``), "" without one."""
    match = re.search(rf"<{name}>", text)
    if match is None:
        return ""
    depth, i = 1, match.end()
    while depth and (tag := _TAG.search(text, i)) is not None:
        depth += -1 if tag.group(1) else 1
        i = tag.end()
        if depth == 0:
            return text[match.end() : tag.start()]
    return ""


def block_number(text: str, name: str, default: float = 0.0) -> float:
    """The number inside the first ``<name>`` of an ambient text (``block``), ``default`` without one."""
    found = block(text, name).strip()
    return float(found) if found else default


def block_vector(
    text: str, name: str, default: tuple[float, float, float] = (0.0, 0.0, 0.0)
) -> tuple[float, float, float]:
    """The ``x``, ``y``, ``z`` inside the first ``<name>`` of an ambient text, ``default`` for what it lacks."""
    found = block(text, name)
    if not found:
        return default
    return (
        block_number(found, "x", default[0]),
        block_number(found, "y", default[1]),
        block_number(found, "z", default[2]),
    )
