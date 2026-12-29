"""The synthetic extracted 2070 tree of ``source_root``: the XML the tests read and the folder they build from it.

``tests/conftest.py`` re-exports the fixture, so a test asks for ``source_root`` by name."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.fakes import write
from tests.models.modelfakes import BAKERY_CFG, TREE_CFG

ASSETS_XML = """<AssetList>
  <ToolOneVersion>8</ToolOneVersion>
  <Groups>
    <Group>
      <Name>Buildings</Name>
      <Groups>
        <Group>
          <Name>Production</Name>
          <Assets>
            <Asset>
              <Template>FactoryBuilding</Template>
              <Values>
                <Object>
                  <Variations>
                    <Item>
                      <Filename>data\\graphics\\buildings\\bakery\\bakery.cfg</Filename>
                    </Item>
                  </Variations>
                </Object>
                <Standard>
                  <Name>bakery</Name>
                  <GUID>10001</GUID>
                </Standard>
                <Hitpoints>
                  <MaxHitpoints>450</MaxHitpoints>
                </Hitpoints>
                <WareProduction>
                  <Product>Bread</Product>
                </WareProduction>
              </Values>
            </Asset>
            <Asset>
              <Template>FactoryBuilding</Template>
              <Values>
                <Object>
                  <Variations>
                    <Item><Filename>data\\graphics\\buildings\\a\\a.cfg</Filename></Item>
                    <Item><Filename>data\\graphics\\buildings\\b\\b.cfg</Filename></Item>
                  </Variations>
                </Object>
                <Standard>
                  <Name>two variations</Name>
                  <GUID>10002</GUID>
                </Standard>
              </Values>
            </Asset>
            <Asset>
              <BaseAssetGUID>10001</BaseAssetGUID>
              <Values>
                <Object />
                <Standard>
                  <Name>bakery_variant</Name>
                  <GUID>10003</GUID>
                </Standard>
                <WareProduction>
                  <Product>Cake</Product>
                </WareProduction>
              </Values>
            </Asset>
          </Assets>
        </Group>
      </Groups>
    </Group>
  </Groups>
</AssetList>
"""

ADDON_ASSETS_XML = """<Group>
  <ToolOneVersion>8</ToolOneVersion>
  <Groups>
    <Group>
      <Name>Addon</Name>
      <Assets>
        <Asset>
          <Template>OrnamentBuilding</Template>
          <Values>
            <Standard><Name>ornament</Name><GUID>20001</GUID></Standard>
          </Values>
        </Asset>
      </Assets>
    </Group>
  </Groups>
</Group>
"""

TEMPLATES_XML = """<Templates>
  <ToolOneVersion>8</ToolOneVersion>
  <Group>
    <Name>Objects</Name>
    <Template>
      <Name>FactoryBuilding</Name>
      <Properties>
        <Building />
        <Hitpoints><MaxHitpoints>300</MaxHitpoints><StartFireValue>200</StartFireValue></Hitpoints>
        <WareProduction />
      </Properties>
    </Template>
    <Group>
      <Name>Nested</Name>
      <Template>
        <Name>OrnamentBuilding</Name>
        <Properties><Building /></Properties>
      </Template>
    </Group>
  </Group>
</Templates>
"""

PROPERTIES_XML = """<Properties>
  <ToolOneVersion>8</ToolOneVersion>
  <Groups>
    <Group>
      <Name>Building</Name>
      <Property>
        <Name>WareProduction</Name>
        <HasImplementation>1</HasImplementation>
        <ValueDefinition>
          <DataType>Choice</DataType>
          <Name>Product</Name>
          <DataSet>Product</DataSet>
        </ValueDefinition>
      </Property>
    </Group>
  </Groups>
</Properties>
"""


@pytest.fixture
def source_root(tmp_path: Path) -> Path:
    root = tmp_path / "extracted"
    # Base data: old assets.xml that patch1 overrides, plus graphics.
    write(root, "Data1/data/config/game/assets.xml", "<AssetList><Groups/></AssetList>")
    write(root, "Data1/data/config/game/templates.xml", TEMPLATES_XML)
    write(root, "Data1/data/config/game/properties.xml", PROPERTIES_XML)
    write(root, "Data2/data/graphics/buildings/bakery/bakery.cfg", BAKERY_CFG)
    write(root, "Data2/data/graphics/buildings/bakery/bakery.ifo", "<Info/>")
    write(root, "Data2/data/graphics/buildings/bakery/rdm/bakery_lod0.rdm", b"RDM\x01")
    write(root, "Data2/data/graphics/buildings/bakery/maps/bakery_diff_0.dds", b"DDS ")
    write(root, "Data2/data/graphics/buildings/bakery/maps/bakery_norm_0.dds", b"DDS ")
    write(root, "Data2/data/graphics/buildings/bakery/maps/bakery_ground_0.dds", b"DDS ")
    write(root, "Data2/data/graphics/effects/particles/fire_01.efc", "<x/>")
    # Nested prop config (with a cycle back to the bakery) and its mesh.
    write(root, "Data2/data/graphics/props/tree/tree.cfg", TREE_CFG)
    write(root, "Data2/data/graphics/props/tree/rdm/tree.rdm", b"RDM\x01")
    write(root, "Data2/data/graphics/marker.txt", "data2")
    # Patch overrides assets.xml and the marker.
    write(root, "patch1/data/config/game/assets.xml", ASSETS_XML)
    write(root, "patch1/data/graphics/marker.txt", "patch1")
    # Addon assets.
    write(root, "addon0/addondata/config/balancing/addon_01_assets.xml", ADDON_ASSETS_XML)
    # Language packs: eng has texts, ger is another language and must be ignored.
    eng = "# comment\n\n10001=Bakery\n10002=Two variations\n20001=Ornament\n"
    write(root, "eng0/data/loca/eng/txt/guids.txt", b"\xff\xfe" + eng.encode("utf-16-le"))
    # Same path in a later pack replaces the whole file, so it must carry every entry.
    write(
        root, "eng1/data/loca/eng/txt/guids.txt", b"\xff\xfe" + "10001=Bakery v2\n20001=Ornament\n".encode("utf-16-le")
    )
    write(root, "ger0/data/loca/ger/txt/guids.txt", b"\xff\xfe" + "10001=Baeckerei\n".encode("utf-16-le"))
    # A folder that is not an archive.
    write(root, "notes/readme.txt", "ignored")
    return root
