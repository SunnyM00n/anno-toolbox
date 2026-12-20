"""The AI and participant kinds of 2070's asset sheet: the characters, the factions and the profiles.

2070's AI players are profile assets in ``data/config/ai`` (a template per character: the rival, the pirate, the raider ...);
the player profiles and the residents' profiles share one template each (docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "ai"

KINDS = (
    kind(
        "ai-character",
        AREA,
        "an AI character: a city builder, a pirate, a raider, a third party or the narrator",
        "Rival",
        "Pirate",
        "Raider",
        "Scientist",
        "Supporter",
        "Eco Warrior",
        "OilBaron",
        "Aquanaut",
        "BlackMarketTrader",
        "EVE",
        "GlobalEnemy",
    ),
    kind("ai-faction", AREA, "a faction of the residents and its guru", "Faction", "FactionGuru"),
    kind("ai-player-profile", AREA, "a player profile of a game setup", "PlayerProfile"),
    kind("ai-resident-profile", AREA, "the profile of a resident", "ResidentProfile"),
)
