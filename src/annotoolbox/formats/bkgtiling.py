"""How a nine-slice background selects its state and shares a row of tiles (docs/ui/old-gui-engine.md §1.5).

``named`` and ``rest_state`` select a state of a background by name or at rest; ``share_out`` is the one tiling rule of a
row or column. The old interface's draw items and the panel pictures both use it.
"""

from __future__ import annotations

from collections.abc import Mapping

REST = ("Normal", "EmptyLayout", "FR_Background", "PB_Background", "DZ_Background")  # shown before any state change


def named[T](looks: Mapping[str, T], name: str) -> T | None:
    """The state `name` of a background's states, whatever its case."""
    wanted = name.lower()
    return next((look for key, look in looks.items() if key.lower() == wanted), None)


def rest_state[T](looks: Mapping[str, T]) -> T | None:
    """The state a background shows before any state change: the first of `REST` it has, else its first."""
    for name in REST:
        found = named(looks, name)
        if found is not None:
            return found
    return next(iter(looks.values()), None)


def share_out(sizes: list, is_flexible: list[bool], total: float, is_whole: bool = False) -> list:
    """One row's or column's lengths: the fixed parts keep theirs, the flexible ones share what is left equally (whole
    pixels with ``is_whole``: the first ones take the remainder). The one tiling rule of the 2070 backgrounds."""
    count = sum(is_flexible)
    if not count:
        return list(sizes)
    left = max(0, total - sum(size for size, flexible in zip(sizes, is_flexible, strict=True) if not flexible))
    shares = iter(
        [left // count + (1 if i < left % count else 0) for i in range(count)] if is_whole else [left / count] * count
    )
    return [next(shares) if flexible else size for size, flexible in zip(sizes, is_flexible, strict=True)]
