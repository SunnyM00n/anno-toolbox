"""The building kinds of 2205's asset sheet: one kind per family of building templates, the Moon reactor and the orbit.

2205's production buildings grow by modules (``BuildingModule``), its power and its storage are buildings of their own
templates, and a space port joins the sessions (docs/reference/asset-patterns.md, "Anno 2205").
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "buildings"

KINDS = (
    kind(
        "building-factory",
        AREA,
        "a factory with module slots (Earth, Arctic)",
        "FactoryBuilding",
        "FactoryBuildingArctic",
    ),
    kind(
        "building-slot-factory",
        AREA,
        "a factory that sits on a deposit or a slot of the ground (Earth, Arctic)",
        "SlotFactoryBuilding",
        "SlotFactoryBuildingArctic",
    ),
    kind(
        "building-module",
        AREA,
        "a module that upgrades a factory, a mining module included",
        "BuildingModule",
        "BuildingModuleArctic",
        "BuildingModuleMining",
    ),
    kind(
        "building-energy",
        AREA,
        "a power plant, and the astronaut camp that carries the same block",
        "EnergyBuilding",
        "AstronautCamp",
    ),
    kind("building-residence", AREA, "a home of a population level", "ResidenceBuilding"),
    kind("building-storage", AREA, "a storage building (warehouse)", "StorageBuilding"),
    kind(
        "building-distribution",
        AREA,
        "a distribution building and the marker of its center",
        "DistributionBuilding",
        "DistributionCenterMarker",
    ),
    kind("building-spaceport", AREA, "a space port and the port a session shares", "SpacePort", "SpacePortMeta"),
    kind("building-public", AREA, "a public building with a factory block", "ComplexPublicBuilding"),
    kind("building-shield", AREA, "a shield generator", "ShieldGenerator"),
    kind(
        "building-street",
        AREA,
        "a street piece or a bridge, and the geysers that connect areas",
        "Street",
        "BridgeWithUpgrade",
        "Geyser",
    ),
    kind("building-ornament", AREA, "a decoration and its states", "OrnamentalBuilding", "OrnamentalState"),
    kind(
        "building-connection",
        AREA,
        "a connection element of a connector building",
        "ConnectionElement",
        "ConnectionFeedbackElementBlocking",
    ),
    kind(
        "building-slot",
        AREA,
        "a slot or a work area of the ground and the slots of a module",
        "Slot",
        "WorkArea",
        "BuildingModuleConnectionSlot",
        "AssetConnector",
    ),
    kind(
        "building-third-party",
        AREA,
        "a building of a third party or a point of interest",
        "ThirdPartyObject",
        "PointOfInterestBuilding",
    ),
    kind(
        "reactor-central-tech",
        "reactor",
        "the Moon's central tech unit and its reactors",
        "CentralTechUnit",
        "CentralTechUnitReactor",
        "CentralTechUnitReactorActive",
    ),
    kind(
        "orbit-building",
        "orbit",
        "an orbit base, laboratory, module, tube or slot",
        "OrbitBase",
        "OrbitLaboratory",
        "OrbitModule",
        "OrbitTube",
        "OrbitSlotAsset",
        "OrbitConfiguration",
    ),
)
