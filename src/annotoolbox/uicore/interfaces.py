"""The seams of the interface engines: what text takes (metrics), what a frame is drawn through (the canvas) and what a
backend asks of the engine whose frame it draws (``SDrawing``).

The core places and draws no pixels itself. ``IMetrics`` answers how large a text is, ``ICanvas`` takes the placed draw
items (``drawlist.SFrame``), ``IPictureSource`` gives the pictures, and an engine hands the backends an ``SDrawing``
of its effects, its text layout, and where it has them its glyph curves and its 3D scene effects. The Toolbox's records
are in ``uiedit``; docs/ui/phoenix-engine.md, sections 3.2 and 3.3, and docs/ui/old-gui-engine.md section 3.6.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from .drawlist import SClip, SDrawItem, SPictureRef
from .linebreak import SLines
from .matrices import Matrix
from .picturedecode import SPicture
from .textstyle import STextStyle

# What ``layoutcontext.CContext`` holds today (``m_measure``, ``m_fonts``): the two calls of IMetrics as functions.
Measure = Callable[[str, STextStyle, float], tuple[float, float]]
Family = Callable[[str | None, str], tuple[str | None, float]]


class IMetrics(Protocol):
    """What the layout asks of the text: a text's size in its style, and the family drawing a localized font."""

    def measure(self, text: str, style: STextStyle, width_px: float) -> tuple[float, float]:
        """The size a text takes: one line, or wrapped at ``width_px`` (a wrapped text is as wide as its widest line)."""
        ...

    def family(self, font: str | None, language: str) -> tuple[str | None, float]:
        """The family that draws a localized font and its size factor; ``None``: a stand-in."""
        ...


class IPictureSource(Protocol):
    """What a drawing asks of an engine's pictures."""

    def get(self, ref: SPictureRef | None, size_px: tuple[float, float] = (0.0, 0.0)) -> SPicture | None:
        """A resolved picture decoded for the size it is drawn at, None where there is none."""
        ...

    def sample(self, slot: str, size_px: tuple[float, float] = (0.0, 0.0)) -> SPicture | None:
        """A stand-in picture for a slot the game fills at run time, None where there is none."""
        ...


class ISpan(Protocol):
    """What the overlap rule reads of one placed file: its items' range and the placings within it."""

    key: str  # the placed file
    items: tuple[int, int]  # its items in the frame: first and the one past the last
    inner: list  # the placings inside it (``ISpan``)
    trail: tuple  # the placing instances from the open file down: (instance, index) pairs


class IEffects(Protocol):
    """An engine's picture effects (an item's ``effects`` and a soft mask's values), run on the CPU. A moving effect is
    made again once per ``STEP_SECONDS``."""

    STEP_SECONDS: float

    def moving(self, effects: dict) -> bool:
        """Whether an effect of these changes with time."""
        ...

    def apply(self, rgba: Any, effects: dict, seconds: float = 0.0) -> Any:
        """A picture's rgba with the effects, in display colour."""
        ...

    def apply_linear(self, rgba: Any, effects: dict, seconds: float = 0.0) -> Any:
        """The same in linear light, as float32 straight rgba."""
        ...

    def soft_ends(self, values: dict) -> tuple[float, float]:
        """The ends of a soft mask's smooth step."""
        ...

    def soft_step(self, alpha: Any, values: dict) -> Any:
        """A soft mask's coverage of an alpha array."""
        ...


class ITextLayout(Protocol):
    """How an engine lays a text into its plane for a backend to draw."""

    def lay_out(self, text: str, style: STextStyle, width_px: float, height_px: float = 0.0) -> SLines:
        """The text broken and cut into lines."""
        ...

    def top(self, style: STextStyle, height_px: float, laid: SLines, ascent: float) -> float:
        """Where the first line's top lies in a plane of ``height_px`` by the style's vertical alignment."""
        ...

    def font(self, style: STextStyle) -> Any | None:
        """The font a Qt backend draws the style with where it has no glyph curves; None: the backend's default."""
        ...


