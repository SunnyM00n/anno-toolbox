"""The ``ColorTheme`` component: ``ColorPalette`` is never taken from the file. The game sets it when the component is
added, and again when the theme changes, from a string the scene client holds (read as the colour-blind option's name,
[I]): the first of ``Default``, ``Deuteranopia``, ``Protanopia``, ``Tritanopia`` it contains, in that order, else
Default; a stored value is overwritten at once. The preview has no such option, so its name is empty and the palette
the default one. Start at ``palette_for``. docs/ui/117/coverage.md row 46.
"""

from __future__ import annotations

from .core import SComponentKind, SComponentView

COLOR_THEME_GUID = "bb44cc5c"
COLOR_PALETTE = 0x79479C2A
# the entries of the engine's ColorPalettes enum (docs/formats/enums-117.md)
DEFAULT, DEUTERANOPIA, PROTANOPIA, TRITANOPIA = 0x5459F7F2, 0x5D9DE5FB, 0x5E7EEDE4, 0x57FB52A5
THEMES = (("Default", DEFAULT), ("Deuteranopia", DEUTERANOPIA), ("Protanopia", PROTANOPIA), ("Tritanopia", TRITANOPIA))
PREVIEW_THEME = ""  # the name the preview has: no colour-blind option


def palette_for(theme_name: str) -> int:
    """The palette a theme name selects: its first match by substring, tested in the game's order; Default for none."""
    return next((palette for word, palette in THEMES if word in theme_name), DEFAULT)


def color_palette(_view: SComponentView) -> int:
    """The palette of the preview's theme name, whatever the file stores."""
    return palette_for(PREVIEW_THEME)


KIND = SComponentKind(
    COLOR_THEME_GUID,
    {COLOR_PALETTE: color_palette},
    pending="the preview has no colour-blind option: its theme name is empty, so the default palette",
)
