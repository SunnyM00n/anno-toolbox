"""The values of a placed screen joined from several sources, each value knowing where it came from.

``merge(layers, fallback)`` is the entry: layers of an engine's own ``IntEnum`` of sources (a lower one wins) join into
``SMerged``; ``fallback`` is the source of a value no layer has, which a check does not judge. docs/ui/phoenix-engine.md
section 3.5 is the rule.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any

Values = Mapping[Any, Mapping[Any, object]]  # instance key -> property path -> value (each engine's own keys)


@dataclass(frozen=True)
class SLayer:
    """The values one source gives, by instance and property path."""

    source: IntEnum
    values: Values


@dataclass
class SMerged:
    """The joined values and the source of each; a value no layer has is the fallback's."""

    fallback: IntEnum
    values: dict[Any, dict[Any, object]] = field(default_factory=dict)
    origins: dict[tuple[Hashable, Hashable], IntEnum] = field(default_factory=dict)

    def origin(self, instance: Hashable, path: Hashable) -> IntEnum:
        return self.origins.get((instance, path), self.fallback)


def merge(layers: Iterable[SLayer], fallback: IntEnum) -> SMerged:
    """The layers joined: for each instance and path the value of the first source (the lowest rank) that has one.
    Layers of one source join in the order given, the later one wins."""
    out = SMerged(fallback)
    for layer in sorted(layers, key=lambda candidate: candidate.source, reverse=True):
        for instance, held in layer.values.items():
            for path, value in held.items():
                out.values.setdefault(instance, {})[path] = value
                out.origins[(instance, path)] = layer.source
    return out


def is_judgeable(source: IntEnum, fallback: IntEnum) -> bool:
    """Whether a finding on a value of this source says something about the screen: not for the fallback's."""
    return source != fallback
