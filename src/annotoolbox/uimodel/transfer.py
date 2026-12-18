"""A source's open document read whole into the transfer model: the ``read`` of a UI source.

``read_document(document)`` walks an ``IUiDocument`` once and gives an ``SUiDoc`` that no longer needs the game's files:
the scene (the tree), each node's properties and states, the tracks of a node as one motion, and the data slots.
Bindings and resources are the source's own work (docs/ui/source-layers.md, "The three levels").
"""

from __future__ import annotations

from .protocols import IUiDocument
from .records import EMotionTrigger, SMotion, SNode, SScene, SUiDoc


def _walk(node: SNode):
    yield node
    for child in node.children:
        yield from _walk(child)


def read_document(document: IUiDocument) -> SUiDoc:
    """The document as a transfer record: one scene for its tree, and per node what the view gives of it."""
    root = document.tree()
    found = SUiDoc(document.source, [SScene(root.name, root)])
    for node in _walk(root):
        if properties := document.properties(node):
            found.properties[node.id] = properties
        if states := document.states(node):
            found.states[node.id] = states
        if tracks := document.tracks(node):
            last = max((key.time_s for track in tracks for key in track.keys), default=0.0)
            found.motions.append(SMotion(f"{node.name} timeline", tracks, last, EMotionTrigger.SHOW))
    found.slots.extend(document.slots())
    return found
