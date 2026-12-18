"""The layout checks of a placed old dialog, over the same draw list the shared checks read (Qt-free).

``findings(frame)`` is the entry: the engine's own notes (a text wider than its box: the page notes each as it places
the text, ``note_overflow``) and the pictures past a screen-sized frame (``uicore.framerules.outside``). The pieces-over-
each-other check (``uicore.overlapcheck``) needs the placed files of Phoenix's layout and has no old counterpart;
docs/ui/old-gui-engine.md, section 3.6.
"""

from __future__ import annotations

from dataclasses import replace

from ..uicore import framerules
from ..uicore.drawlist import SFrame
from ..uicore.framerules import SFrameFinding
from ..uicore.overlapcheck import QUOTED_CHARS
from ..uicore.textstyle import STextStyle


def overflow_note(text: str, needed: float, box: float, is_wrapping: bool, has_dots: bool) -> str | None:
    """What to note of a label's text that is ``needed`` wide in a box of ``box``: None where it fits, wraps or is cut."""
    if framerules.text_overflow(needed, box, is_wrapping, "dots" if has_dots else ""):
        return f"{text.strip()[:QUOTED_CHARS]!r} is {needed:.0f} wide in a box of {box:.0f}"
    return None


def _unmeasured(_text: str, _style: STextStyle, _width: float) -> tuple[float, float]:
    raise AssertionError("the text items are left out: the page notes the overflows itself")


def findings(frame: SFrame) -> list[SFrameFinding]:
    """The notes and the pictures past the frame of a placed dialog."""
    shown = replace(frame, items=[item for item in frame.items if item.kind != "text"])
    return framerules.frame_findings(_unmeasured, shown)
