"""What New binding offers first for a source (reuse before new): the fields of the game's data in the open scene's context.

``engine_choices(window)`` gives the choices as (label, end spec), the engine's own fields of the scene's data object and
the objects below it, so a screen reads what the engine already fills before it invents a field. The file's own
properties follow in the dialog, and a new one is Edit > New custom property. docs/ui-editor-rework.md, section 9.
"""

from __future__ import annotations

from ..infra.i18n import tr
from . import bindings, uifiles, wiring

CONTEXT = "GameContext"


def context_ids(root: dict) -> tuple[int, ...]:
    """The id of the scene's data object property (``GameContext``); () where the file has none."""
    for prop in bindings.custom_properties(root):
        info = bindings.property_info(prop)
        if info["name"] == CONTEXT:
            return (info["uid"],)
    return ()


def engine_choices(window) -> list[tuple[str, bindings.SEndSpec]]:
    """The engine's fields to read in the open file: empty for a file that is not a scene, a game with no data classes
    or a scene that has no data object."""
    game, doc = getattr(window, "game", None), getattr(window, "doc", None)
    if game is None or doc is None or uifiles.is_guid(doc.m_key):
        return []
    root = context_ids(doc.m_root)
    data = getattr(window, "game_data", None)
    names = dict(data.m_table.m_names) if data is not None else {}
    names.update(window.m_names.m_names)
    found = wiring.engine_offers(game.m_models, game.m_models.class_for_scene(doc.m_key), names, root) if root else []
    return [(tr("ui.offer_engine", name=offer.label), bindings.SEndSpec("path", None, offer.path)) for offer in found]
