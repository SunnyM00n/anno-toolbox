"""The engine's picture of a scene held against the game's screenshot of it, element by element, with the tolerances
of the plan: an element passes when its edges stand where the game's do and its mean colour is the game's.

``compare(ours, game, cover, boxes)`` judges each element's box and gives an ``SPixelReport``; ``report_text`` and
``difference(ours, game, report)`` are what a person reads beside it. The measure is structural because the
screenshots are JPEG files. Only the pixels the engine's UI covers fully are judged: the rest shows the world behind
the interface. docs/ui/phoenix-engine.md section 4 "Pixels" is the rule.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import tolerances

PixelBounds = tuple[int, int, int, int]  # ``matrices.Bounds`` in whole screen pixels, the end excluded
PASS, FAIL, SKIPPED = (90, 220, 110), (240, 70, 60), (140, 140, 150)
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def grow(values: np.ndarray, radius_px: float) -> np.ndarray:
    """The largest value within a disc of ``radius_px`` round each pixel of ``values`` ``(h, w)``, the same size (a
    pixel past the edge counts as 0 or False)."""
    out = values.copy()
    height, width = values.shape
    reach = math.ceil(max(radius_px, 0.0))
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            if 0 < dx * dx + dy * dy <= radius_px * radius_px:
                target = out[max(dy, 0) : height + min(dy, 0), max(dx, 0) : width + min(dx, 0)]
                source = values[max(-dy, 0) : height + min(-dy, 0), max(-dx, 0) : width + min(-dx, 0)]
                np.maximum(target, source, out=target)
    return out


@dataclass(frozen=True)
class STolerances:
    """Section 4's measures (the first three) and the choices this measure needs beside them, all [I]."""

    edge_px: float = 2.0  # an edge stands at the same place within this many screen pixels
    scene_share: float = tolerances.SCENE_SHARE  # the share of compared elements that pass for the scene to pass
    color: float = 4.0  # an element's mean colour within this of 255 per channel
    edge_share: float = 0.9  # [I] the share of an element's edge pixels that must have a partner within edge_px
    edge_level: float = 0.08  # [I] a luma step of 8 % across 3 pixels is an edge: above JPEG noise
    opaque: float = 0.99  # [I] the engine's UI alpha from which a pixel shows no world
    min_pixels: int = 16  # [I] an element with fewer judged pixels is not compared
    min_edges: int = 8  # [I] an element with fewer edge pixels in both pictures is judged on its colour


@dataclass(frozen=True)
class SCompareBox:
    """An element to compare: its name, the scene it belongs to and its box on the screen."""

    name: str
    scene: str
    rect: PixelBounds


@dataclass(frozen=True)
class SElementResult:
    box: SCompareBox
    pixels: int  # the judged pixels: fully covered by the engine's UI, inside the box
    color_delta: float  # the largest difference of the mean colour over the channels, of 255
    edge_share: float  # the matched share of edge pixels (1 where neither picture has enough edges)
    is_passed: bool
    is_compared: bool  # False: too few judged pixels (the world behind, a transparent element)


@dataclass
class SPixelReport:
    window: tuple[int, int]
    tolerances: STolerances
    elements: list[SElementResult] = field(default_factory=list)

    @property
    def compared(self) -> list[SElementResult]:
        return [result for result in self.elements if result.is_compared]

    @property
    def share(self) -> float:
        compared = self.compared
        return sum(result.is_passed for result in compared) / len(compared) if compared else 0.0

    @property
    def passed(self) -> bool:
        return bool(self.compared) and self.share >= self.tolerances.scene_share


def edges(rgb: np.ndarray, level: float) -> np.ndarray:
    """Where the luma of an 8-bit rgb picture steps by more than ``level`` (a Sobel magnitude over 3 x 3 pixels)."""
    luma = np.pad((rgb[..., :3].astype(np.float32) / 255.0) @ LUMA, 1, mode="edge")
    across = (luma[:-2, 2:] + 2 * luma[1:-1, 2:] + luma[2:, 2:]) - (
        luma[:-2, :-2] + 2 * luma[1:-1, :-2] + luma[2:, :-2]
    )
    down = (luma[2:, :-2] + 2 * luma[2:, 1:-1] + luma[2:, 2:]) - (luma[:-2, :-2] + 2 * luma[:-2, 1:-1] + luma[:-2, 2:])
    return np.hypot(across, down) / 4.0 > level


def _clipped(rect: PixelBounds, window: tuple[int, int]) -> PixelBounds:
    x0, y0, x1, y1 = rect
    return max(0, x0), max(0, y0), min(window[0], x1), min(window[1], y1)


def _matched(first: np.ndarray, near_second: np.ndarray, judged: np.ndarray) -> float:
    count = int((first & judged).sum())
    return float((first & near_second & judged).sum()) / count if count else 1.0


