"""The diplomacy kinds of 2070's asset sheet: the actions one can take with a party and the choices they offer.

2070's diplomacy actions are assets of ``data/config/features/diplomacyactions.xml``: an action, its player flags, the
choices a player makes in it and the rules of the world patrons (docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "diplomacy"

KINDS = (
    kind(
        "diplomacy-action",
        AREA,
        "a diplomacy action and its flags",
        "DiplomacyAction",
        "DiplomacyActionPlayerFlag",
        "DiplomacyActionBlockTrade",
    ),
    kind(
        "diplomacy-offer",
        AREA,
        "an offer of a party: credits, protection, investment, a license, a job, a take-over",
        "PriceDumpingAction",
        "InvestmentAction",
        "MoneyLenderAction",
        "OfferCreditsAction",
        "DemandCreditsAction",
        "EmploymentContractAction",
        "CityProtectionLawAction",
        "StopExpansionAction",
        "TradingRouteAgreementAction",
        "SpecialSupplyAction",
        "DemandQuestAction",
        "DurationOfStayAction",
        "JobAction",
        "RelicHunterAction",
        "RepairServiceAction",
        "TakeOverAction",
    ),
    kind(
        "diplomacy-choice",
        AREA,
        "a choice an offer gives the player",
        "InvestmentChoice",
        "MoneyLenderChoice",
        "EmploymentContractChoice",
        "SupportFleetChoice",
        "SpecialSupplyChoice",
        "RelicHunterChoice",
    ),
    kind(
        "diplomacy-world-patron",
        AREA,
        "the rules of a world patron",
        "WorldPatronDiplomacyPreconditions",
        "WorldPatronMarketPower",
    ),
)
