"""Which fill plan writes which dialog: ``fill`` runs it and returns the filled dialog.

``PLANS`` is the registration: a new dialog is a module of this package and a line here; nothing else names it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..files import COldGui
from ..gui2070 import SWidget
from ..values import MEASURED, ESource, SFill
from ..valuesapply import apply, expanded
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
    referenceplan2070,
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
    """A dialog with its plan's values written, the fills and those that named no window. With the reference sheet:
    the plan's measured values it replaced (``superseded``) and the lines where it differs from a plan or a file
    (``disagreements``)."""

    dialog: SWidget
    fills: tuple[SFill, ...] = ()
    missed: tuple[SFill, ...] = field(default=())
    superseded: tuple[SFill, ...] = ()
    disagreements: tuple[str, ...] = ()

    def counts(self) -> dict[str, int]:
        """How many written values come from each source (``ESource`` names)."""
        out = {source.name: 0 for source in ESource}
        for item in self.fills:
            if item not in self.missed:
                out[item.source.name] += 1
        return {name: count for name, count in out.items() if count}


def _is_same_window(sheet_path: str, window: str) -> bool:
    return sheet_path == window or sheet_path.endswith("/" + window)


def _with_sheet(
    sheet: referenceplan2070.SSheetFills, planned: list[SFill]
) -> tuple[list[SFill], list[SFill], list[str]]:
    """``(fills, superseded, disagreements)``: the sheet's values under the plan's. A plan value that is not measured
    stands where it addresses the same window and property (a different sheet value is reported); a plan value that is
    measured too is replaced by the sheet's (both are measurements)."""
    fills, superseded, notes = [], [], list(sheet.disagreements)
    for item in sheet.fills:
        rivals = [p for p in planned if p.prop == item.prop and _is_same_window(item.window, p.window)]
        stands = [p for p in rivals if p.mark != MEASURED and p.value is not None]
        notes += [
            f"{item.window} {item.prop}: the plan gives {p.value!r}, the game held {item.value!r}"
            for p in stands
            if str(p.value) != str(item.value)
        ]
        if not stands:
            fills.append(item)
        superseded += [p for p in rivals if p.mark == MEASURED and not stands and p not in superseded]
    return fills + [p for p in planned if p not in superseded], superseded, notes


def fill(files: COldGui, name: str, dialog: SWidget, plan: SPlanInput) -> SFilled:
    """The dialog ``name`` filled by its plan and, where the plan input holds one, the reference sheet; a dialog
    without either is returned as it is."""
    run = PLANS.get(name)
    planned = run(plan) if run else []
    if plan.reference is None:
        if run is None:
            return SFilled(dialog)
        tree, missed = apply(files, dialog, planned)
        return SFilled(tree, tuple(planned), tuple(missed))
    sheet = referenceplan2070.fills(plan.reference, files, expanded(files, dialog))
    fills, superseded, notes = _with_sheet(sheet, planned)
    tree, missed = apply(files, dialog, fills)
    return SFilled(tree, tuple(fills), tuple(missed), tuple(superseded), tuple(notes))


def describe(filled: SFilled) -> str:
    """One line per fill: window, property, value, source, mark and note (the baseline report and the editor)."""
    lines = []
    for item in filled.fills:
        value = "(placeholder)" if item.value is None else str(item.value)
        gone = " [no such window]" if item in filled.missed else ""
        lines.append(f"{item.window} {item.prop} = {value} | {item.source.name} [{item.mark}] {item.note}{gone}")
    return "\n".join(lines)