def _element(box: SCompareBox, pictures: tuple, judged_all: np.ndarray, tolerances: STolerances) -> SElementResult:
    ours, game, ours_edges, game_edges, near_ours, near_game = pictures
    x0, y0, x1, y1 = _clipped(box.rect, (ours.shape[1], ours.shape[0]))
    judged = np.zeros_like(judged_all)
    if x1 > x0 and y1 > y0:
        judged[y0:y1, x0:x1] = judged_all[y0:y1, x0:x1]
    pixels = int(judged.sum())
    if pixels < tolerances.min_pixels:
        return SElementResult(box, pixels, 0.0, 1.0, False, False)
    delta = np.abs(ours[judged].astype(np.float32).mean(axis=0) - game[judged].astype(np.float32).mean(axis=0))
    color_delta = float(delta.max())
    if (
        int((ours_edges & judged).sum()) < tolerances.min_edges
        and int((game_edges & judged).sum()) < tolerances.min_edges
    ):
        share = 1.0
    else:
        share = min(_matched(ours_edges, near_game, judged), _matched(game_edges, near_ours, judged))
    passed = color_delta <= tolerances.color and share >= tolerances.edge_share
    return SElementResult(box, pixels, color_delta, share, passed, True)


def compare(
    ours: np.ndarray,
    game: np.ndarray,
    cover: np.ndarray,
    boxes: list[SCompareBox],
    tolerances: STolerances | None = None,
) -> SPixelReport:
    """Each box judged on the pixels the engine's UI covers fully (``cover``, its alpha, at least ``opaque``), one
    pixel in from where it stops covering; ``ours`` and ``game`` are 8-bit rgb pictures of the same size."""
    tolerances = tolerances or STolerances()
    if ours.shape[:2] != game.shape[:2] or cover.shape != ours.shape[:2]:
        raise ValueError(f"the pictures differ in size: {ours.shape[:2]}, {game.shape[:2]}, {cover.shape}")
    judged_all = ~grow(cover < tolerances.opaque, 1.0)
    ours_edges, game_edges = edges(ours, tolerances.edge_level), edges(game, tolerances.edge_level)
    pictures = (
        ours,
        game,
        ours_edges,
        game_edges,
        grow(ours_edges, tolerances.edge_px),
        grow(game_edges, tolerances.edge_px),
    )
    report = SPixelReport((ours.shape[1], ours.shape[0]), tolerances)
    report.elements = [_element(box, pictures, judged_all, tolerances) for box in boxes]
    return report


def _frame(picture: np.ndarray, rect: PixelBounds, color: tuple[int, int, int]) -> None:
    x0, y0, x1, y1 = _clipped(rect, (picture.shape[1], picture.shape[0]))
    if x1 <= x0 or y1 <= y0:
        return
    picture[y0, x0:x1] = picture[y1 - 1, x0:x1] = color
    picture[y0:y1, x0] = picture[y0:y1, x1 - 1] = color


def difference(ours: np.ndarray, game: np.ndarray, report: SPixelReport, gain: float = 4.0) -> np.ndarray:
    """The difference picture: each pixel's difference ``gain`` times brighter, each box framed green where it passed,
    red where it failed and grey where it was not compared (failed boxes drawn last, on top)."""
    out = np.clip(np.abs(ours.astype(np.float32) - game.astype(np.float32)) * gain, 0, 255).astype(np.uint8)
    for result in sorted(report.elements, key=lambda result: (result.is_compared, not result.is_passed)):
        _frame(out, result.box.rect, (PASS if result.is_passed else FAIL) if result.is_compared else SKIPPED)
    return out


def report_text(report: SPixelReport, title: str = "") -> str:
    """The report a person reads: the verdict, the counts and every failed element, the worst colour first."""
    compared = report.compared
    lines = [
        f"{title}{' ' if title else ''}at {report.window[0]} x {report.window[1]}: "
        f"{'PASS' if report.passed else 'FAIL'}, {sum(r.is_passed for r in compared)} of {len(compared)} compared "
        f"elements pass ({report.share:.1%}, needed {report.tolerances.scene_share:.0%}); "
        f"{len(report.elements) - len(compared)} not compared (the world behind, or not opaque)",
        f"an element passes with its mean colour within {report.tolerances.color:g} of 255 and "
        f"{report.tolerances.edge_share:.0%} of its edges within {report.tolerances.edge_px:g} px of the game's",
    ]
    failed = sorted((r for r in compared if not r.is_passed), key=lambda r: (-r.color_delta, r.edge_share))
    lines += [
        f"  {r.box.scene}/{r.box.name}  {r.box.rect}  colour {r.color_delta:.1f}  edges {r.edge_share:.0%}"
        for r in failed
    ]
    return "\n".join(lines) + "\n"
