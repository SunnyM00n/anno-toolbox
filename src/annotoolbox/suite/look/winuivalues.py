"""The WinUI 3 look's values without Qt: the generated table ``data/winui3-values.json`` (Microsoft's theme resources,
written by ``scripts/winui_values.py``; its notice is beside it) read into what the theme needs.

``colors(scheme, accent)`` gives the look's colours under the theme's keys and ``surfaces(scheme)`` those the look's
own sheet adds, each opaque: a translucent WinUI colour is laid over the surface it stands on. ``measure(key)`` and
``compact(key)`` are WinUI's sizes in pixels at 100 % (``pixels`` one of them as a number), ``font_family(families)``
the family the look writes in.
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

DATA = Path(__file__).parent.parent / "data" / "winui3-values.json"
LOOK = "winui3"  # the look's name in the setting ``look``
SCHEMES = ("dark", "light")
# The system's accent as Qt hands it out is WinUI's accent fill already; these stand in where there is none (the
# shades Light 2 and Dark 1 of Windows' default blue).
FALLBACK_ACCENT = {"dark": "#60cdff", "light": "#005fb8"}
FONT_FAMILIES = ("Segoe UI Variable", "Segoe UI")  # Windows 11's, then Windows 10's; else the system's font
PX_TO_PT = 72.0 / 96.0  # WinUI's sizes are pixels at 96 dpi


@functools.cache
def load(path: Path = DATA) -> dict:
    """The table; raises ``ValueError`` on a file that is not one (no scheme, a section missing)."""
    values = json.loads(Path(path).read_text(encoding="utf-8"))
    sections = ("source", "colors", "measures", "compact")
    if not isinstance(values, dict) or any(not isinstance(values.get(key), dict) for key in sections):
        raise ValueError(f"{path}: not a WinUI value table")
    if any(scheme not in values["colors"] for scheme in SCHEMES):
        raise ValueError(f"{path}: a scheme's colours are missing")
    return values


def channels(color: str) -> tuple[int, int, int, int]:
    """``(alpha, red, green, blue)`` of ``#RRGGBB`` or WinUI's ``#AARRGGBB``."""
    digits = color.lstrip("#")
    if len(digits) == 6:
        digits = "ff" + digits
    if len(digits) != 8:
        raise ValueError(f"{color!r} is no colour")
    alpha, red, green, blue = (int(digits[at : at + 2], 16) for at in (0, 2, 4, 6))
    return alpha, red, green, blue


def over(color: str, surface: str) -> str:
    """``color`` laid over the opaque ``surface``, as ``#rrggbb``."""
    alpha, *front = channels(color)
    _opaque, *back = channels(surface)
    share = alpha / 255.0
    mixed = (round(above * share + below * (1.0 - share)) for above, below in zip(front, back, strict=True))
    return "#" + "".join(f"{part:02x}" for part in mixed)


def measure(key: str) -> float | int | list:
    """A size of WinUI's standard density, by its resource key."""
    return load()["measures"][key]


def compact(key: str) -> float | int | list:
    """A size of WinUI's compact density, by its resource key."""
    return load()["compact"][key]


def pixels(key: str, is_compact: bool = False) -> int:
    """A size that is one number, in whole pixels (of a thickness or a corner radius: its first)."""
    found = compact(key) if is_compact else measure(key)
    return round(found[0] if isinstance(found, list) else found)


def points(key: str) -> float:
    """A font size of the table in points."""
    found = measure(key)
    if isinstance(found, list):
        raise ValueError(f"{key} is no single size")
    return float(found) * PX_TO_PT


def font_family(families) -> str:
    """The family the look writes in, of those the system has ("" for none of WinUI's: the system's font stays)."""
    have = set(families)
    return next((name for name in FONT_FAMILIES if name in have), "")


def colors(scheme: str, accent: str = "") -> dict[str, str]:
    """The look's colours under the theme's keys (docs/ux-design.md, G.4). ``accent``: the system's accent fill, else
    the fallback. ``accent_text`` is the accent itself: the theme moves it until it reads."""
    raw = load()["colors"][scheme]
    base, layer = raw["SolidBackgroundFillColorBase"], raw["SolidBackgroundFillColorTertiary"]
    accent = accent or FALLBACK_ACCENT[scheme]
    text = over(raw["TextFillColorPrimary"], base)
    return {
        "bg": over(base, base),
        "panel": over(layer, base),
        "field": over(raw["ControlFillColorDefault"], layer),
        "raised": over(raw["SolidBackgroundFillColorQuarternary"], base),
        "edge": over(raw["CardStrokeColorDefaultSolid"], base),
        "text": text,
        "dim": over(raw["TextFillColorSecondary"], base),
        "accent": accent,
        "accent_text": accent,
        "accent_dim": over(raw["SubtleFillColorSecondary"], layer),
        "checked_text": over(raw["TextOnAccentFillColorPrimary"], accent),
        "danger": over(raw["SystemFillColorCritical"], base),
        "warning": over(raw["SystemFillColorCaution"], base),
        "icon": text,
    }


def surfaces(scheme: str) -> dict[str, str]:
    """What the look's sheet and its notice box need beside ``colors``: dividers and hover fills on the base and on
    the content layer, disabled text, a flyout without Acrylic, the notice box."""
    raw = load()["colors"][scheme]
    base, layer = raw["SolidBackgroundFillColorBase"], raw["SolidBackgroundFillColorTertiary"]
    return {
        "divider": over(raw["DividerStrokeColorDefault"], layer),
        "divider_base": over(raw["DividerStrokeColorDefault"], base),
        "hover": over(raw["SubtleFillColorSecondary"], base),
        "hover_panel": over(raw["SubtleFillColorSecondary"], layer),
        "pressed_panel": over(raw["SubtleFillColorTertiary"], layer),
        "disabled": over(raw["TextFillColorDisabled"], base),
        "flyout": over(raw["AcrylicBackgroundFillColorDefaultFallback"], base),
        "notice_bg": over(raw["SystemFillColorCautionBackground"], base),
        "notice_text": over(raw["TextFillColorPrimary"], raw["SystemFillColorCautionBackground"]),
        "notice_edge": over(raw["CardStrokeColorDefault"], raw["SystemFillColorCautionBackground"]),
    }
