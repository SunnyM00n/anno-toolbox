"""A synthetic 2205 install for the asset sheet: asset files in the game's and a content pack's folders, the schema, the templates."""

from __future__ import annotations

from tests.fakes import FakeTree

PROPERTIES = (
    "<Properties><Groups><Group><Name>g</Name>"
    "<Property><Name>Factory</Name>"
    "<ValueDefinition><DataType>Vector</DataType><Name>Output</Name><Items>"
    "<ValueDefinition><DataType>Choice</DataType><Name>Type</Name><DataSet>ProductType</DataSet></ValueDefinition>"
    "</Items></ValueDefinition></Property>"
    "<Property><Name>SpacePort</Name>"
    "<ValueDefinition><DataType>Flags</DataType><Name>AllowedTradeRouteDestinations</Name><DataSet>Region</DataSet></ValueDefinition>"
    "<ValueDefinition><DataType>Boolean</DataType><Name>CanTransferEnergy</Name></ValueDefinition></Property>"
    "<Property><Name>Quest</Name>"
    "<ValueDefinition><DataType>AutoCreateAsset</DataType><Name>Reward</Name></ValueDefinition>"
    "<ValueDefinition><DataType>Asset</DataType><Name>Next</Name></ValueDefinition></Property>"
    "<Property><Name>Standard</Name>"
    "<ValueDefinition><DataType>Text</DataType><Name>GUID</Name></ValueDefinition></Property>"
    "</Group></Groups></Properties>"
)
TEMPLATES = (
    "<Templates><Group><Name>t</Name>"
    "<Template><Name>PowerPlant</Name><Properties><Standard /><Factory /><Maintenance /></Properties></Template>"
    "<Template><Name>Port</Name><Properties><Standard /><SpacePort /></Properties></Template>"
    "<Template><Name>Quest</Name><Properties><Standard /><Quest /></Properties></Template>"
    "</Group></Templates>"
)
BUILDINGS = (
    "<Group><ToolOneVersion>8</ToolOneVersion><Groups><Group><Name>Earth</Name><Assets>"
    "<Asset><Template>PowerPlant</Template><Values><Standard><GUID>10</GUID><Name>plant</Name></Standard>"
    "<Factory><Output><Item><Type>Energy</Type><Amount>204800</Amount></Item></Output></Factory>"
    "<Maintenance><ActiveCosts><Item><Type>Workforce</Type><Amount>40960</Amount></Item>"
    "<Item><Type>Energy</Type><Amount>-4096</Amount></Item></ActiveCosts></Maintenance></Values></Asset>"
    "<Asset><Template>Port</Template><Values><Standard><GUID>20</GUID><Name>port level 5</Name></Standard>"
    "<SpacePort><AllowedTradeRouteDestinations>Earth;Moon</AllowedTradeRouteDestinations>"
    "<CanTransferEnergy>1</CanTransferEnergy></SpacePort></Values></Asset>"
    "<Asset><BaseAssetGUID>10</BaseAssetGUID><Values><Standard><GUID>11</GUID><Name>plant tier 2</Name></Standard>"
    "<Factory><Output><Item><Type>Energy</Type><Amount>409600</Amount></Item></Output></Factory></Values></Asset>"
    "</Assets></Group></Groups></Group>"
)
QUESTS = (
    "<Group><Assets><Asset><Template>Quest</Template><Values><Standard><GUID>30</GUID><Name>quest</Name></Standard>"
    "<Quest><Reward>10</Reward><Next>999</Next></Quest></Values></Asset></Assets></Group>"
)
PACK = (
    "<Group><Assets><Asset><Template>PowerPlant</Template><Values><Standard><GUID>10</GUID><Name>plant redefined</Name>"
    "</Standard></Values></Asset></Assets></Group>"
)


def sheet_files(**more: str) -> dict[str, str]:
    """The files of a 2205 install the sheet reads: two asset files, the templates and the schema; ``more`` adds or
    replaces files by path."""
    files = {
        "data/config/game/asset/objects/buildings.xml": BUILDINGS,
        "data/config/game/asset/quests.xml": QUESTS,
        "data/config/game/asset/templates.xml": TEMPLATES,
        "data/config/game/asset/properties.xml": PROPERTIES,
    }
    files.update(more)
    return files


def sheet_tree(**more: str) -> FakeTree:
    """``sheet_files`` as a tree."""
    return FakeTree(sheet_files(**more))
