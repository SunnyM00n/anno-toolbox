"""The Ark system of 2070's reference sheet: the floating headquarters, its looks, holds, sockets, import and the faction career.

The Ark is a ``Ark`` building per look (and a plain default one) that sits on an ``ArkBase`` slot, moves between slots with a
ghost and a leaving object, keeps the player's goods and items and orders goods by plane. Its numbers are in the Arks
themselves, six ``ArkUpgrade`` assets, a section of the base game's balancing (``game:Balancing/Ark``) and the career steps
of the ``Faction`` leaders. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "ark",
        "ark",
        "The Ark: the player's floating headquarters, its looks and slots, the holds and sockets, the goods import, the"
        " quests held at it and the faction career that unlocks its upgrades",
        features=(
            SSelector("Ark"),
            SSelector("ArkGhost"),
            SSelector("ArkUpgrade"),
            SSelector("ArkEffectItem"),
            SSelector("ArkBlocking"),
            SSelector("SimpleObject", "^ark_.*leaving$"),
            SSelector("ShopItem", "^(Eco|Tycoon|Tech)Import$"),
            SSelector("Faction"),
            SSelector(
                "DefaultValues",
                "^(game:(Ark/|Balancing/(Ark|DailyQuestReputation|WorldPatron)$|ItemContainer/|GUIBalancing/ArkMenuFrame)|"
                "features:(GlobalUpgrade/ArkSlot|ItemContainerUpgrade/)|ai:(Faction/RewardData|IngameProfile/ArkGUID))",
            ),
            SSelector(
                "DataSetItem",
                "^(CG_PlayerArk|ItemSocketQuality|MetaGameTransferablePermission|ReputationLevel|QuestExecutionPlace)/|"
                "^PlayerCounter/(Ark|UsedArk)",
            ),
        ),
        tags=(
            "ArkGUID",
            "RelocationGhost",
            "LeavingArk",
            "ArkSlotCount",
            "ArkSlotCapacity",
            "BaseSlotCount",
            "BaseSlotCapacity",
            "MaxSocketCount",
            "Sockets",
            "SocketList",
            "ImportConfig",
            "ImportGoodsCooldown",
            "ImportDelay",
            "ArkSlotReserveRadius",
            "ArkSlotShoreDistance",
            "OceanArkSlotCount",
            "MetaGameTransferable",
            "RequiresActivation",
            "ActivateOnGamestart",
            "RewardData",
            "RelativeNeededReputation",
            "ReputationPoints",
            "DailyQuestReputation",
            "ExecutionPlace",
            "PlayerArk",
            "ArkStorage",
            "SnapToGUID",
            "ArkQuests",
            "PassiveTradeSlots",
            "Capacity",
        ),
        kinds=(
            "ark-ark",
            "ark-ghost",
            "ark-item",
            "ark-upgrade",
            "ai-faction",
            "meta-shop",
            "world-object",
            "quest-mission",
            "building-warehouse",
        ),
        facts=(
            "Six Ark assets: the three faction looks ark_tycoons 10084, ark_ecos 10095 and ark_techs 10122, the add-on's"
            " ark_father_techs 10264, the plain ark 10034 and the campaign's ark_father 50030; all six snap to the ArkBase"
            " object 50005 (Object/SnapToGUID, an ArkBlocking asset) and hold ItemContainer/Sockets A 1, B 2, C 3 and WorldPatron 4.",
            "The four looks name Warehouse/Capacity 200 and a Reward block (RequiresActivation 1, Category VehicleSkin); the plain"
            " Ark and ark_father have no Capacity of their own (ark_father has RequiresActivation, the plain Ark no Reward block);"
            " PassiveTradeSlots 2 is set on the Ecos look only; ark_father has Invulnerable 0 and a Combat block with gun configs,"
            " the other five carry neither.",
            "A move is made of assets: each look names a RelocationGhost (ArkGhost 10233, 10234, 10235, 10265) and a LeavingArk"
            " (SimpleObject 10230, 10231, 10232, 10266); the properties default is the plain pair 10069 and 10085. No asset holds a"
            " cost, a cooldown or a count limit for moving; ArkRelocated is a PlayerCounter item.",
            "Holds are game:Balancing/Ark BaseSlotCount 12 and BaseSlotCapacity 40; three ArkUpgrade assets (Improved Ark Storage"
            " Ecos 60457, Tycoons 60471, Techs 60472) add ArkSlotCount 4 and ArkSlotCapacity 20 each, and the three socket upgrades"
            " (60530 and 60531 add 1 to Sockets A, 60532 adds 1 to Sockets B) are ActivateOnGamestart; all six upgrades carry"
            " RequiresActivation; MaxSocketCount is 9.",
            "Sockets are the ItemSocketQuality dataset (All, A, B, C, WorldPatron); 317 assets name Item/MetaGameTransferable and"
            " all say Unique (the Ark effect item 61282 among them), the properties default says Always; no asset says Never"
            " although MetaGameTransferablePermission has it.",
            "The import is the Ark section's ImportConfig: per progress level a list of goods, amount and price (EarlyGame: Fish 40 for"
            " 1000, BuildingModules 40 for 2000, Tools 40 for 5000; later Weapons, and the add-on's balancing adds Wood, Concrete"
            " and Carbon), ImportGoodsCooldown 1200000 ms and ImportDelay 15000 ms; three ShopItem assets (EcoImport, TycoonImport"
            " and TechImport, 40000160-2) are career rewards that need activation.",
            "Slots on a map: Balancing/Ark has ArkSlotReserveRadius 9, ArkSlotShoreDistance 9 and OceanArkSlotCount 5 for the random"
            " maps; CG_PlayerArk is AtStartIsland, UsePlayerArkSlot, NoArk, and 30 missions name PlayerArk (21 UsePlayerArkSlot, 9"
            " NoArk); the setup's ArkStorage is named by nine missions (three continuous, three challenge, three scenario).",
            "The Ark holds quests: ExecutionPlace is PlayerArk in 51 quests and ClientArk in 319 (of 960 with a place); the Ark's"
            " menu (game:GUIBalancing/ArkMenuFrame) lists five quests (4175517-4175519, the faction joins, and 4175502"
            " and 4175503); counters ArkRelocated, ArkGoodsOrdered, ArkItemsUsed and UsedArkItemSlots are PlayerCounter items.",
            "The faction career is the three Faction leaders' RewardData (the sheet counts six records): 13 steps of"
            " RelativeNeededReputation 50, 200, 300, 400, 500, 700, 900, 1100, 1300, 1500, 1700, 1900, 2100, each with one reward"
            " (the Ecos: an upgrade, a colour, socket 60531, the Ark storage 60457, the look 10095, EcoImport 40000160 and"
            " others); 42 missions give ReputationPoints (50 to 500) and DailyQuestReputation is 50.",
            "ai:IngameProfile/ArkGUID names the Ark of a profile (E.V.E.'s PlayerProfile names 10034, the three leaders their faction's Ark;"
            " the levels' AI profile files name 0); the data holds no per-player store: where the holds and sockets are kept between games no asset says.",
        ),
    ),
)
