"""The ``Tutorial`` component: ``FadeIntensity`` is how strongly the running tutorial highlights the widget. Start at
``KIND``. The other properties are inputs the files' bindings write.
"""

from __future__ import annotations

from .core import SComponentKind, SComponentView

TUTORIAL_GUID = "62513504"
FADE_INTENSITY = 0x7DD85BEE


def fade_intensity(_view: SComponentView) -> float:
    """0: no tutorial step runs in the preview. The game held every highlight these values fade in at alpha 0 (287
    of 287 in the newest 800 sessions, 2026-12-06), also the one instance that stores 1."""
    return 0.0


KIND = SComponentKind(
    TUTORIAL_GUID,
    {FADE_INTENSITY: fade_intensity},
    pending="a running tutorial step raises it; the preview has no tutorial state",
)
