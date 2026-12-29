"""The construction system of 2205's reference sheet: streets, ornaments, slots, connections and third parties.

The build menu's streets and bridges, the ornaments, the slots a module or a work area uses, the connection elements and
the third-party objects a session places (docs/system-patterns-2205.md, "What no system covers yet").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "construction",
        "buildings",
        "Streets, bridges, ornaments, slots, connection elements and third-party objects",
        features=(
            SSelector("Street"),
            SSelector("BridgeWithUpgrade"),
            SSelector("Geyser"),
            SSelector("OrnamentalBuilding"),
            SSelector("OrnamentalState"),
            SSelector("Slot"),
            SSelector("WorkArea"),
            SSelector("BuildingModuleConnectionSlot"),
            SSelector("AssetConnector"),
            SSelector("ConnectionElement"),
            SSelector("ConnectionFeedbackElementBlocking"),
            SSelector("ThirdPartyObject"),
            SSelector("PointOfInterestBuilding"),
            SSelector("ComplexPublicBuilding"),
        ),
        kinds=(
            "building-street",
            "building-ornament",
            "building-slot",
            "building-connection",
            "building-third-party",
            "building-public",
        ),
        facts=(
            "A street (Street, 20) has the blocks Building, Constructable (destruction category StreetsAndBridges), Cost,"
            " Street and a sound emitter; a bridge (BridgeWithUpgrade, 33) and a geyser (Geyser, 33) are buildings with an"
            " area connector and a simulated upgrade that names its three notifications.",
            "An ornament (OrnamentalBuilding, 45) has Cost, Maintenance and the block Ornament; some name the project they"
            " belong to (OrnamentalProjectLink), and its states (OrnamentalState, 15) hold the sequence, the weather and a"
            " description.",
            "A slot (Slot, 14) has a SlotType (WorkArea, Mine or Coast) and a work area (WorkArea, 26) is an occupyable"
            " place on a factory; the module connection slots (3), the asset connector (1) and the connection elements"
            " (ConnectionElement 16, ConnectionFeedbackElementBlocking 3) are the parts a module snaps to.",
            "A third-party object (ThirdPartyObject, 15) is a quest object with a place (default or on water), a sound"
            " emitter and for six a trader panel; the point of interest (1) and the public building (ComplexPublicBuilding,"
            " 1, a factory with a logistic need list) stand alone.",
            "The data holds the models, the costs and the places; which tile a slot or a street may be built on is the"
            " engine's.",
        ),
    ),
)
