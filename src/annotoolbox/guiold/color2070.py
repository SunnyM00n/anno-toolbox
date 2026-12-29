"""2070's interface colour rule: the pixel methods of its interface shader as reference functions over numpy arrays,
and the colour a widget and its background state give them.

Start at ``paint_of`` (a widget's properties and a state's tint to a paint) and ``shade`` (a paint on texels);
``blend_over`` is the blend into the target. The rules are in docs/ui/old-gui-engine.md §1.5.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

import numpy as np

from ..sources.assetdb import decimal

ALPHA_REFERENCE = 1.0 / 255.0  # a pixel below this alpha is dropped
IDENTITY_HSV = (0.0, 1.0, 1.0)
OPERATIONS = ("0", "1", "2", "3")
# the weight of each channel in a texel's grey: the interface shader writes two, one per method (old-gui-engine §1.5)
COLORIZE_GREY_WEIGHT = 0.33  # colourise (operation 1)
HSV_GREY_WEIGHT = 0.333  # the grey the HSV method's saturation lerps with
ColorReader = Callable[[object], "tuple[int, int, int] | None"]  # ``files.COldGui.color``


class EShader(Enum):
    """The pixel method a quad is drawn with."""

    ICON = "texture x colour"
    COLORISE = "grey of the texture x colour"
    ADD = "texture + colour"  # [I] that operation 2's constant is the one every method adds
    HSV = "texture shifted in HSV"


@dataclass(frozen=True)
class SPaint:
    """How a quad's texels become its colour: the method, its colour (RGB fractions, or for ``HSV`` hue in degrees,
    saturation and value as fractions) and the alpha it is multiplied by."""

    shader: EShader = EShader.ICON
    color: tuple[float, float, float] = (1.0, 1.0, 1.0)
    alpha: float = 1.0

    @property
    def is_plain(self) -> bool:
        """Whether the texels pass through unchanged."""
        neutral = {EShader.ICON: (1.0, 1.0, 1.0), EShader.ADD: (0.0, 0.0, 0.0), EShader.HSV: IDENTITY_HSV}
        return self.alpha == 1.0 and neutral.get(self.shader) == self.color


def hsv_parts(value: object) -> tuple[float, float, float]:
    """``HSV;h;s;v`` (degrees, percent) as hue in degrees and fractions; anything else leaves a picture as it is."""
    text = str(value or "").strip()
    if not text.startswith("HSV;"):
        return IDENTITY_HSV
    parts = [decimal(part, -1.0) for part in text[4:].split(";")]
    if len(parts) != 3 or min(parts) < 0:
        return IDENTITY_HSV
    return parts[0], parts[1] / 100.0, parts[2] / 100.0


def paint_of(
    color: ColorReader, props: dict, state_tint: tuple[float, ...] | None = None, alpha: float = 1.0
) -> SPaint:
    """The paint of a widget's background or icon: ``COLOROPERATION`` 0 multiplies by ``RGBCOLOR``, 1 colourises with
    it, 2 adds it, 3 shifts in HSV by ``COLOR``. ``state_tint`` is the state's ``m_Color`` / ``m_IconColor`` (HSVA):
    its hue is added and its saturation and value multiplied by the widget's."""
    operation = str(props.get("COLOROPERATION") or "0").strip()
    operation = operation if operation in OPERATIONS else "0"
    hue, saturation, value, state_alpha = tuple(state_tint or (*IDENTITY_HSV, 1.0))[:4]
    alpha *= state_alpha
    if operation == "3" or (hue, saturation, value) != IDENTITY_HSV:
        # [I] for operations 0 to 2 with a tinted state: only the HSV method can express the state's tint
        own = hsv_parts(props.get("COLOR")) if operation == "3" else IDENTITY_HSV
        return SPaint(EShader.HSV, ((hue + own[0]) % 360.0, saturation * own[1], value * own[2]), alpha)
    shader = {"0": EShader.ICON, "1": EShader.COLORISE, "2": EShader.ADD}[operation]
    written = str(props.get("RGBCOLOR") or "").strip()
    if written == "0":
        rgb = (0, 0, 0)  # black here, where a text colour of 0 means "none"
    else:
        rgb = color(written) if written else None
    if rgb is None:
        return SPaint(EShader.ICON, alpha=alpha)
    return SPaint(shader, (rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0), alpha)


def alpha_byte(value: object, default: float = 1.0) -> float:
    """A stored ``ALPHA`` as the game keeps it: one byte, the low 8 bits of int(``ALPHA`` x 255), as a fraction. A value
    above 1 wraps (6 gives 250 / 255) and is never clamped or brightened (docs/ui/old-gui-engine.md). Every writer
    that reads an ``ALPHA`` goes through this."""
    number = decimal(value, default)
    try:
        return (int(number * 255.0) & 0xFF) / 255.0
    except (ValueError, OverflowError):  # nan, inf
        return default


