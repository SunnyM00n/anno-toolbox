"""The goods and economy system of 2205's reference sheet: the goods, the storage and logistic coverage, the central
storage of a region and the world market (docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "goods-economy",
        "goods",
        "Goods and the economy of a session: the goods and their trade values, the storage buildings and the logistic "
        "coverage, the central storage of a region, the corporation-wide goods and the world market",
        features=(
            SSelector("Goods"),
            SSelector("ConvertibleGood"),
            SSelector("StorageBuilding"),
            SSelector("Region"),
            SSelector("SessionMeta"),
            SSelector("WorldMarketFeature"),
            SSelector("NpcEconomyScaling"),
            SSelector("BasicNeed", "logistic"),
        ),
        ui_features=(SSelector("WorldMarketFrame"), SSelector("InfoTip", "Logistic|Storage|World Market|Goods")),
        tags=(
            "ProductType",
            "NoStorage",
            "GlobalShared",
            "GlobalProductCapacity",
            "IsConstructionMaterial",
            "WorldMarketTradeable",
            "ShowInBuildCosts",
            "TradeBasePrice",
            "TraderRefill",
            "TraderStorage",
            "CentralStorageGoods",
            "GlobalBarGoods",
            "PublicNeeds",
            "TransportBaseCost",
            "Logistic",
            "LogisticCapacity",
            "LogisticUsage",
            "SpawnLogistic",
            "LogisticType",
            "NetworkBase",
            "TransporterType",
            "NeedsLogistic",
            "LogisticUpgrade",
            "MetaProducts",
            "GoodsCosts",
            "ProductCosts",
            "=ConstructionMaterialGlobalShared",
        ),
        movies=(r"Globalbar|Infobar|CentralStorage|BuildingsOverview|InfoTip",),
        kinds=("goods-goods", "building-storage", "session-region", "session-meta", "economy-balancing"),
        facts=(
            "A good is a Goods asset: Goods/ProductType names one of the engine's 74 products, NoStorage marks the 5 that"
            " are flows (Energy and Workforce among them), GlobalShared marks the corporation-wide ones (10 goods such as"
            " Credits, and the 8 fleet items) that live in the meta session, GlobalProductCapacity is their limit there,"
            " IsConstructionMaterial (5 goods) lets a research make a good global (the effect"
            " ConstructionMaterialGlobalShared).",
            "A good has trade values in its own block: a base price (69 goods; the crafting items and the route vehicles"
            " have one too), WorldMarketTradeable (only 5 goods), and for each of the six game stages (EarlyGame to"
            " EndGame) a trader's refill rate (68 goods) and storage (54).",
            "A ConvertibleGood is a stand-in the traders offer: it names a target good and a target trader.",
            "The central storage of a region is a list of goods in the Region asset (CentralStorageGoods: 25 goods on Earth,"
            " 14 in the arctic, 11 on the Moon); the region also lists the goods of the global bar (GlobalBarGoods), the"
            " cost of a transport (TransportBaseCost, 50 on Earth) and its public needs.",
            "A storage building (StorageBuilding, 14) carries a Logistic block: the network it spawns (SpawnLogistic: one of"
            " the four basic needs or the goods logistic), the capacity per type, the transporter and the LogisticType,"
            " the BasicNeed asset it feeds (four of them feed the goods logistic, the rest the public needs). A region's"
            " PublicNeeds names, per need, the building that serves it and the need asset.",
            "A factory says how much of the network it uses (Factory/LogisticUsage, 67 factories; a power plant lists -1),"
            " the orbit base says whether it needs one (NeedsLogistic), and a module changes the use (LogisticUpgrade,"
            " 195 modules). A distribution center carries its own network (Logistic/NetworkBase, a capacity).",
            "The meta session (SessionMeta) holds the corporation-wide goods; the world market is the player's route"
            " partner (trade-routes), with its own feature asset (WorldMarketFeature: how long a route lasts, the warning"
            " and renewal times, the news ticker's texts) and one frame asset for the panel's tooltips.",
        ),
    ),
)
