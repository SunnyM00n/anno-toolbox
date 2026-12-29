"""The voting system of 2205's reference sheet: the world market vote of the five corporations and what it grants.

The player votes for one of the five corporations; the result changes world market prices, the cost of building and the
building modules that may be built (docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "voting",
        "voting",
        "Voting: the five voting options, the permits of the voting modules, the world market and cost effects of a vote"
        " and the bribes",
        features=(
            SSelector("VotingOption"),
            SSelector("CraftingItem", "^voting module"),
            SSelector("BuildingModule", "^voting "),
            SSelector("Trigger", "(?i)voting"),
            SSelector("NotificationConfiguration", "^Voting"),
            SSelector("Achievement", "(?i)^vote|bribes"),
            SSelector("WorldMarketFeature"),
        ),
        ui_features=(
            SSelector("MenuFrame", "^Voting$"),
            SSelector("InfoTip", "(?i)voting"),
            SSelector("WorldMarketFrame"),
            SSelector("StrategicViewFrame"),
        ),
        tags=(
            "VotingOption",
            "VotingProfile",
            "OptionValue",
            "CorporationColor",
            "IndustryName",
            "BuildingModulePermits",
            "BuildCostReduction",
            "WorldMarketInfluence",
            "LobbyismWelcomeVoteOpenSubtitlePool",
            "LobbyismSupportGainedSubtitlePool",
            "LobbyismSupportedNooneSubtitlePool",
            "LobbyismSupportedSomeoneElseSubtitlePool",
            "PermissionCost",
            "VotingButtonTooltip",
            "AffectedByVotingTooltip",
            "=ConditionVotingPeriod",
            "=VotingBribe",
            "=VotingFinished",
        ),
        movies=(r"Voting",),
        kinds=("meta-vote", "item-crafting", "building-module"),
        facts=(
            "A VotingOption (5) is one corporation to vote for (a corporation name, a color, an industry name, an option"
            " value Vote_2 to Vote_5 on four of them and the voting profile that speaks for it); it lists three effects of a"
            " vote: the building module permits it grants (BuildingModulePermits), the build cost reductions by building"
            " (BuildCostReduction, 77 entries over the five, 21 of them behind an unlock) and the goods whose world market"
            " price it moves (WorldMarketInfluence, 56 entries).",
            "A voting module is a BuildingModule of a region and an industry (the name says electronics and biotech, heavy"
            " and mining, chemical, energy or agriculture and food, and logistics, energy, workforce or credits); building"
            " it costs a permit, a CraftingItem 'voting module' named in the module's Cost/PermissionCost.",
            "So a vote does not build anything: it hands out permits (the crafting items), and the modules a permit"
            " unlocks are ordinary building modules (the building modules and their limits system, not written yet).",
            "The schema says a reduction can be reversed (VotingOption/Reduction false: the world market price rises"
            " instead of falling); a vote is open in a period that quests can test (ConditionVotingPeriod).",
            "The player can take or refuse a bribe (a notification VotingBribe, a tip for the bribe button and two"
            " achievements, take and refuse 20 times) and a notification says the voting finished; the four Lobbyism"
            " subtitle pools of an option are the lines for a vote opening, support gained, no one supported and someone"
            " else supported. Seven more achievements count votes (the first, ten, ten for each corporation).",
            "The world market itself (route duration, offer and warning times, the news ticker) is the WorldMarketFeature"
            " asset; the vote moves its prices.",
        ),
    ),
)
