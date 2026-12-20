"""The building kinds of 2070's asset sheet, and the Ark's: one kind per family of building templates.

2070's buildings are assets of a template per sort (``FactoryBuilding``, ``FarmBuilding``, ``ResidenceBuilding``);
the kinds follow the templates, so a kind's pattern is what the buildings of one sort share (docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "buildings"

KINDS = (
    kind("building-factory", AREA, "a factory (2070: FactoryBuilding)", "FactoryBuilding"),
    kind("building-farm", AREA, "a farm with fields", "FarmBuilding"),
    kind("building-field", AREA, "a field of a farm", "FarmfieldObject", "FarmfieldLinkedObject"),
    kind(
        "building-task-production",
        AREA,
        "a production building driven by tasks or linked objects",
        "TaskBasedProductionBuilding",
        "LinkedObjectProductionBuilding",
        "SimpleProductionBuilding",
    ),
    kind("building-residence", AREA, "a home of a population level (2070: ResidenceBuilding)", "ResidenceBuilding"),
    kind(
        "building-public",
        AREA,
        "a public service building",
        "PublicBuilding",
        "SupportBuilding",
        "SpecialActionBuilding",
    ),
    kind("building-academy", AREA, "the academy, where research is paid", "AcademyBuilding"),
    kind(
        "building-propaganda",
        AREA,
        "a propaganda building, fixed or mobile",
        "PropagandaBuilding",
        "MobilePropagandaBuilding",
    ),
    kind("building-market", AREA, "a market house", "Markethouse"),
    kind("building-ornament", AREA, "a decoration", "OrnamentBuilding", "OrnamentFeedbackBuilding"),
    kind("building-monument", AREA, "a monument", "Monument"),
    kind("building-street", AREA, "a street piece or a bridge", "Street", "BridgeBuilding"),
    kind(
        "building-warehouse",
        AREA,
        "a warehouse: the Kontor, the armed one, the one that does not trade, a third party's",
        "Warehouse",
        "WarehouseWithGuns",
        "WarehouseWithoutTrading",
        "ThirdPartyWarehouse",
    ),
    kind(
        "building-harbor",
        AREA,
        "a harbor or an airfield (2070: Harbour)",
        "Harbour",
        "RepairHarbourBuilding",
        "AirportBuilding",
        "Airfield",
    ),
    kind(
        "building-military",
        AREA,
        "a military building or a mobile turret",
        "MilitaryBuilding",
        "MobileMilitaryTurret",
        "ThirdpartyMilitaryBuilding",
    ),
    kind("building-third-party", AREA, "a building of a third party", "ThirdPartyBuilding"),
    kind(
        "building-eco", AREA, "a building that changes the island's eco balance on its own", "NeutralEcoBalanceBuilding"
    ),
    kind(
        "building-simple",
        AREA,
        "a building or blocker with no game rules of its own",
        "SimpleBuilding",
        "SimpleBlocking",
        "SimpleLinkedObjectBlocking",
    ),
    kind("ark-ark", "ark", "the Ark", "Ark"),
    kind("ark-ghost", "ark", "the Ark's relocation ghost and its blocker", "ArkGhost", "ArkBlocking"),
    kind("ark-upgrade", "ark", "an upgrade of the Ark", "ArkUpgrade"),
    kind("ark-item", "ark", "an item that acts on the Ark", "ArkEffectItem"),
)