def literal_color(value: object) -> tuple[int, int, int] | None:
    """A colour written as a number (``0xRRGGBB`` or ARGB) or ``HSV;h;s;v``; None for none, 0 and a known colour's name
    (which needs the install: ``files.COldGui.color``)."""
    from .files import hsv_rgb
    from .gui2070 import argb_rgb, parse_color

    parsed = parse_color(str(value).strip()) if value not in (None, "") else None
    if isinstance(parsed, int):
        return argb_rgb(parsed) if parsed else None
    if isinstance(parsed, tuple):
        hue, saturation, brightness = (list(parsed[1]) + [100.0, 100.0])[:3]
        return tuple(min(255, round(c * 255)) for c in hsv_rgb(hue, saturation / 100, brightness / 100))  # type: ignore[return-value]
    return None


def spec_paint(color: ColorReader | None, props: dict) -> SPaint | None:
    """The paint a widget's own ``COLOROPERATION``, ``RGBCOLOR`` and ``COLOR`` give its picture, None where the picture
    stays as it is. ``color``: the install's reader (``files.COldGui.color``), else only literal colours read. The alpha
    is not in it (``alpha_byte`` is the picture's alpha)."""
    paint = paint_of(color or literal_color, props)
    return None if paint.is_plain else paint


def painted_color(rgba: tuple[int, int, int, int], paint: SPaint) -> tuple[int, int, int, int]:
    """One straight RGBA colour (0 to 255) through ``paint``: what a flat piece's tint is once the operation is in it."""
    texel = np.array([[[channel / 255.0 for channel in rgba]]])
    shaded = np.round(shade(texel, paint) * 255.0)[0, 0]
    return int(shaded[0]), int(shaded[1]), int(shaded[2]), int(shaded[3])


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    """The shader's own conversion (hue, saturation, value as fractions) of an ``(..., 3)`` array."""
    low, high = rgb.min(axis=-1), rgb.max(axis=-1)
    delta = high - low
    safe_delta = np.where(delta == 0, 1.0, delta)
    safe_high = np.where(high == 0, 1.0, high)
    parts = ((high[..., None] - rgb) / 6.0 + safe_delta[..., None] / 2.0) / safe_delta[..., None]
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue = np.select(
        [red == high, green == high, blue == high],
        [parts[..., 2] - parts[..., 1], 1 / 3 + parts[..., 0] - parts[..., 2], 2 / 3 + parts[..., 1] - parts[..., 0]],
    )
    hue = np.where(hue < 0, hue + 1.0, hue)
    hue = np.where(hue > 1, hue - 1.0, hue)
    grey = delta == 0
    return np.stack([np.where(grey, 0.0, hue), np.where(grey, 0.0, delta / safe_high), high], axis=-1)


def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    """The shader's conversion back; value is not limited to 1."""
    hue, saturation, value = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    scaled = hue * 6.0
    sector = np.floor(scaled)
    part = scaled - sector
    low = value * (1.0 - saturation)
    falling = value * (1.0 - saturation * part)
    rising = value * (1.0 - saturation * (1.0 - part))
    cases = [sector == index for index in range(5)]
    red = np.select(cases, [value, falling, low, low, rising], value)
    green = np.select(cases, [rising, value, value, falling, low], low)
    blue = np.select(cases, [low, low, rising, value, value], falling)
    out = np.stack([red, green, blue], axis=-1)
    return np.where((saturation == 0)[..., None], value[..., None], out)


def _shift_hsv(rgb: np.ndarray, color: tuple[float, float, float]) -> np.ndarray:
    """``ColorizeHSV``: desaturate or oversaturate towards the grey, add the hue, scale the value to 1 and brighten by
    what passes 1."""
    hue, saturation, value = color
    grey = (rgb * HSV_GREY_WEIGHT).sum(axis=-1, keepdims=True)
    hsv = rgb_to_hsv(grey + (rgb - grey) * saturation)
    turned = np.mod(hsv[..., 0] + hue / 360.0, 1.0)
    scaled = hsv[..., 2] * min(max(value, 0.0), 1.0) + max(0.0, value - 1.0)
    return hsv_to_rgb(np.stack([turned, hsv[..., 1], scaled], axis=-1))


def shade(texels: np.ndarray, paint: SPaint) -> np.ndarray:
    """Straight-alpha RGBA texels (``(..., 4)``, 0 to 1) as the shader writes them, limited to 0..1 by the target."""
    rgb, alpha = texels[..., :3].astype(np.float64), texels[..., 3].astype(np.float64)
    color = np.array(paint.color)
    if paint.shader is EShader.COLORISE:
        out = (rgb * COLORIZE_GREY_WEIGHT).sum(axis=-1, keepdims=True) * color
    elif paint.shader is EShader.HSV:
        out = _shift_hsv(rgb, paint.color)
    elif paint.shader is EShader.ADD:
        out = rgb + color
    else:
        out = rgb * color
    alpha = alpha * paint.alpha
    alpha = np.where(alpha < ALPHA_REFERENCE, 0.0, alpha)
    return np.clip(np.concatenate([out, alpha[..., None]], axis=-1), 0.0, 1.0)


def blend_over(target: np.ndarray, source: np.ndarray) -> np.ndarray:
    """A shaded quad into the target's RGB: straight alpha in display colour (no gamma conversion)."""
    alpha = source[..., 3:4]
    return source[..., :3] * alpha + target[..., :3] * (1.0 - alpha)
