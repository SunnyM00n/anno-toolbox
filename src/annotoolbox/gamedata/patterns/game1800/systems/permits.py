"""The build permit system of 1800's reference sheet: buildings the player unlocks by reward, research or a scenario
(docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "build-permits",
        "permits",
        "Build permits: the buildings that stay locked until a permit is earned, their groups, sources and the places "
        "that hand them out",
        features=(
            SSelector("BuildPermitBuilding"),
            SSelector("BuildPermitModules"),
            SSelector("BuildPermitGroup"),
            SSelector("FactoryBuilding7_BuildPermit"),
            SSelector("FarmBuilding_BuildPermit"),
            SSelector("FreeAreaBuilding_BuildPermit"),
            SSelector("HarborLandingStage7_BuildPermit"),
            SSelector("ResidenceBuilding7_BuildPermit"),
            SSelector("ReplenishPermit"),
            SSelector("TradeShipPermit"),
        ),
        tags=(
            "BuildPermit",
            "PermitSource",
            "VisibleWithoutPermits",
            "BuildPermitGroup",
            "BuildPermits",
            "MetaBuildPermits",
            "PermitCraftingHeadline",
            "SideNotificationPermitDone",
        ),
        kinds=("building-permit", "building-ornament", "monument-event", "scenario"),
        facts=(
            "A permit is a building asset with a BuildPermit block: 41 ornamental permits (BuildPermitBuilding: an ornament"
            " with a plaza size and an ornament unit), 13 permit modules (BuildPermitModules, with a BuildingModule block)"
            " and 11 production, residence and harbor buildings of other templates that add the block (4 factories, 1 farm,"
            " 1 free-area building, 4 piers, 1 residence).",
            "PermitSource is a text asset that says where the permit comes from ('World Fair Reward' for a monument event,"
            " 'Requires Major Discovery' for the permit buildings of the production kinds); VisibleWithoutPermits (10 assets)"
            " lets the building show in the build menu while locked.",
            "A permit group (BuildPermitGroup, 2 assets, the 'high-tech pier' group lists four piers) bundles several permits"
            " that unlock together.",
            "The sources: monument event rewards (60 reward assets list permits with amounts), the research centre (six"
            " Godlike crafting items carry a BuildPermit; 3 ship permits and 2 replenish permits are separate templates; the"
            " crafting popup has a permit headline and a done notification) and a scenario's workshop (53 workshop items list"
            " build permits).",
            "What the player owns: the profile has a MetaBuildPermits block (12 human and narrator profiles), the meta"
            " account's list.",
        ),
    ),
)
