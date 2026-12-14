"""What moves on a placed dialog of 2070's interface: the running effects and sequences of each widget, and their
values written into the widget tree for one moment.

Start at ``CMotion``: ``play`` an effect or ``play_sequence`` a part of one, then ``apply`` the values of a moment to
the tree (``placed.frame_of`` then draws it) and ``restore`` it. No layout pass runs again: a moved widget takes its
subtree along, a resized one keeps its children where they were [I] (docs/ui/old-gui-engine.md §1.7).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from ..sources.assetdb import decimal
from . import effects2070, sequences2070
from .cards2070 import SCardLook
from .curves2070 import ease
from .gui2070 import SSequence
from .placing import SNode

# a sequence's property -> ours; the 3D tilt of an effect panel (``tilt2070``) is written as its ``XROT`` ... properties
SEQUENCE_PROPERTIES = {"ScaleX": "scale_x", "ScaleY": "scale_y", "Alpha": "alpha", "Left": "left", "Top": "top",
                       "RGBColor": "rgb", "ColorOperation": "operation", "XRot": "x_rotation", "YRot": "y_rotation",
                       "ZRot": "z_rotation", "XRotCenter": "x_pivot", "YRotCenter": "y_pivot",
                       "ZValue": "z_value"}  # fmt: skip
TILTS = {"x_rotation": "XROT", "y_rotation": "YROT", "z_rotation": "ZROT", "x_pivot": "XROTCENTER",
         "y_pivot": "YROTCENTER", "z_value": "ZVALUE"}  # fmt: skip
PROPS = {"scale_x": "SCALEX", "scale_y": "SCALEY", "alpha": "ALPHA", "rotation": "ROTATION", **TILTS}
NO_OFFSET = {"rotation", *TILTS}  # the properties whose designed value is 0 where the widget sets none (the rest: 1)
TOUCHED = (*PROPS.values(), "COLOR", "COLOROPERATION", "RGBCOLOR")


@dataclass
class _SRun:
    """One step of an effect on the clock; ``first`` is taken when it starts."""

    step: effects2070.SStep
    since_ms: float
    first: dict | None = None


@dataclass
class _SPlaying:
    """A sequence's part running on a widget; ``base`` the values it started from (offset keys count from them)."""

    sequence: SSequence
    part: sequences2070.SPart
    since_ms: float
    base: dict


@dataclass
class _SBase:
    """A widget as designed, kept before the first change."""

    rect: tuple
    is_visible: bool
    props: dict


