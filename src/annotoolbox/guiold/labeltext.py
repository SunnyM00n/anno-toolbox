"""A label's text as 2070's program lays it out: its ``TEXTSETTING`` becomes the style of a text box as large as the
label's client area, and the rich-text engine (``richlayout``) lays the text out in it.

``CLabelText(metrics, sheet, resources)`` is the entry: ``lay(text, SLabelFont, setting, box)`` gives the laid text in
the box's pixels, ``measure`` is the placing's text measure (``placing.Measure``). ``setting_of(props)`` reads a
label's settings. The values: docs/ui/old-gui-engine.md 1.4 [E]; what is inferred is marked [I].
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from ..sources.assetdb import decimal
from ..uicore.textstyle import aligned_offset
from .files import SFont
from .fontfaces import COldMetrics
from .gui2070 import text_setting
from .richbox import SLaid
from .richlayout import CRichLayout, SResources
from .richmarkup import SElement, parse
from .richstyle import root_style
from .richtext import CStyleSheet, SStyle

HORIZONTAL = ("left", "center", "right", "justify")  # ALIGNMENT_HORIZONTAL 0 to 3; 4 and up: the style's own
VERTICAL = {"top": 0, "middle": 1, "bottom": 2}  # ALIGNMENT_VERTICAL 0 to 2; 3 and up: the style's own
# [I] TEXTCOLOR 0, the font's own colour: what it resolves to is not read from the files or the program, so a light
# colour of our own (most such labels sit on dark frames); old-gui-engine "Open questions for the program"
FONT_COLOR = (235, 235, 220)
MAX_KEPT = 4096  # laid texts kept: dropped all at once when full


@dataclass(frozen=True)
class SLabelSetting:
    """A label's ``TEXTSETTING`` (a value the setting lacks is the widget's own property, else 0)."""

    horizontal: int = 0
    vertical: int = 0
    has_dots: bool = False  # ENABLE_DOTS: the text box's overflow cuts with dots
    is_wrapping: bool = False  # ENABLE_LINEBREAK
    resize: int = 0  # RESIZEPARENTWINDOW: 1 both axes, 2 the height, 3 the width


@dataclass(frozen=True)
class SLabelFont:
    """What a label's text is drawn in: its font, its colour (None: the font's), its class (``STYLESELECTOR``)."""

    font: SFont | None
    color: tuple[int, int, int] | None = None
    selector: str = ""


def setting_of(props: dict) -> SLabelSetting:
    setting = text_setting(props)

    def number(name: str) -> int:
        value = setting.get(name)
        return int(decimal(props.get(name) if value in (None, "") else value, 0))

    return SLabelSetting(number("ALIGNMENT_HORIZONTAL"), number("ALIGNMENT_VERTICAL"), number("ENABLE_DOTS") == 1,
                         number("ENABLE_LINEBREAK") == 1, number("RESIZEPARENTWINDOW"))  # fmt: skip


class CLabelText:
    """Labels' texts laid out over one font table and style sheet; kept per text, look and box."""

    def __init__(self, metrics: COldMetrics, sheet: CStyleSheet, resources: SResources | None = None) -> None:
        self.m_layout = CRichLayout(metrics, sheet, resources)
        self._m_kept: dict[tuple, SLaid] = {}

    def lay(self, text: str, look: SLabelFont, setting: SLabelSetting, box: tuple[float, float]) -> SLaid:
        """The text in a box of ``box`` (width, height): aligned as the setting says, its items in the box's
        pixels. A box of no width lays the text on as wide a line as it needs."""
        key = (text, look, setting, box)
        if key not in self._m_kept:
            if len(self._m_kept) >= MAX_KEPT:
                self._m_kept.clear()
            self._m_kept[key] = self._lay(text, look, setting, box)
        return self._m_kept[key]

    def _lay(self, text: str, look: SLabelFont, setting: SLabelSetting, box: tuple[float, float]) -> SLaid:
        """The settings as the text box's style: the alignment (4: the class's own [E]), no wrap without
        ``ENABLE_LINEBREAK``, dots: the overflow ``dotted``, the lines past the box's height dropped and the last one
        cut with dots [I]; the class wraps the text as an element of its own [F]. Vertically 0 top, 1 middle, 2
        bottom, 3 the class's ``vertical-align`` (top without one) [E], in the room the text leaves [I]
        (old-gui-engine "O4: what is built")."""
        layout = self.m_layout
        align = HORIZONTAL[setting.horizontal] if 0 <= setting.horizontal < len(HORIZONTAL) else "left"
        root = root_style(layout.m_metrics, look.font, look.color or FONT_COLOR, align,
                          "normal" if setting.is_wrapping else "nowrap")  # fmt: skip
        wrapper = SElement("", {"class": look.selector} if look.selector else {}, parse(text).children)
        style = replace(layout.style(wrapper, root, ()), display="block")
        if setting.has_dots:
            style = replace(style, overflow="dotted")
        width, height = box
        cut = height if setting.has_dots and setting.is_wrapping and height > 0 else None
        laid = layout.flow(wrapper.children, style, (wrapper.step,), width if width > 0 else None, cut)
        vertical = setting.vertical
        if vertical >= 3:
            own = layout.m_sheet.declarations(wrapper.step).get("vertical-align", "").strip().lower()
            vertical = VERTICAL.get(own, 0)
        room = max(0.0, height - laid.height)  # [I] a text taller than its box starts at its top
        return laid.moved(0.0, aligned_offset(room, vertical))  # VERTICAL's 0, 1, 2 are start, centre, end

    def measure(
        self, text: str, font: SFont | None, width_px: float, style: SStyle | None = None
    ) -> tuple[float, float]:
        """``placing.Measure``: the size a text takes in its font and class, wrapped at ``width_px`` when that is not
        0 (any thread)."""
        look = SLabelFont(font, None, style.selector if style is not None else "")
        setting = SLabelSetting(is_wrapping=width_px > 0)
        laid = self.lay(text, look, setting, (width_px, 0.0))
        return laid.width, laid.height
