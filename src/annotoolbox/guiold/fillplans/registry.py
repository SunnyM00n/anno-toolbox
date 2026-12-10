"""Which fill plan writes which dialog: ``fill`` runs it and returns the filled dialog.

``PLANS`` is the registration: a new dialog is a module of this package and a line here; nothing else names it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..files import COldGui
from ..gui2070 import SWidget
from ..values import ESource, SFill
from ..valuesapply import apply
from . import (
    buildmenuplan2070,
    campaignplan2070,
    harbourplan2070,
    homeplan2070,
    houseplan2070,
    hudplan2070,
    infobarplan2070,
    loadingplan2070,
    messageplan2070,
    objectbuttonsplan2070,
    objectmenuplan2070,
    panelplan2070,
    productionplan2070,
    questplan2070,
    rankingplan2070,
    screenplan2070,
    shipplan2070,
    specialplan2070,
)
from .planinput import SPlanInput

PLANS: dict[str, Callable[[SPlanInput], list[SFill]]] = {
    "main_menu_00_home": homeplan2070.fill_page,
    "main_menu_overlay": homeplan2070.fill_overlay,
    "buildmenu": buildmenuplan2070.fill,
    "infobar": infobarplan2070.fill,
    "minimap": hudplan2070.fill_minimap,
    "menubuttons": hudplan2070.fill_menubuttons,
    "objectmenu_manufactory": productionplan2070.fill,
    "objectmenu_buttons": objectbuttonsplan2070.fill,
    "objectmenu_house": houseplan2070.fill,
    "objectmenu_warehouse": objectmenuplan2070.fill_warehouse,
    "objectmenu_ark": objectmenuplan2070.fill_ark,
    "objectmenu_marketplace": objectmenuplan2070.fill_marketplace,
    "objectmenu_statisticbuilding": objectmenuplan2070.fill_statistic_building,
    "objectmenu_public": objectmenuplan2070.fill_public,
    "objectmenu_resource": objectmenuplan2070.fill_resource,
    "objectmenu_monument": objectmenuplan2070.fill_monument,
    "objectmenu_neutral_base": harbourplan2070.fill,
    "objectmenu_special": specialplan2070.fill,
    "objectmenu_lighthouse": objectmenuplan2070.fill_lighthouse,
    "objectmenu_missile_launcher": objectmenuplan2070.fill_missile_launcher,
    "objectmenu_flotsam": objectmenuplan2070.fill_flotsam,
    "objectmenu_media": objectmenuplan2070.fill_head_only,
    "objectmenu_laboratory": objectmenuplan2070.fill_head_only,
    "objectmenu_academy2": objectmenuplan2070.fill_academy2,
    "loading_screen": loadingplan2070.fill,
    "statistic_menu": screenplan2070.fill_statistics,
    "diplomacy_menu": screenplan2070.fill_diplomacy,
    "campaign_title": campaignplan2070.fill_title,
    "thirdpartymessage": messageplan2070.fill,
    "newsmenu": questplan2070.fill,
    "mission_ranking": rankingplan2070.fill,
    "objectmenu_ship": shipplan2070.fill,
    "objectmenu_academy": objectmenuplan2070.fill_academy,
    "objectmenu_ruin": objectmenuplan2070.fill_ruin,
    "endgame_screen": panelplan2070.fill_endgame,
    "ingame_timer": panelplan2070.fill_timer,
    "popup_passive_trade_modifier": panelplan2070.fill_passive_trade,
    "popup_traderoute_ware_modifier": panelplan2070.fill_route_ware,
    "addon_info": panelplan2070.fill_addon_info,
    "uplay_notification": panelplan2070.fill_platform_notice,
}


@dataclass(frozen=True)
class SFilled:
    """A dialog with its plan's values written, the fills and those that named no window."""

    dialog: SWidget
    fills: tuple[SFill, ...] = ()
    missed: tuple[SFill, ...] = field(default=())

    def counts(self) -> dict[str, int]:
        """How many written values come from each source (``ESource`` names)."""
        out = {source.name: 0 for source in ESource}
        for item in self.fills:
            if item not in self.missed:
                out[item.source.name] += 1
        return {name: count for name, count in out.items() if count}


def fill(files: COldGui, name: str, dialog: SWidget, plan: SPlanInput) -> SFilled:
    """The dialog ``name`` filled by its plan; a dialog without a plan is returned as it is."""
    run = PLANS.get(name)
    if run is None:
        return SFilled(dialog)
    fills = run(plan)
    tree, missed = apply(files, dialog, fills)
    return SFilled(tree, tuple(fills), tuple(missed))


def describe(filled: SFilled) -> str:
    """One line per fill: window, property, value, source, mark and note (the baseline report and the editor)."""
    lines = []
    for item in filled.fills:
        value = "(placeholder)" if item.value is None else str(item.value)
        gone = " [no such window]" if item in filled.missed else ""
        lines.append(f"{item.window} {item.prop} = {value} | {item.source.name} [{item.mark}] {item.note}{gone}")
    return "\n".join(lines)
