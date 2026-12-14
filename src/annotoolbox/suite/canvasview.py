"""What every zoomable canvas of the Toolbox does the same way: fit its content into the view, zoom about a point,
pan, and turn a point of the view into a point of the content. Plain numbers, no window.

``SView`` is a zoom with the content's corner in the view's pixels; ``fit``, ``zoom_about``, ``wheel`` and ``pan``
make the next one, ``to_content`` and ``to_view`` convert. The UI editor's preview is its first user.
docs/tool-suite.md, "The canvas view".
"""

from __future__ import annotations

from dataclasses import dataclass

ZOOM_MIN = 0.05  # a canvas shows its content between a twentieth
ZOOM_MAX = 8.0  # and eight times its size [I]
WHEEL_STEP = 1.15  # one notch of the wheel [I]
MARGIN_PX = 20.0  # round the content when it is fitted [I]
Point = tuple[float, float]


@dataclass(frozen=True)
class SView:
    """How a canvas shows its content: ``zoom`` pixels to a unit, the content's corner at (``x``, ``y``) pixels."""

    zoom: float = 1.0
    x: float = 0.0
    y: float = 0.0


def clamp(zoom: float, low: float = ZOOM_MIN, high: float = ZOOM_MAX) -> float:
    return max(low, min(high, zoom))


def fit(
    content: Point, view: Point, margin_px: float = MARGIN_PX, low: float = ZOOM_MIN, high: float = ZOOM_MAX
) -> SView:
    """The view that shows all of ``content`` (its size in units) in a view of ``view`` pixels, centred, with
    ``margin_px`` round it; never closer than ``high``."""
    width, height = max(content[0], 1.0), max(content[1], 1.0)
    zoom = clamp(min((view[0] - 2 * margin_px) / width, (view[1] - 2 * margin_px) / height), low, high)
    return SView(zoom, (view[0] - content[0] * zoom) / 2, (view[1] - content[1] * zoom) / 2)


def to_content(view: SView, point: Point) -> Point:
    """A pixel of the view as a point of the content."""
    return (point[0] - view.x) / view.zoom, (point[1] - view.y) / view.zoom


def to_view(view: SView, point: Point) -> Point:
    """A point of the content as a pixel of the view."""
    return view.x + point[0] * view.zoom, view.y + point[1] * view.zoom


def zoom_about(view: SView, at: Point, zoom: float, low: float = ZOOM_MIN, high: float = ZOOM_MAX) -> SView:
    """The view at ``zoom`` with the content under the pixel ``at`` staying under it."""
    held = to_content(view, at)
    zoom = clamp(zoom, low, high)
    return SView(zoom, at[0] - held[0] * zoom, at[1] - held[1] * zoom)


def wheel(view: SView, at: Point, is_in: bool, low: float = ZOOM_MIN, high: float = ZOOM_MAX) -> SView:
    """One notch of the wheel at the pixel ``at``: closer (``is_in``) or further."""
    return zoom_about(view, at, view.zoom * (WHEEL_STEP if is_in else 1 / WHEEL_STEP), low, high)


def pan(view: SView, delta: Point) -> SView:
    """The view moved by ``delta`` pixels."""
    return SView(view.zoom, view.x + delta[0], view.y + delta[1])
