"""The game data the 2070 fill plans take their values from: assets, the build menu, the GUI balancing, the unlock
levels, the add-on's presence. Read through the install's archive order, once.

``CGameData(files)`` is the entry (``files`` is the ``COldGui`` of the tree it reads).
"""

from __future__ import annotations

from functools import cached_property

from ..sources import balancingfiles, buildmenudata2070, guibalancing2070, needs2070, toolone
from ..sources.assetdb import SAsset, optional_int
from .files import COldGui
from .gui2070 import extent

NO_LEVEL = ("", "NoIntermediate")
WAREHOUSE = "data/config/gui/menudefinitions/objectmenu_warehouse.dlg"


class CGameData:
    """The data of one install; every table is read on first use."""

    def __init__(self, files: COldGui, tree) -> None:
        self.m_files, self.m_tree = files, tree

    def text(self, ident: int) -> str:
        return self.m_files.text(ident)

    @cached_property
    def _assets(self):
        return toolone.load_database(self.m_tree)

    def asset(self, guid: int) -> SAsset | None:
        return self._assets.by_guid(guid)

    @cached_property
    def warehouse_cards_height(self) -> int | None:
        """[F] The height of the warehouse's goods card: where its tab row ends (``WAREHOUSE_TABS``' stored top and
        height); None where the install has no such row."""
        try:
            dialog = self.m_files.dialog(WAREHOUSE)
        except (OSError, KeyError, ValueError):
            return None
        row = next((widget for widget in dialog.walk() if widget.path_id == "WAREHOUSE_TABS"), None)
        if row is None:
            return None
        _, top, _, height = extent(self.m_files.templates().effective(row))
        return int(top + height) or None

    @cached_property
    def menu(self) -> buildmenudata2070.SMenu2070 | None:
        return buildmenudata2070.read_menu(self.m_tree)

    @cached_property
    def icons(self) -> dict[str, dict[str, int]]:
        """``FertilityIconGUID``, ``ResourceIconGUID`` and ``ProductIconGUID``."""
        return guibalancing2070.icon_tables(self.m_tree)

    @cached_property
    def _category_texts(self) -> dict[int, int]:
        return guibalancing2070.category_texts(self.m_tree)

    def category_text(self, guid: int) -> int | None:
        """The text id of the name of a building's asset category ("Produktionsgebäude"); None where it has none."""
        asset = self.asset(guid)
        category = optional_int(asset.get("Object/AssetCategory"), 0) if asset else 0
        return self._category_texts.get(category) if category else None

    @cached_property
    def needs(self) -> needs2070.SNeeds:
        return needs2070.read(self.m_tree)

    @cached_property
    def resource_order(self) -> list[str]:
        return guibalancing2070.resource_order(self.m_tree)

    @cached_property
    def unlocks(self) -> dict[str, list[tuple[int, str]]]:
        """Population level -> (residents, intermediate level), the add-on's balancing over the base game's."""
        merged: dict[str, list[tuple[int, str]]] = {}
        for _, got in balancingfiles.load(self.m_tree, guibalancing2070.sorted_levels):
            merged.update(got)
        return merged

    @property
    def has_addon(self) -> bool:
        return self.m_tree.exists(balancingfiles.ADDON)

    def reached(self, residents: dict[str, int]) -> set[str]:
        """The intermediate levels these residents reach. A faction with residents counts as joined
        (``IntermediateEcos``) [I]."""
        reached = set()
        for level, count in residents.items():
            if count > 0:
                reached.add(f"Intermediate{level.rstrip('0123456789')}")
            reached.update(name for needed, name in self.unlocks.get(level, []) if count >= needed)
        return reached

    def needed_level(self, guid: int) -> str:
        """The intermediate level that unlocks a building (``BuildCost/NeedsIntermediatelevel``), "" for none."""
        asset = self.asset(guid)
        level = str(asset.get("BuildCost/NeedsIntermediatelevel") or "") if asset else ""
        return "" if level in NO_LEVEL else level

    def costs(self, guid: int) -> tuple[int, dict[str, int]]:
        """A building's credits and goods in whole tons (the data's kilos)."""
        asset = self.asset(guid)
        if asset is None:
            return 0, {}
        goods = asset.get("BuildCost/ProductCost")
        tons = {
            product: (optional_int(amount, 0) + 999) // 1000
            for product, amount in (goods.items() if isinstance(goods, dict) else ())
        }
        return optional_int(asset.get("BuildCost/ResourceCost/Credits"), 0), tons
