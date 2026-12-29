"""The old interface page's data without Qt: the inspector's rows for a widget or a template, the rows as the tree
shows them, the edit a typed text makes, and the comparison of a drawn dialog with a screenshot.

``view`` keeps the widgets and the painter and asks these. docs/ui/old-gui.md.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..infra.i18n import tr
from ..uicore import boxcompare, pixelcompare
from ..uimodel.edit import EEditOp, SEdit
from . import inspectrows2070

if TYPE_CHECKING:
    import numpy as np


def widget_rows(node) -> list[tuple[str, object]]:
    """What the inspector shows of a placed widget: its kind, names, rectangle, text, look, events, and the tilt,
    bars and transition its type adds."""
    widget = node.widget
    x, y, width, height = node.rect
    head = [
        (tr("ui.kind"), widget.kind),
        (tr("common.name"), widget.path_id),
        (tr("ui.unique_id"), widget.uid if widget.uid is not None else ""),
        (tr("assets.templates"), ", ".join(widget.templates)),
        (tr("ui.rectangle"), f"{x:g}, {y:g}, {width:g} x {height:g}"),
        (tr("assets.text"), node.text),
        (tr("ui.background"), node.background),
        (tr("ui.visible"), tr("mods.yes") if node.is_visible else tr("mods.no")),
    ]
    events = [(tr("ui.event_type", type=event.type), event.slot) for event in widget.events]
    return [*head, *events, *inspectrows2070.rows(node), *node.props.items()]


def template_rows(widget) -> list[tuple[str, object]]:
    """What the inspector shows of a template or dialog file's root widget."""
    return [
        (tr("ui.kind"), widget.kind),
        (tr("common.name"), widget.path_id),
        (tr("assets.templates"), ", ".join(widget.templates)),
        *widget.props.items(),
    ]


def tree_rows(rows: list[tuple[str, object]]) -> list[tuple[str, str, list]]:
    """The inspector's rows as a tree: ``(key, text, children)``; a value that is a mapping is a row with children."""

    def one(key: str, value: object) -> tuple[str, str, list]:
        if isinstance(value, dict):
            return key, "", [one(inner, text) for inner, text in value.items()]
        return key, str(value), []

    return [one(str(key), value) for key, value in rows]


def text_edit(node, text: str) -> SEdit | None:
    """The edit that sets the stored ``TEXT`` of the widget of ``node``; None for a widget with no unique id."""
    if node.widget.uid is None:
        return None
    return SEdit(EEditOp.SET_PROPERTY, str(node.widget.uid), "TEXT", text)


def fits_screen(game_size: tuple[int, int], screen: tuple[float, float]) -> bool:
    """Whether a screenshot of ``game_size`` (height, width) has the shape of the dialog's screen, so the boxes line
    up."""
    height, width = game_size
    if not screen[1]:
        return False
    return abs(screen[0] * height / screen[1] - width) <= 1.0


def compare_drawn(
    texels: np.ndarray, game: np.ndarray, frame, root, zoom: float, offset: tuple[float, float]
) -> pixelcompare.SPixelReport:
    """A drawn dialog (``texels``: height x width x 4, 8-bit rgba, premultiplied) held against the game's screenshot:
    judged by ``pixelcompare`` on the pixels the dialog's pictures cover, with the boxes of ``frame`` named by
    the widgets of ``root``. Needs numpy (an optional extra)."""
    import numpy as np

    names = {id(node): node.name for node in root.walk()}  # the draw items carry the node's id as their owner
    boxes = boxcompare.compare_boxes(frame, root.name, zoom, lambda owner: names.get(owner, ""), offset=offset)
    return pixelcompare.compare(texels[..., :3].copy(), game, texels[..., 3].astype(np.float32) / 255.0, boxes)
