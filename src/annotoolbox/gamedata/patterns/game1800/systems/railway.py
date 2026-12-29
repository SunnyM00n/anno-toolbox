"""The railway and bus systems of 1800's reference sheet: the railway feature, the freight station, the rails, the bus
stop and the buildings and goods that a bus supplies (docs/reference/asset-patterns.md, "Anno 1800"). 1800 only."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "railway-and-buses",
        "railway",
        "Railway and buses: the railway feature, the freight station and the rails, the bus stop, the buildings and the "
        "goods that a bus supplies, and the quests and the construction AI that know them",
        features=(
            SSelector("RailwayFeature"),
            SSelector("Busstop"),
            SSelector("PublicServiceBuildingWithBus"),
            SSelector("StreetFeature"),
        ),
        ui_features=(),
        tags=(
            "TrainStation",
            "MaxTrainCount",
            "IsRailway",
            "TrainAsset",
            "RestartRouteUpperThreshold",
            "RestartRouteLowerThreshold",
            "RailwayConnectionHintColor",
            "RailwayConnectionBlockedHintColor",
            "Rail",
            "Railcrossing",
            "Railroad",
            "Crossing_Railroad_StreetFast",
            "RailwayConnectorHint",
            "StartRailway",
            "EndRailway",
            "MinimumRailHeight",
            "PreorderRailway",
            "BusActivation",
            "BusNeed",
            "ShowInfolayerOnlyIfRelevant",
            "BusStop",
            "ActivationRadius",
            "StreetConnectionRange",
            "ShowNeeds",
            "IsBusNeed",
            "MaxBusDistance",
            "MinBusDistance",
            "BusDistancePenalty",
            "ActivatesBusStops",
            "ConditionBusActivationNeedSaturation",
            "ConditionQuestBusActivationNeedSaturation",
            "BusStopNames",
            "BusFeedbackClass",
            "BusStopFeedbackClass",
            "MaxBusPassengers",
            "TrainTransporter",
            "TrainSkins",
            "ParadeTrainClass",
        ),
        kinds=("building-street", "building-service", "building-simple", "building-harbor", "good-product"),
        facts=(
            "Railway: one feature (RailwayFeature) holds the thresholds at which a train has to go back to its station (the most"
            " it may have loaded, the supply it tolerates missing) and the hint colours of the connection; rails are streets"
            " (IsRailway, 9) next to the street feature's rail and crossing pieces; the freight station is the strategic harbor"
            " warehouse (TrainStation with MaxTrainCount, 13 assets) and a train is a feedback unit (TrainAsset, the train skins).",
            "Buses supply a need: a building with BusActivation (61: monuments, restaurants, the tower restaurant, culture"
            " buildings, one public service) names the BusNeed it takes by bus, whether it shuts down without one and when its"
            " info layer shows; a Busstop (1) activates every such building within its radius when the bus network is on; goods"
            " that a bus can carry are flagged IsBusNeed (13) with a minimum and maximum distance and a distance penalty.",
            "The network starts at the visitor pier (ActivatesBusStops, see the harbor system); the region lists the bus stop"
            " names; feedback descriptions draw the buses and their passengers.",
            "Quests ask for the saturation of a bus need (ConditionBusActivationNeedSaturation, 12 conditions) and the"
            " construction AI knows the railroad and its crossings with a street.",
        ),
    ),
)
