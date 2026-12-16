"""The engine's way to the computed components: ``computed`` gives a component property the game works out,
``reads`` what it depends on. A new kind is added to ``KINDS``; what a list gives its items is
``indexexposer.item_values``. ``PENDING`` says, per kind, what keeps its declared default for want of the running
game. The GUIDs 117 has no behaviour for are in no kind: a property of theirs reads as written or stored
(docs/ui/117/components.md).
"""

from __future__ import annotations

from . import (
    backgroundhint,
    buttonconverter,
    colortheme,
    icontypeinfo,
    imagesizeinfo,
    mathcomponent,
    mousehandlerposition,
    numbertostring,
    positioning,
    randomvalue,
    selection,
    textresolver,
    textsizing,
    tutorial,
)
from .core import SComponentView, components_of

KINDS = {
    kind.guid: kind
    for kind in (
        mathcomponent.KIND,
        numbertostring.KIND,
        imagesizeinfo.KIND,
        icontypeinfo.KIND,
        *selection.KINDS,
        textresolver.KIND,
        textsizing.KIND,
        colortheme.KIND,
        randomvalue.KIND,
        mousehandlerposition.KIND,
        positioning.KIND,
        *buttonconverter.KINDS,
        backgroundhint.KIND,
        tutorial.KIND,
    )
}
PENDING = {guid: kind.pending for guid, kind in KINDS.items() if kind.pending}


def _find(scope, target: str | None, node: dict | None, path: tuple[int, ...]):
    """(kind, view) for a path (component id, property id) of a widget, None where no kind computes it."""
    if node is None or len(path) != 2:
        return None
    for template, uid in components_of(node):
        if uid == path[0]:
            kind = KINDS.get(template)
            if kind is None or path[1] not in kind.outputs:
                return None
            return kind, SComponentView(scope, target, node, uid)
    return None


def computed(scope, target: str | None, node: dict, path: tuple[int, ...]):
    """What the game computes for ``path`` on the widget ``node`` (``target``: its GUID, None for the file itself);
    None where the preview leaves the stored or declared value."""
    found = _find(scope, target, node, path)
    if found is None:
        return None
    kind, view = found
    return kind.outputs[path[1]](view)


def reads(scope, target: str | None, path: tuple[int, ...]) -> tuple:
    """What else the computed ``path`` depends on besides its own component (``scope.CScope`` dependency keys)."""
    node = scope.m_root if target is None else scope.m_children.get(target)
    found = _find(scope, target, node, path)
    if found is None or found[0].reads is None:
        return ()
    return found[0].reads(found[1], path[1])
