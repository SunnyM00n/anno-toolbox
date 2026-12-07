"""``WidgetMarker``: hands its widget a game object (``Context``), the marker the world map uses (components.md
"WidgetMarker"). Only a binding writes it; the preview names the object by the field it came from, as a tip line.
"""

from __future__ import annotations

from ...infra.i18n import tr
from .interaction import value

GUID = "4006cff4"
CONTEXT = 0x7297FB10


def context(hit, uid: int):
    """The game object the marker gives its widget, None where it has none."""
    return value(hit, uid, CONTEXT)


def line(name: str) -> str:
    """The tip line of a marker whose ``Context`` is the field ``name`` (empty without one)."""
    return tr("ui.play_widget_marker", name=name) if name else ""
