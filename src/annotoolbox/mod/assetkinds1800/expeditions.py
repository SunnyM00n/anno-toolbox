"""The expedition kinds of 1800's asset sheet: the expeditions a ship sails, their decisions and options, events and
threats (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "expeditions"

KINDS = (
    kind("expedition-expedition", AREA, "an expedition", "Expedition"),
    kind("expedition-decision", AREA, "a decision the expedition's story asks", "ExpeditionDecision"),
    kind("expedition-option", AREA, "an option of a decision", "ExpeditionOption"),
    kind("expedition-event", AREA, "an event and the pools it is drawn from", "ExpeditionEvent", "ExpeditionEventPool"),
    kind(
        "expedition-other",
        AREA,
        "the expedition's bribes, map options, slots, threats and trades, and its feature and overview",
        "ExpeditionBribe",
        "ExpeditionMapOption",
        "ExpeditionSlot",
        "ExpeditionThreat",
        "ExpeditionTrade",
        "ExpeditionFeature",
        "ExpeditionOverviewScene",
    ),
)
