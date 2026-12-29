"""The unit kinds of 1800's asset sheet: ships, airships, vehicles, animals, residents and the feedback units that
make a city look alive (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "units"

KINDS = (
    kind("unit-trade-ship", AREA, "a ship that trades", "TradeShip", "EventTradeShip", "QuestVehicleTrade"),
    kind("unit-war-ship", AREA, "a warship and a war airship", "WarShip", "WarAirShip"),
    kind(
        "unit-airship",
        AREA,
        "an airship and the airship platform's modules",
        "AirShip",
        "AirshipPlatform",
        "AirshipPlatformModuleItemTransfer",
        "AirshipPlatformModuleWorkforceTransfer",
        "AirshipPlatformPostModule",
        "AirshipPostFreeModule",
    ),
    kind(
        "unit-vehicle",
        AREA,
        "a vehicle that is not a trade or war ship: transporters, quest vehicles, the diving bell ship, the spy",
        "SimpleVehicle",
        "Transporter",
        "QuestVehicle",
        "DivingBellShip",
        "FleetDummy",
        "WorldMapShip",
        "LandSpy",
    ),
    kind(
        "unit-projectile",
        AREA,
        "a projectile, a sea mine and a scanner object",
        "Projectile",
        "ExplodingProjectile",
        "Seamine",
        "ScannerObject",
    ),
    kind("unit-specialist", AREA, "a specialist that works a ship or a harbor", "ShipSpecialist", "Specialist"),
    kind(
        "unit-animal",
        AREA,
        "an animal, a herd, a flock, a shoal",
        "Bird",
        "Fish",
        "FishShoal",
        "Flock",
        "Herd",
        "LandAnimal",
        "ThreeHeadedAnimal",
        "AnimalGlobalDesc",
        "AnimalSessionDesc",
    ),
    kind(
        "unit-feedback",
        AREA,
        "a unit that shows life in the city: carriers, carts, guests of a third party",
        "FeedbackUnitClass",
        "TrafficFeedbackUnit",
        "ThirdpartyFeedback",
        "FeedbackVehicle",
        "FeedbackVehiclePatrol",
        "FeedbackVehicleWithTrailer",
    ),
    kind(
        "feedback-object",
        AREA,
        "what drives the feedback units and the objects they react to",
        "FeedbackObject",
        "FeedbackBuildingGroup",
        "FeedbackDescription",
        "FeedbackParametersGlobal",
        "FeedbackSessionDescriptionOverwritable",
        "InteractionFeedback",
        "CollectableFeedback",
        "CollectableFeedbackWithPropRemoval",
        "IncidentResolverFeedbackObject",
        "QuestObjectFeedback",
    ),
    kind("unit-resident", AREA, "the inhabitants a residence shows", "Inhabitant"),
)
