"""Where a value of a placed screen comes from. A binding gets its value from the first of six sources that has one
(docs/ui/phoenix-engine.md 3.5): live values of a running game, a recording of them, values a mod's own screens are
given, the installed game's data, the baseline of many sessions, a placeholder. A check names the source of what
it judged, so a finding on a placeholder is not mistaken for one on real data.

``merge(layers)`` joins the layers into the values an engine run takes (``CContext.m_live_values``) and the source of
each; ``held_layer`` makes a layer of a game's held values; ``sample_origin`` names the source of a sample value.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import IntEnum

from ..infra.i18n import N_
from .liverecord import SHeld

TValues = dict[str, dict[tuple[int, ...], object]]  # instance GUID (or ``crc:<name CRC>``) -> property path -> value


class ESource(IntEnum):
    """The sources of a value, first to last: a lower one wins over a higher one."""

    LIVE = 0
    RECORDING = 1
    PANEL = 2
    GAME_DATA = 3
    BASELINE = 4
    PLACEHOLDER = 5


LABELS = {
    ESource.LIVE: N_("ui.source_live"),
    ESource.RECORDING: N_("ui.source_recording"),
    ESource.PANEL: N_("ui.source_panel"),
    ESource.GAME_DATA: N_("ui.source_game_data"),
    ESource.BASELINE: N_("ui.source_baseline"),
    ESource.PLACEHOLDER: N_("ui.source_placeholder"),
}


@dataclass(frozen=True)
class SLayer:
    """The values one source gives, by instance and property path."""

    source: ESource
    values: TValues


@dataclass
class SMerged:
    """The joined values and the source of each; a value no layer has is a placeholder's."""

    values: TValues = field(default_factory=dict)
    origins: dict[tuple[str, tuple[int, ...]], ESource] = field(default_factory=dict)

    def origin(self, instance: str, path: tuple[int, ...]) -> ESource:
        return self.origins.get((instance, path), ESource.PLACEHOLDER)


def merge(layers: Iterable[SLayer]) -> SMerged:
    """The layers joined: for each instance and path the value of the first source (the lowest ``ESource``) that has
    one. Layers of one source join in the order given, the later one wins."""
    out = SMerged()
    for layer in sorted(layers, key=lambda candidate: candidate.source, reverse=True):
        for instance, held in layer.values.items():
            for path, value in held.items():
                out.values.setdefault(instance, {})[path] = value
                out.origins[(instance, path)] = layer.source
    return out


def held_layer(held: SHeld) -> SLayer:
    """The values of a game's held widgets (``liverecord``) as a layer: a recording or a running game's."""
    return SLayer(ESource.RECORDING if held.recorded else ESource.LIVE, held.overrides())


def sample_origin(samples, key: str) -> ESource | None:
    """The source of the sample value at ``key`` (``viewmodels.CSamples``): a made-up one is a placeholder, one the
    installed game's data filled is game data; None for a value a file or a person gave."""
    if key in samples.m_generated:
        return ESource.PLACEHOLDER
    return ESource.GAME_DATA if key in samples.m_from_game else None


def is_judgeable(source: ESource) -> bool:
    """Whether a finding on a value of this source says something about the screen: not for a placeholder."""
    return source != ESource.PLACEHOLDER