class CMotion:
    """The moving values of one tree: held ones (an effect's end stays), running effects and one sequence per widget."""

    def __init__(self) -> None:
        self.m_held: dict[SNode, dict] = {}
        self._m_runs: dict[SNode, list[_SRun]] = {}
        self._m_sequences: dict[SNode, _SPlaying] = {}
        self._m_bases: dict[SNode, _SBase] = {}

    # a widget's values

    def base_of(self, node: SNode) -> _SBase:
        """The widget as designed (kept from the first time it is asked)."""
        if node not in self._m_bases:
            kept = {key: node.props.get(key) for key in TOUCHED}
            self._m_bases[node] = _SBase(node.rect, node.is_visible, kept)
        return self._m_bases[node]

    def _designed(self, node: SNode, name: str):
        base = self.base_of(node)
        if name in PROPS:
            return decimal(base.props.get(PROPS[name]), 0.0 if name in NO_OFFSET else 1.0)
        if name in ("left", "top"):
            return node.local[0 if name == "left" else 1]
        if name in ("width", "height"):
            return base.rect[2 if name == "width" else 3]
        if name == "visible":
            return base.is_visible
        return (0.0, 0.0, 0.0) if name == "rgb" else None

    def value(self, node: SNode, name: str, now_ms: float):
        """A property of a widget at a moment: the running sequence's, else the effects', else what was held."""
        return self.values(node, now_ms).get(name, self._designed(node, name))

    def values(self, node: SNode, now_ms: float) -> dict:
        """Every changed property of a widget at a moment; finished effects settle into the held values."""
        held = self.m_held.setdefault(node, {})
        out = dict(held)
        running = []
        for run in self._m_runs.get(node, []):
            step, elapsed = run.step, (now_ms - run.since_ms) / 1000.0 - run.step.start
            if elapsed < 0:
                running.append(run)
                continue
            if run.first is None:
                run.first = {name: held.get(name, self._designed(node, name)) for name in step.values}
            length = step.end - step.start
            finished = not step.is_loop and elapsed >= length
            for name, target in step.values.items():
                found = _between(run.first[name], target, step, elapsed)
                out[name] = found
                if finished:
                    held[name] = found
            if not finished:
                running.append(run)
        self._m_runs[node] = running
        playing = self._m_sequences.get(node)
        if playing is not None:
            self._sequence_values(node, playing, now_ms, out)
        return out

    def _sequence_values(self, node: SNode, playing: _SPlaying, now_ms: float, out: dict) -> None:
        sequence, part = playing.sequence, playing.part
        length = max(1e-6, part.end - part.start)
        done = (now_ms - playing.since_ms) / max(1, sequence.duration_ms)
        time = part.start + (done % length if part.is_looping else min(done, length))
        found = {}
        for name in sequences2070.properties(sequence):
            ours = SEQUENCE_PROPERTIES.get(name)
            if ours is None:
                continue
            value = sequences2070.value_at(sequence, name, time, playing.base.get(ours, 0.0))
            if value is not None:
                found[ours] = value
        out.update(found)
        if not part.is_looping and done >= length:  # [I] the part's last values stay
            self.m_held[node].update(found)
            del self._m_sequences[node]

    # starting and stopping

    def play(self, node: SNode, effect: effects2070.Effect, now_ms: float) -> None:
        """Start an effect on a widget from what it shows now. [I] It replaces what runs on the same properties."""
        steps, _ = effects2070.timeline(effect)
        names = {name for step in steps for name in step.values}
        self._settle(node, now_ms, names)
        runs = self._m_runs.setdefault(node, [])
        runs += [_SRun(step, now_ms) for step in steps]

    def play_sequence(self, node: SNode, sequence: SSequence, event: str, now_ms: float) -> bool:
        """Start what ``event`` plays of a sequence; False when the sequence has no marker for it."""
        part = sequences2070.part_of(sequence, event)
        if part is None:
            return False
        animated = [SEQUENCE_PROPERTIES[name] for name in sequences2070.properties(sequence) if name in SEQUENCE_PROPERTIES]  # fmt: skip
        self._settle(node, now_ms, set(animated))
        base = {name: self.value(node, name, now_ms) for name in animated}
        self._m_sequences[node] = _SPlaying(sequence, part, now_ms, base)
        return True

    def stop(self, node: SNode, now_ms: float) -> None:
        """``StopAllFx``: what runs ends where it is."""
        self._settle(node, now_ms, None)

    def _settle(self, node: SNode, now_ms: float, names: set[str] | None) -> None:
        """Hold the current values and drop the effects on ``names`` (None: all) and the sequence."""
        current = self.values(node, now_ms)
        held = self.m_held[node]
        kept = []
        for run in self._m_runs.get(node, []):
            if names is not None and not names & set(run.step.values):
                kept.append(run)
                continue
            held.update({name: current[name] for name in run.step.values if name in current})
        self._m_runs[node] = kept
        playing = self._m_sequences.pop(node, None)
        if playing is not None:
            held.update({name: current[name] for name in playing.base if name in current})

    def is_busy(self) -> bool:
        """Whether anything still runs (as of the last values read)."""
        return bool(self._m_sequences) or any(self._m_runs.values())

    # the tree

    def apply(
        self,
        now_ms: float,
        cards: dict[SNode, SCardLook] | None = None,
        shifts: dict[SNode, tuple[float, float]] | None = None,
    ) -> None:
        """Write the values of a moment into the widgets: from the design, then every change; ``cards`` are the looks
        of cards in a transition, ``shifts`` the widgets (with their subtrees) a scroll box moves."""
        for node in list(self._m_bases):
            self._reset(node)
        moves: list[tuple[SNode, float, float]] = []
        for node in list({**self.m_held, **self._m_runs, **self._m_sequences}):
            found = self.values(node, now_ms)
            if not found:
                continue
            self.base_of(node)
            _write(node, found)
            move_x = found["left"] - node.local[0] if "left" in found else 0.0
            move_y = found["top"] - node.local[1] if "top" in found else 0.0
            moves.append((node, move_x, move_y))
        for node, look in (cards or {}).items():
            self.base_of(node)
            node.is_visible = look.is_visible
            if look.alpha != 1.0:
                node.props["ALPHA"] = str(decimal(node.props.get("ALPHA"), 1.0) * look.alpha)
            if look.scale != (1.0, 1.0):
                for name, factor in zip(("SCALEX", "SCALEY"), look.scale, strict=True):
                    node.props[name] = str(decimal(node.props.get(name), 1.0) * factor)
                node.props["SCALECENTER"] = "1"
            if look.tilt != (0.0, 0.0):
                for key, angle in zip(("XROT", "YROT"), look.tilt, strict=True):
                    node.props[key] = str(decimal(node.props.get(key), 0.0) + angle)  # on the card's own tilt
            moves.append((node, look.offset[0], look.offset[1]))
        moves += [(node, *shift) for node, shift in (shifts or {}).items()]
        self._move(moves)

    def _move(self, moves: Iterable[tuple[SNode, float, float]]) -> None:
        for node, move_x, move_y in moves:
            if not move_x and not move_y:
                continue
            for below in node.walk():
                self.base_of(below)
                x, y, width, height = below.rect
                below.rect = (x + move_x, y + move_y, width, height)
                if below.icon_rect is not None:
                    x, y, width, height = below.icon_rect
                    below.icon_rect = (x + move_x, y + move_y, width, height)

    def _reset(self, node: SNode) -> None:
        base = self._m_bases[node]
        if node.icon_rect is not None:
            x, y, width, height = node.icon_rect
            node.icon_rect = (x + base.rect[0] - node.rect[0], y + base.rect[1] - node.rect[1], width, height)
        node.rect, node.is_visible = base.rect, base.is_visible
        for key, value in base.props.items():
            if value is None:
                node.props.pop(key, None)
            else:
                node.props[key] = value

    def restore(self) -> None:
        """The tree as designed again, and nothing running."""
        for node in self._m_bases:
            self._reset(node)
        self.m_held.clear()
        self._m_runs.clear()
        self._m_sequences.clear()
        self._m_bases.clear()