class CNoLayout:
    """The text layout of an engine that draws its text on the painter itself (``SDrawing.painter_text``): nothing asks
    it to lay a text out."""

    def lay_out(self, text: str, style: STextStyle, width_px: float, height_px: float = 0.0) -> SLines:
        raise NotImplementedError("this engine draws its text itself")

    def top(self, style: STextStyle, height_px: float, laid: SLines, ascent: float) -> float:
        raise NotImplementedError("this engine draws its text itself")

    def font(self, style: STextStyle) -> Any | None:
        return None


class IGlyphText(Protocol):
    """Text drawn from glyph curves, for the reference backend. A run is a line's coverage: ``cover`` (h, w) 0..1 whose
    pixel (0, 0) starts at ``left``, ``top`` of the device grid."""

    def face(self, style: STextStyle) -> Any:
        """The style's glyph face, None where its font has no curves."""
        ...

    def runs(self, face: Any, style: STextStyle, laid: SLines, plane: tuple[float, float],
             scale: tuple[float, float], shift: tuple[float, float]) -> list[Any]:  # fmt: skip
        """The laid lines' runs on the grid of device pixels."""
        ...

    def dilate(self, found: Any, radius_px: float) -> Any:
        """A run grown all round: a text's outline."""
        ...


class IWorldShade(Protocol):
    """The effects that read the 3D scene behind the interface."""

    def reads_scene(self, fx: dict) -> bool:
        """Whether a widget with these effects draws from the scene."""
        ...

    def is_hidden_without_scene(self, fx: dict) -> bool:
        """Whether a widget's own colour never reaches the pixel without a scene behind."""
        ...

    def shade(self, item: SDrawItem, picture: SPicture | None, scene: Any,
              frame: tuple[float, float]) -> tuple[SDrawItem, SPicture | None]:  # fmt: skip
        """The item and picture to draw in place of a widget whose effects read the scene."""
        ...


@dataclass(frozen=True)
class SDrawing:
    """What a drawing backend asks of the engine whose frame it draws; ``glyphs`` None: text from its Qt font only,
    ``world`` None: no effects read a scene; ``painter_text`` set: the painter backend lets it draw every text item
    (the painter's transform is the item's) in place of the layout."""

    effects: IEffects
    text: ITextLayout
    glyphs: IGlyphText | None = None
    world: IWorldShade | None = None
    painter_text: Callable[[Any, SDrawItem], None] | None = (
        None  # draws a text item itself on a Qt painter (the old GUI)
    )


class IScalingPreset(Protocol):
    """One interface size of a game's option: its name, its place in the game's list, the factor now, the factor the game's
    own file gives and the mods that changed it."""

    name: str
    index: int
    factor: float
    base: float
    mods: tuple[str, ...]

    @property
    def is_changed(self) -> bool: ...


class IScalingPresets(Protocol):
    """What the editor shell asks of an engine for the game's interface sizes: the asset that holds them and the two reads.
    The shell never imports the engine; the caller that opens a game hands this in (``window.m_scaling``)."""

    ASSET: int

    def read(self, asset: Any) -> list[IScalingPreset]: ...

    def with_mods(self, asset: Any, folders: list) -> tuple[list[IScalingPreset], Any]: ...


class ICanvas(Protocol):
    """The calls a drawing backend answers; matrices map a widget's own units into the reference space."""

    def quad(self, item: SDrawItem, picture: SPicture | None) -> None: ...

    def effected(self, picture: SPicture | None, fx: dict, seconds: float = 0.0) -> SPicture | None:
        """A picture with an item's effects, in the colour space this backend draws in."""
        ...

    def text(self, item: SDrawItem) -> None: ...

    def outline(
        self, matrix: Matrix, size_px: tuple[float, float], color: tuple[int, int, int], width_px: float
    ) -> None: ...

    def layered(
        self, item: SDrawItem, masks: list[tuple[SClip, SPicture | None]], draw: Callable[[ICanvas], None]
    ) -> None: ...
