"""A synthetic 1800 install for the asset sheet: the asset list, the template file, the property schema, the checksum and a
scenario overlay list that the sheet must not read."""

from __future__ import annotations

from tests.fakes import FakeTree

EXPORT = "data/config/export/main/asset/"
SCENARIO = "data/dlc10/scenario02/config/game/assets/scenario/config/export/main/asset/assets.xml"
PROPERTIES = (
    "<Properties><ToolOneVersion>10</ToolOneVersion><Groups><Group><Name>Default</Name>"
    "<Property><Name>Cost</Name>"
    "<ValueDefinition><DataType>Vector</DataType><Name>Costs</Name><Items>"
    "<ValueDefinition><DataType>Asset</DataType><Name>Ingredient</Name></ValueDefinition>"
    "<ValueDefinition><DataType>Integer</DataType><Name>Amount</Name></ValueDefinition>"
    "</Items></ValueDefinition></Property>"
    "<Property><Name>Powerplant</Name>"
    "<ValueDefinition><DataType>Float</DataType><Name>IndustrializationDistance</Name></ValueDefinition>"
    "<ValueDefinition><DataType>Flags</DataType><Name>Regions</Name><DataSet>Region</DataSet></ValueDefinition>"
    "</Property>"
    "<Property><Name>Attackable</Name>"
    "<ValueDefinition><DataType>Integer</DataType><Name>MaximumHitPoints</Name></ValueDefinition>"
    "<ValueDefinition><DataType>Choice</DataType><Name>AttackableType</Name><DataSet>AttackableType</DataSet>"
    "</ValueDefinition></Property>"
    "<Property><Name>Object</Name>"
    "<ValueDefinition><DataType>Vector</DataType><Name>Variations</Name><Items>"
    "<ValueDefinition><DataType>FileName</DataType><Name>Filename</Name></ValueDefinition>"
    "</Items></ValueDefinition></Property>"
    "<Property><Name>Standard</Name>"
    "<ValueDefinition><DataType>Text</DataType><Name>InfoDescription</Name></ValueDefinition></Property>"
    "</Group></Groups></Properties>"
)
TEMPLATES = (
    "<Templates><Group><Name>t</Name>"
    "<Template><Name>PowerplantBuilding</Name><Properties><Standard /><Cost /><Powerplant /></Properties></Template>"
    "<Template><Name>Product</Name><Properties><Standard /></Properties></Template>"
    "</Group></Templates>"
)
ASSETS = (
    "<AssetList><Groups><Group><Assets>"
    "<Asset><Template>PowerplantBuilding</Template><Values>"
    "<Standard><GUID>100</GUID><Name>plant</Name><InfoDescription>300</InfoDescription></Standard>"
    "<Cost><Costs><Item><Ingredient>200</Ingredient><Amount>100</Amount></Item></Costs></Cost>"
    "<Powerplant><IndustrializationDistance>35</IndustrializationDistance></Powerplant>"
    "<Attackable><MaximumHitPoints>100</MaximumHitPoints><AttackableType>Building</AttackableType></Attackable>"
    "<Object><Variations><Item><Filename>data\\graphics\\a.cfg</Filename></Item></Variations></Object>"
    "</Values></Asset>"
    "<Asset><Template>Product</Template><Values><Standard><GUID>200</GUID><Name>Steel</Name></Standard></Values></Asset>"
    "<Asset><Template>Text</Template><Values><Standard><GUID>300</GUID><Name>words</Name></Standard></Values></Asset>"
    "<Asset><BaseAssetGUID>100</BaseAssetGUID><Values><Standard><GUID>101</GUID><Name>plant two</Name></Standard>"
    "<Powerplant><IndustrializationDistance>42</IndustrializationDistance></Powerplant></Values></Asset>"
    "</Assets></Group></Groups></AssetList>"
)
OVERLAY = (  # a scenario's list: an overlay of an asset of the main list, with no GUID and no template of its own
    "<AssetList><Groups><Group><Assets><Asset><ScenarioBaseAssetGUID>100</ScenarioBaseAssetGUID>"
    "<Values><Standard /><Powerplant><IndustrializationDistance>99</IndustrializationDistance></Powerplant></Values>"
    "</Asset></Assets></Group></Groups></AssetList>"
)
CHECKSUM = "4be99e011301542d5e2bd4777792ff66"


def sheet_files(**more: str) -> dict[str, str]:
    """The files of a 1800 install the sheet reads; ``more`` adds or replaces files by path."""
    files = {
        EXPORT + "assets.xml": ASSETS,
        EXPORT + "assets.xml.checksum": CHECKSUM,
        EXPORT + "templates.xml": TEMPLATES,
        EXPORT + "properties-toolone.xml": PROPERTIES,
        SCENARIO: OVERLAY,
    }
    files.update(more)
    return files


def sheet_tree(**more: str) -> FakeTree:
    """``sheet_files`` as a tree."""
    return FakeTree(sheet_files(**more))


def executable(stamp: int) -> bytes:
    """The head of a PE file with the link time stamp ``stamp`` (all the sheet reads of it)."""
    head = bytearray(1024)
    head[0x3C:0x40] = (0x80).to_bytes(4, "little")
    head[0x80 + 8 : 0x80 + 12] = stamp.to_bytes(4, "little")
    return bytes(head)