def _between(first, target, step: effects2070.SStep, elapsed: float):
    """A property ``elapsed`` seconds into a step; a number moves on the curve, anything else is set at the end."""
    length = step.end - step.start
    if not isinstance(target, float) or not isinstance(first, (int, float)) or isinstance(target, bool):
        return target if elapsed >= length else (first if length > 0 else target)
    if length <= 0:
        return target
    if step.is_loop:  # [I] a loop adds its change again each time
        return first + target * (elapsed // length + ease(step.curve, (elapsed % length) / length))
    return first + (target - first) * ease(step.curve, elapsed / length)


def _write(node: SNode, found: dict) -> None:
    """The properties a painter reads, from a widget's changed values."""
    for name, key in PROPS.items():
        if name in found:
            node.props[key] = str(found[name])
    if "visible" in found:
        node.is_visible = bool(found["visible"])
    if "width" in found or "height" in found:
        x, y, width, height = node.rect
        node.rect = (x, y, found.get("width", width), found.get("height", height))
    if "tint" in found:
        node.props["COLOROPERATION"], node.props["COLOR"] = "3", found["tint"]
    if "rgb" in found:
        red, green, blue = (round(max(0.0, min(1.0, channel)) * 255) for channel in found["rgb"])
        argb = red << 16 | green << 8 | blue
        node.props["RGBCOLOR"] = str(argb | 0xFF000000) if argb else "0"
    if "operation" in found:
        node.props["COLOROPERATION"] = str(int(found["operation"]))
