"""What a computed component kind is, and how it reads its inputs from the scope that holds it.

A kind is an ``SComponentKind`` (the component template's GUID and one function per computed property); a function
takes an ``SComponentView`` and gives the value, or None where the preview cannot know it (the value then stays as
stored or as declared). ``lookup`` registers the kinds.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ...formats import phoenixedit, phoenixfields
from .. import elements
from ..scopeinfo import component_default

if TYPE_CHECKING:  # ``scope`` reaches the kinds through ``lookup``
    from ..scope import CScope

PICTURE_ID = phoenixedit.BUILTIN["DynamicImageId"]  # an image's DynamicImageId


@dataclass(frozen=True)
class SComponentView:
    """One component of one widget as a scope holds it: ``target`` is the instance's GUID, None for the file itself."""

    scope: CScope
    target: str | None
    node: dict
    uid: int

    def written(self, property_id: int):
        """What a binding or the placing file wrote into the component's property, None where nothing did."""
        path = (self.uid, property_id)
        found = self.scope.m_writes.get(self.target, {}).get(path)
        if found is None and self.target is None:
            found = self.scope.m_given.get(path)
        return found

    def given(self, property_id: int):
        """The property as written, else as the instance stores it; None where it holds neither."""
        found = self.written(property_id)
        return found if found is not None else self.scope.m_ctx.values(self.node).get((self.uid, property_id))

    def held(self, property_id: int):
        """The property as the widget holds it: ``given``, else the default the component declares."""
        found = self.given(property_id)
        if found is not None:
            return found
        return component_default(self.scope.m_ctx, self.node, (self.uid, property_id))

    def picture_id(self, property_id: int) -> str | None:
        """A component's picture id: written into it, else the ``DynamicImageId`` of the picture that holds it (the
        component follows it), else as stored."""
        found = self.written(property_id)
        if found is None and elements.kind_of(self.node) == "image":
            found = self.scope.m_writes.get(self.target, {}).get((PICTURE_ID,))
            if found is None:
                found = phoenixfields.get(self.node, "DynamicImageId") or None
        if found is None:
            found = self.scope.m_ctx.values(self.node).get((self.uid, property_id))
        return found if isinstance(found, str) else None


@dataclass(frozen=True)
class SComponentKind:
    """A component the game computes values of. ``reads`` names what else of the scope an output depends on, as
    ``scope.CScope`` keys its dependencies (("child", GUID) or ("own", id)). ``pending`` names, for a kind whose outputs
    need what only the running game has, what keeps its declared default and why (empty: nothing is held back)."""

    guid: str  # the first part of the component template's GUID
    outputs: Mapping[int, Callable[[SComponentView], object]] = field(default_factory=dict)
    reads: Callable[[SComponentView, int], tuple] | None = None
    pending: str = ""


def components_of(node: dict) -> list[tuple[str, int]]:
    """(template GUID's first part, component id) of every component on a widget, in the file's order."""
    return [
        (
            (phoenixfields.get(component, "ComponentTemplate") or "")[:8],
            int(phoenixfields.get(component, "UniqueId", 0) or 0),
        )
        for component in phoenixedit.objects(node, "Components")
    ]
