"""What placing a list file takes besides its children: its elements and the scope of its first item, what the game
gives every item (compared values, tab states, a wheel's segments) and an item's size. ``CListPlacing`` is the part
of ``layout.CPlacer`` for it; ``_list`` is where to start (docs/ui/117/layout.md "Lists, grids and loaders").
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ..formats import phoenixedit
from . import arrange, baseline, elements, gamedata, listlayout, loaders, playstate
from .layouttypes import SListed, SListFile
from .measured import listrules
from .scope import CScope
from .scopeinfo import root_info
from .scopevalues import SGameObjectRef, SListSlot

if TYPE_CHECKING:  # ``layout`` imports this module
    from .layoutcontext import CContext

POSITION, ROTATION = phoenixedit.BUILTIN["Position"], phoenixedit.BUILTIN["RotationAngle"]


class CListPlacing:
    """The list part of ``layout.CPlacer``: it uses that class's ``m_ctx``, ``m_filled``, ``scope``, ``size_of`` and
    ``placed_scope``."""

    if TYPE_CHECKING:
        m_ctx: CContext
        m_filled: dict[str, dict]

        def scope(self, key: str, root: dict, inputs: dict, owner_key: str, slot: SListSlot | None = None,
                  is_kept: bool = True) -> CScope: ...  # fmt: skip

        def size_of(self, node: dict, scope: CScope) -> tuple[float, float]: ...

        def placed_scope(self, node: dict, scope: CScope) -> CScope | None: ...

    def _select(self, item: elements.SElement, index: int) -> None:
        """What the game gives the ``index``-th item of a tab list (``listrules.selected``); Play mode keeps its own."""
        if self.m_ctx.m_play is None and item.kind == "container":
            if tab := listrules.selected(self.m_ctx.root(item.template), index):
                self.m_filled.setdefault(item.guid or "", {}).update(tab)

    def _item_size(self, item: elements.SElement, copy: CScope, index: int) -> tuple[float, float]:
        """The size of a grid's ``index``-th item as it is placed (its tab state given first)."""
        self._select(item, index)
        return self.size_of(item.node, copy)

    def _sector(self, item: elements.SElement, scope: CScope, sector: tuple[float, float, float, float]) -> None:
        """What the game gives a radial list's item (``filled``): its place, its point on the arc, and the
        ``SectorInfo`` of the file it places, that point, its angle and span; the file's own bindings that set its
        place and rotation from them turn it (the quick tools' segments: layout.md "Lists, grids and loaders")."""
        x, y, angle_deg, span = sector
        filled: dict[tuple[int, ...], object] = {(POSITION,): (x, y, 0.0)}
        self.m_filled[item.guid or ""] = filled
        root = self.m_ctx.root(item.template) if item.kind == "container" else None
        comp = arrange.components(root).get(listlayout.SECTOR) if root is not None else None
        if comp is None:
            return
        filled.update({(comp, listlayout.SECTOR_POSITION): (x, y, 0.0), (comp, listlayout.SECTOR_ROTATION): angle_deg,
                       (comp, listlayout.SECTOR_SIZE): span})  # fmt: skip
        placed = self.placed_scope(item.node, scope)
        own = placed.m_writes.get(None, {}) if placed is not None else {}
        filled.update({path: value for path, value in own.items() if path in ((POSITION,), (ROTATION,))})

    def _list(self, file: SListFile, data_owner: str | None) -> SListed | None:
        """A list file's elements and the scope of its first item (None for any other file): the item count joins
        what it is given, as the game fills it, and what the list reads from its item (``DataMode`` 3) is the first
        item's, so a placing file reads the list's outputs as laid out (layout.md "Lists, grids and loaders")."""
        kind = listlayout.list_kind(self.m_ctx, file.root)
        top = root_info(self.m_ctx, file.root).top
        if kind is None or not top.children or loaders.loader_kind(self.m_ctx, file.root) is not None:
            return None
        item = top.children[0]  # a list file holds its item template as its one child
        data, inputs = data_owner or file.owner_key, file.inputs
        item_count = (
            listlayout.element_count(self.m_ctx.m_samples, data, inputs) if data_owner else listlayout.PLACEHOLDER_ITEMS
        )

        def element_at(i: int):
            return listlayout.element_key(data, i)

        # the game's elements, where known
        item_count, element = gamedata.list_elements(self.m_ctx, data, inputs, item_count, element_at)
        recorded = inputs.get(listlayout.RECORDED)
        if isinstance(recorded, baseline.CRecordedCount) and int(recorded) != item_count:
            self.m_ctx.note_conflict(recorded.conflict(item_count))
        inputs = {**inputs, listlayout.TOTAL_ITEMS: item_count}
        if kind == "grid" and playstate.PLAY_UID not in inputs:  # Play mode keeps its own scroll
            item_count, element = listrules.scrolled(inputs, item_count, element)
        # Play mode scrolled it: from a later element on
        item_count, element = playstate.scrolled(inputs, item_count, element)
        file = replace(file, inputs=inputs)
        given = self._compared(file, item, item_count, element)
        slot = SListSlot(SGameObjectRef(element(0)), 0, item.guid, given)
        scope = self.scope(file.key, file.root, inputs, file.owner_key, slot, file.is_kept)
        return SListed(kind, item, item_count, element, inputs, scope, given)

    def _compared(self, file: SListFile, item: elements.SElement, item_count: int, element) -> tuple:
        """What the game gives every item of a list from all of them: an item's ``ValueCompare`` gets the smallest and
        the largest ``MyValue`` the list's bindings give the items (the tab bar's widest tab, a category list's
        widest entry: layout.md "Lists, grids and loaders in the game"). Empty for an item without one."""
        comp = arrange.components(item.node).get(listlayout.COMPARE)
        if comp is None:
            return ()
        mine = (comp, listlayout.COMPARE_MINE)
        slots = (SListSlot(SGameObjectRef(element(i)), i, item.guid) for i in range(item_count))
        values = [self.scope(file.key, file.root, file.inputs, file.owner_key, slot, file.is_kept)
                  .m_writes.get(item.guid, {}).get(mine) for slot in slots]  # fmt: skip
        found = listrules.compared(values)
        if found is None:
            return ()
        return (((comp, listlayout.COMPARE_MIN), found[0]), ((comp, listlayout.COMPARE_MAX), found[1]))
