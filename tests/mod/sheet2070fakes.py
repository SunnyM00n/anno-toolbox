"""A synthetic 2070 install for the asset sheet: the asset files, the template files and the property schema."""

from __future__ import annotations

from tests.fakes import FakeTree

PROPERTIES = (
    "<Properties><Groups><Group><Name>g</Name>"
    "<Property><Name>Cost</Name>"
    "<ValueDefinition><DataType>Array</DataType><Name>ProductCost</Name><DataSet>Product</DataSet></ValueDefinition>"
    "<ValueDefinition><DataType>Asset</DataType><Name>NeedsGUID</Name></ValueDefinition>"
    "</Property>"
    "<Property><Name>Object</Name>"
    "<ValueDefinition><DataType>Array</DataType><Name>Variations</Name>"
    "<Items><ValueDefinition><DataType>FileName</DataType><Name>Filename</Name></ValueDefinition></Items>"
    "</ValueDefinition>"
    "<ValueDefinition><DataType>QuestGroup</DataType><Name>AssetCategory</Name></ValueDefinition>"
    "</Property>"
    "<Property><Name>Mesh</Name>"
    "<ValueDefinition><DataType>Text</DataType><Name>SoundLoop</Name></ValueDefinition>"
    "<ValueDefinition><DataType>Text</DataType><Name>Caption</Name></ValueDefinition>"
    "<ValueDefinition><DataType>Integer</DataType><Name>Count</Name></ValueDefinition>"
    "</Property>"
    "<Property><Name>Factory</Name>"
    "<ValueDefinition><DataType>Choice</DataType><Name>RawMaterial1</Name><DataSet>Product</DataSet></ValueDefinition>"
    "</Property>"
    "<Property><Name>Standard</Name>"
    "<ValueDefinition><DataType>Text</DataType><Name>GUID</Name></ValueDefinition>"
    "</Property>"
    "</Group></Groups></Properties>"
)
TEMPLATES = (
    "<Templates><Group><Name>t</Name>"
    "<Template><Name>Thing</Name><Properties><Standard /><Cost /><Mesh /></Properties></Template>"
    "<Template><Name>Other</Name><Properties><Standard /></Properties></Template>"
    "</Group></Templates>"
)
ASSETS = (
    "<Group><Name>a</Name><Assets>"
    "<Asset><Template>Thing</Template><Values><Standard><GUID>10</GUID><Name>Thing A</Name></Standard>"
    "<Cost><ProductCost><Tools>1000</Tools><Carbon>500</Carbon></ProductCost><NeedsGUID>20</NeedsGUID></Cost>"
    "<Object><Variations><Item><Filename>data\\graphics\\a\\a.cfg</Filename></Item>"
    "<Item><Filename>data\\graphics\\a\\b.cfg</Filename></Item></Variations><AssetCategory>-208165352</AssetCategory></Object>"
    "<Mesh><SoundLoop>2005512</SoundLoop><Caption>20</Caption><Count>5</Count></Mesh>"
    "<Factory><RawMaterial1>Tools</RawMaterial1></Factory></Values></Asset>"
    "<Asset><Template>Other</Template><Values><Standard><GUID>20</GUID><Name>Other A</Name></Standard>"
    "<Cost><NeedsGUID>999</NeedsGUID></Cost></Values></Asset>"
    "<Asset><BaseAssetGUID>10</BaseAssetGUID><Values><Standard><GUID>11</GUID><Name>Thing B</Name></Standard>"
    "<Cost><NeedsGUID>0</NeedsGUID></Cost></Values></Asset>"
    "</Assets></Group>"
)


DEFAULTS = (
    "<DefaultValues><Balancing><Energy><WarningLevel>110</WarningLevel><CooldownLevel>100</CooldownLevel></Energy>"
    "<EcoBalance><MinOverlapFactor>35</MinOverlapFactor><Borders><Item><Name>Neutral</Name></Item></Borders></EcoBalance>"
    "<MinIslandLength>12</MinIslandLength></Balancing><Cost><NeedsGUID>20</NeedsGUID></Cost></DefaultValues>"
)
DATASETS = (
    "<DataSets><Group><DataSet><Name>EnergyState</Name><Items><Item><Name>Shortage</Name></Item>"
    "<Item><Name>Normal</Name></Item></Items></DataSet></Group><Group><DataSet><Name>Fertility</Name>"
    "<Items><Item><Name>Wood</Name></Item></Items></DataSet></Group></DataSets>"
)


def config_files(**more: str) -> dict[str, str]:
    """``sheet_files`` with the default values of the game's properties file and a datasets file, as the system level reads."""
    files = sheet_files(**more)
    files["data/config/game/properties.xml"] = files["data/config/game/properties.xml"].replace(
        "</Group></Groups>", DEFAULTS + "</Group></Groups>"
    )
    files.setdefault("data/config/game/datasets.xml", DATASETS)
    return files


def sheet_files(**more: str) -> dict[str, str]:
    """The three kinds of file of a 2070 install the sheet reads; ``more`` adds or replaces files by path."""
    files = {
        "data/config/game/assets.xml": ASSETS,
        "data/config/game/templates.xml": TEMPLATES,
        "data/config/game/properties.xml": PROPERTIES,
    }
    files.update(more)
    return files


def sheet_tree(**more: str) -> FakeTree:
    """``sheet_files`` as a tree."""
    return FakeTree(sheet_files(**more))
