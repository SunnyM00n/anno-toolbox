"""A synthetic 2070 install for the fill plans: assets, the balancing's tables, texts and dialogs made of window paths;
and one with a font table, a font file and a style sheet for the text engine."""

from __future__ import annotations

from pathlib import Path

from tests import fontfiles

from annotoolbox.guiold import files, gui2070, placed, scene
from annotoolbox.guiold.fillplans.planinput import SPlanInput
from annotoolbox.guiold.valuesdata import CGameData
from annotoolbox.guiold.valuesstate import state_of
from annotoolbox.sources import gametree
from annotoolbox.sources.overlay import CSourceTree

GUI = "data/config/gui/"
WARE_STRUCT = 77
BAR_STRUCT = 88
CATEGORY_TEXT, CATEGORY_GROUP = 777, -55  # the text of "Production building" and the GUID of the category group

_COMPONENTS = f"""<FRAME><PATHID>C</PATHID>
<CUSTOM><PATHID>WARE_PRODUCTION</PATHID><UNIQUEID>{WARE_STRUCT}</UNIQUEID>
 <CARDLAYOUT><PATHID>WARE_TYPE</PATHID><PANEL><PATHID>EMPTY</PATHID></PANEL>
  <DRAG><PATHID>WARE</PATHID><BUTTON><PATHID>WARE_BUTTON</PATHID>
   <PROGRESSBAR><PATHID>AMOUNT_BAR</PATHID></PROGRESSBAR><LABEL><PATHID>AMOUNT_VALUE</PATHID></LABEL></BUTTON></DRAG>
  <BUTTON><PATHID>FARM_FIELD_BUTTON</PATHID><LABEL><PATHID>AMOUNT_VALUE</PATHID></LABEL></BUTTON>
 </CARDLAYOUT></CUSTOM>
<CUSTOM><PATHID>TEXTBAR</PATHID><UNIQUEID>{BAR_STRUCT}</UNIQUEID>
 <PANEL><PATHID>PANEL</PATHID><LABEL><PATHID>LEFT</PATHID><LABEL><PATHID>TEXT</PATHID></LABEL></LABEL></PANEL></CUSTOM>
</FRAME>"""


def _asset(guid: int, template: str, body: str = "") -> str:
    return (
        f"<Asset><Template>{template}</Template><Values><Standard><GUID>{guid}</GUID><Name>a{guid}</Name></Standard>"
        f"{body}</Values></Asset>"
    )


def _entry(guid: int, visible: str = "", members: tuple[int, ...] = ()) -> str:
    level = f"<VisibleFromIntermediatelevel>{visible}</VisibleFromIntermediatelevel>" if visible else ""
    tiers = "".join(f"<Item><Building>{m}</Building></Item>" for m in members)
    nest = f"<Tier1><Item><Tier2>{tiers}</Tier2></Item></Tier1>" if members else ""
    return f"<Item><BuildingGUID>{guid}</BuildingGUID>{level}{nest}</Item>"


def _group(kind: str, entries: str) -> str:
    return f"<{kind}><Buildings>{entries}</Buildings></{kind}>"


def _tab(key: str, visible: str, groups: str) -> str:
    level = f"<TabVisibleFromIntermediate>{visible}</TabVisibleFromIntermediate>" if visible else ""
    return f"<{key}>{level}<GroupInfo>{groups}</GroupInfo></{key}>"


def balancing() -> str:
    tabs = (
        _tab(
            "Others",
            "",
            _group("DisasterControl", _entry(300, "", (300, 301)))
            + _group("Infrastructure", _entry(100) + _entry(101, "Intermediate3") + _entry(102))
            + _group("Harbour", _entry(200, "Intermediate2")),
        )
        + _tab("Level1", "", _group("Production", _entry(110)))
        + _tab("Level2", "IntermediateEcos2", "")
    )
    names = "<Infrastructure><Name>11</Name></Infrastructure><Harbour><Name>12</Name></Harbour>"
    info = "".join(f"<{k}><IconGUID>{g}</IconGUID></{k}>" for k, g in (("Others", 900), ("Level1", 901)))
    menu = (
        "<BuildmenuFrame><BuildingFaction><Eco>"
        f"<BuildingConstructionSettings>{tabs}</BuildingConstructionSettings>"
        f"<BuildmenuCategoryInfo>{info}</BuildmenuCategoryInfo></Eco></BuildingFaction>"
        f"<BuildingConstructionGroup>{names}</BuildingConstructionGroup></BuildmenuFrame>"
    )
    return (
        f"<Properties>{menu}"
        f"<AssetCategoryNames><EcoWareProduction><Name>{CATEGORY_TEXT}</Name></EcoWareProduction></AssetCategoryNames>"
        "<DemandEfficiency><Ecos1><Granulate>20</Granulate><Tools>80</Tools></Ecos1></DemandEfficiency>"
        "<DemandColor><Granulate><Color>-2</Color></Granulate><Tools><Color>-1</Color></Tools></DemandColor>"
        "<ProductCategory><Tools><Category>Food</Category></Tools><Granulate><Category>Food</Category></Granulate></ProductCategory>"
        "<CategoryQuotes><Ecos1><Category>"
        "<Food><Citysize><Small><UpgradeQuote>80</UpgradeQuote></Small></Citysize><Needed>LevelMaintaining</Needed></Food>"
        "<Drink><Citysize /><Needed>NotNeeded</Needed></Drink>"
        "<Activity><Citysize /><Needed>UpgradeRelevant</Needed></Activity>"
        "</Category></Ecos1></CategoryQuotes>"
        "<Categories><Food><Demands><Item><Ware>Tools</Ware></Item></Demands></Food>"
        "<Activity><Demands><Item><Building>141</Building></Item><Item><Building>140</Building></Item></Demands></Activity></Categories>"
        "<ProductIconGUID><Tools><icon>500</icon></Tools><Granulate><icon>501</icon></Granulate></ProductIconGUID>"
        "<FertilityIconGUID><Soy><icon>600</icon></Soy></FertilityIconGUID>"
        "<ResourceIconGUID><Oil><icon>700</icon></Oil><Basalt><icon>701</icon></Basalt></ResourceIconGUID>"
        "<ResourceOrder><Item><Type>Basalt</Type></Item><Item><Type>Oil</Type></Item></ResourceOrder>"
        "<SortedLevels><Ecos1><levels><Item><ResidentCount>1</ResidentCount>"
        "<IntermediateLevel>Intermediate1</IntermediateLevel></Item><Item><ResidentCount>200</ResidentCount>"
        "<IntermediateLevel>Intermediate2</IntermediateLevel></Item></levels></Ecos1></SortedLevels></Properties>"
    )


def assets() -> str:
    cost = "<BuildCost><ResourceCost><Credits>300</Credits></ResourceCost><ProductCost><Tools>2500</Tools></ProductCost></BuildCost>"
    gated = "<BuildCost><NeedsIntermediatelevel>Intermediate2</NeedsIntermediatelevel></BuildCost>"
    farm = (
        "<WareProduction><Product>Granulate</Product></WareProduction>"
        "<Farm><FarmFieldGUID>9</FarmFieldGUID><FarmfieldCount>2</FarmfieldCount></Farm>"
        f"<Object><AssetCategory>{CATEGORY_GROUP}</AssetCategory></Object>"
        "<MaintenanceCost><ActiveCost>5</ActiveCost><ActiveEnergyCost>4096</ActiveEnergyCost></MaintenanceCost>"
        "<Hitpoints><MaxHitpoints>1000</MaxHitpoints></Hitpoints>"
    )
    works = (
        "<WareProduction><Product>Tools</Product></WareProduction>"
        "<Factory><RawMaterial1>Granulate</RawMaterial1><RawMaterial2>Tools</RawMaterial2></Factory>"
    )
    items = [
        _asset(100, "Warehouse", "<Building><BuildingType>Kontor</BuildingType></Building>"),
        _asset(101, "Warehouse"),
        _asset(102, "Warehouse", cost),
        _asset(200, "Harbour"),
        _asset(300, "Ornament", gated),
        _asset(301, "Ornament", gated),
        _asset(110, "FarmBuilding", farm),
        _asset(120, "FactoryBuilding", works),
        _asset(
            130,
            "ResidenceBuilding",
            "<ResidenceBuilding><MaxResidentCount>8</MaxResidentCount></ResidenceBuilding>"
            "<Hitpoints><MaxHitpoints>800</MaxHitpoints></Hitpoints>"
            "<Building><BuildingLevel>Ecos1</BuildingLevel></Building>",
        ),
        _asset(140, "PublicBuilding", "<Building><BuildingLevel>Ecos1</BuildingLevel></Building>"),
        _asset(141, "PublicBuilding", "<Building><BuildingLevel>Tycoons1</BuildingLevel></Building>"),
    ]
    category = (
        f"<Group><Name>EcoWareProduction</Name><GUID>{CATEGORY_GROUP}</GUID>"
        "<AssetCategory>EcoWareProduction</AssetCategory><GroupType>7</GroupType></Group>"
    )
    return f"<AssetList><Groups>{category}<Group><Name>g</Name><Assets>{''.join(items)}</Assets></Group></Groups></AssetList>"


def dialog(paths: list[str], structs: dict[str, int] | None = None) -> str:
    """A dialog whose windows are the paths (``A/B/C``), under a frame ``F``; ``structs``: path -> component."""
    root: dict = {}
    for path in paths:
        node = root
        for part in path.split("/"):
            node = node.setdefault(part, {})

    def write(name: str, children: dict, at: str) -> str:
        struct = (structs or {}).get(at)
        kind = "INSTANCE" if struct else "CARDLAYOUT" if name in ("TITLES", "PRODUCTION_LAYOUT") else "PANEL"
        ref = f"<STRUCTTEMPLATEREF>{struct}</STRUCTTEMPLATEREF>" if struct else ""
        inner = "".join(write(child, below, f"{at}/{child}" if at else child) for child, below in children.items())
        return f"<{kind}><PATHID>{name}</PATHID>{ref}{inner}</{kind}>"

    body = "".join(write(name, below, name) for name, below in root.items())
    return f"<FRAME><PATHID>F</PATHID>{body}</FRAME>"


_WAREHOUSE = (
    "<FRAME><PATHID>OBJECTMENU_WAREHOUSE</PATHID><PANEL><PATHID>WARES_PANEL</PATHID><PANEL><PATHID>WAREHOUSE_TABS"
    "</PATHID><EXTENT><TOP>442</TOP><HEIGHT>61</HEIGHT></EXTENT></PANEL></PANEL></FRAME>"
)


class CFakeGame:
    """The install on disk with the readers a plan needs."""

    def __init__(self, install: Path, has_addon: bool = False) -> None:
        root = install / "Data0"  # an archive folder, as an extracted install holds them
        paths = {
            "data/config/game/properties.xml": balancing(),
            "data/config/game/assets.xml": assets(),
            "data/config/gui/menudefinitions/__custom_windows.dlg": _COMPONENTS,
            "data/config/gui/menudefinitions/objectmenu_warehouse.dlg": _WAREHOUSE,
        }
        if has_addon:
            paths["addondata/config/balancing/addon_01_assets.xml"] = "<AssetList />"
        for name, text in paths.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        texts = root / "data/loca/eng/txt/gui.txt"
        texts.parent.mkdir(parents=True, exist_ok=True)
        texts.write_bytes(
            '# t\n11=Infrastructure\n12=Harbour\n110=Basalt works\n777=Production building\n1000543=Offline mode\n1002770=No elections\n1810000=<font color="F73939">\n1810002=<font color="20D224">\n1810006=<font color="F6D401">\n'.encode(
                "utf-16"
            )
        )
        self.m_tree = CSourceTree(install)
        self.m_files = files.COldGui(gametree.loose_tree(root))
        self.m_data = CGameData(self.m_files, self.m_tree)

    def plan(self, **state) -> SPlanInput:
        return SPlanInput(self.m_data, state_of(state), "ger")

    @staticmethod
    def parse(text: str) -> gui2070.SWidget:
        return gui2070.parse_widget_file(text.encode("utf-8"))


FONT_TABLE = """<Properties><DefaultValues><Fonts><LocaFont><German><KnownFonts>
<Item><FontName>Body</FontName><FontFamilyName>Test Sans</FontFamilyName><FontFileName>fonts/test.ttf</FontFileName>
<Flags>Relative;TextureFont;DefaultColor;Antialiasing</Flags><FontSize>20</FontSize></Item>
<Item><FontName>Head</FontName><FontFamilyName>Test Sans</FontFamilyName><FontFileName>fonts/test.ttf</FontFileName>
<Flags>Relative;Weight;Shadow</Flags><FontSize>30</FontSize><Weight>700</Weight></Item>
<Item><FontName>Lined</FontName><FontFamilyName>Test Sans</FontFamilyName><FontFileName>fonts/test.ttf</FontFileName>
<Flags>Relative;Outline</Flags><FontSize>10</FontSize><ShadowOffsetX>1</ShadowOffsetX><ShadowOffsetY>2</ShadowOffsetY>
<ShadowColor>-16777216</ShadowColor><OutlineBorderColor>-65536</OutlineBorderColor></Item>
<Item><FontName>System</FontName><FontFamilyName>Courier New</FontFamilyName><Flags>Weight</Flags>
<FontSize>14</FontSize></Item>
</KnownFonts></German></LocaFont></Fonts></DefaultValues></Properties>"""


def font_install(root: Path, sheet: str = "", font: bytes | None = None) -> files.COldGui:
    """An install with a font table (``Body`` 20, ``Head`` 30 bold with a shadow, ``Lined`` 10 with an outline and the
    shadow fields set, ``System`` without a file), its font file (``tests.fontfiles``: a cell of 1000 units to a
    1000-unit em, advances 650, the missing glyph 500) and a style sheet."""
    entries = {
        "data/config/texteditor/properties.xml": FONT_TABLE.encode("utf-8"),
        "data/loca/eng/fonts/test.ttf": fontfiles.truetype() if font is None else font,
        "data/config/gui/textstyles.css": sheet.encode("utf-8"),
    }
    for name, data in entries.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return files.COldGui(gametree.loose_tree(root))


def window(
    kind: str, name: str, left=0, top=0, width=100, height=40, body: str = "", events: dict | None = None
) -> str:
    """One widget of a dialog: its extent, further elements (``body``) and its event scripts (type -> Lua)."""
    scripts = "".join(
        f"<EVENT><TYPE>{kind_}</TYPE><SLOT>On{kind_}</SLOT><SCRIPT><![CDATA[{script}]]></SCRIPT></EVENT>"
        for kind_, script in (events or {}).items()
    )
    return (
        f"<{kind}><PATHID>{name}</PATHID><EXTENT><LEFT>{left}</LEFT><TOP>{top}</TOP><WIDTH>{width}</WIDTH>"
        f"<HEIGHT>{height}</HEIGHT></EXTENT>{body}<EVENTLIST>{scripts}</EVENTLIST></{kind}>"
    )


def sequence_xml(keys: list[tuple[float, dict]], markers: list[tuple[str, float, int]], duration: int = 1000) -> str:
    """A sequence file: keys of (time, property -> absolute value) and markers of (name, time, loop)."""
    frames = "".join(
        f"<keyframe><properties><time>{time}</time>"
        + "".join(f"<{p}><valuetype>1</valuetype><valueabs>{v}</valueabs></{p}>" for p, v in values.items())
        + "</properties><interpolation /></keyframe>"
        for time, values in keys
    )
    marks = "".join(f"<marker><name>{n}</name><time>{t}</time><loop>{loop}</loop></marker>" for n, t, loop in markers)
    return f"<sequence><duration>{duration}</duration><blocking>0</blocking><track>{frames}</track>{marks}</sequence>"


def played_dialog(root: Path, body: str, entries: dict[str, str] | None = None) -> tuple[files.COldGui, scene.SNode]:
    """A frame of ``body`` at 400 x 300 placed on that screen, over an install of ``entries`` (path -> text)."""
    for name, text in (entries or {}).items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    root.mkdir(parents=True, exist_ok=True)
    old = files.COldGui(gametree.loose_tree(root))
    frame = window("FRAME", "F", 0, 0, 400, 300, body)
    return old, scene.build(old, gui2070.parse_widget_file(frame.encode("utf-8")), "Normal", (400.0, 300.0))


def node_of(root: scene.SNode, name: str) -> scene.SNode:
    found = [node for node in root.walk() if node.widget.path_id == name]
    assert len(found) == 1, f"{name}: {len(found)} widgets"
    return found[0]


def find(widget: gui2070.SWidget, path: str) -> gui2070.SWidget:
    """The window of a filled dialog whose path ends in ``path``."""

    def walk(node, at):
        if at == path or at.endswith("/" + path):
            yield node
        for child in node.children:
            yield from walk(child, f"{at}/{child.path_id}")

    found = list(walk(widget, widget.path_id))
    assert len(found) == 1, f"{path}: {len(found)} windows"
    return found[0]


def values(fills, window: str, prop: str) -> list:
    return [item.value for item in fills if item.window == window and item.prop == prop]


def pick_at(root: scene.SNode, x: float, y: float) -> scene.SNode | None:
    return placed.pick(placed.frame_of(root), x, y)


DIALOG = """<FRAME><PATHID>TEST</PATHID><BACKGROUND>data/config/gui/backgrounds/frame.bkg</BACKGROUND>
<EXTENT><LEFT>10</LEFT><TOP>20</TOP><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT><VISIBLE>0</VISIBLE>
<BUTTON><PATHID>OK</PATHID><TEMPLATE_REF_ID>BTN</TEMPLATE_REF_ID><EXTENT><LEFT>2</LEFT><TOP>3</TOP></EXTENT>
<TEXTSETTING><TEXTGUID>5</TEXTGUID></TEXTSETTING></BUTTON>
<PANEL><PATHID>HIDDEN</PATHID><VISIBLE>0</VISIBLE><EXTENT><WIDTH>9</WIDTH><HEIGHT>9</HEIGHT></EXTENT></PANEL>
<BOXLAYOUT><PATHID>BOX</PATHID><XSPACE>4</XSPACE><YSPACE>6</YSPACE><LINE_ORDER>0</LINE_ORDER><LINECOLUMNCOUNT>2</LINECOLUMNCOUNT>
<EXTENT><LEFT>0</LEFT><TOP>100</TOP><WIDTH>200</WIDTH><HEIGHT>100</HEIGHT></EXTENT>
<PANEL><PATHID>A</PATHID><EXTENT><WIDTH>30</WIDTH><HEIGHT>10</HEIGHT></EXTENT></PANEL>
<PANEL><PATHID>B</PATHID><EXTENT><WIDTH>20</WIDTH><HEIGHT>12</HEIGHT></EXTENT></PANEL>
<PANEL><PATHID>C</PATHID><EXTENT><WIDTH>20</WIDTH><HEIGHT>8</HEIGHT></EXTENT></PANEL></BOXLAYOUT>
<CARDLAYOUT><PATHID>CARDS</PATHID><EXTENT><LEFT>300</LEFT><WIDTH>50</WIDTH><HEIGHT>50</HEIGHT></EXTENT>
<PANEL><PATHID>P1</PATHID></PANEL><PANEL><PATHID>P2</PATHID></PANEL></CARDLAYOUT></FRAME>"""
TEMPLATE = "<TEMPLATE><PATHID>BTN</PATHID><EXTENT><WIDTH>100</WIDTH><HEIGHT>20</HEIGHT></EXTENT></TEMPLATE>"


def tile_background(columns: int, rows: int, atlas: str = "data/graphics/ui/frame.png") -> str:
    """A state of ``columns`` x ``rows`` 8 x 8 tiles of the atlas; the middle row and column stretch."""
    cells = []
    for r in range(rows):
        for c in range(columns):
            flags = (4 if 0 < c < columns - 1 else 0) | (64 if 0 < r < rows - 1 else 0)
            cells.append(
                f"<i><LocalFileID>0</LocalFileID><tileX>{c * 8}</tileX><tileY>{r * 8}</tileY><tileWidth>8</tileWidth>"
                f"<tileHeight>8</tileHeight><flags>{flags}</flags><Width>0</Width><Height>0</Height></i>"
            )
    return (
        f"<BackgroundLayout><m_localIconFileMap><i>{atlas}</i></m_localIconFileMap><BackgroundInfo><i>"
        f"<LayoutName>Normal</LayoutName><flags>0</flags><m_XSize>{columns}</m_XSize><m_YSize>{rows}</m_YSize>"
        "<m_Color_H>0</m_Color_H><m_Color_S>1</m_Color_S><m_Color_V>1</m_Color_V><m_Color_A>1</m_Color_A>"
        "<ClientAreaOffsets><left>5</left><top>6</top><right>5</right><bottom>4</bottom></ClientAreaOffsets>"
        f"<m_StencilIconGUID>-1</m_StencilIconGUID><IconList>{''.join(cells)}</IconList></i></BackgroundInfo>"
        "</BackgroundLayout>"
    )


BG2 = (  # 1701's spelling: arrays as i0000, i0001 ...
    "<BackgroundDefinitions><arraysize>1</arraysize><i0000><LayoutName>EmptyLayout</LayoutName><flags>0</flags>"
    "<m_XSize>1</m_XSize><m_YSize>1</m_YSize><m_Color>-1</m_Color><ClientAreaOffsets><left>0</left><top>0</top>"
    "<right>0</right><bottom>0</bottom></ClientAreaOffsets><IconList><arraysize>2</arraysize>"
    "<i0000><FileID>7</FileID><IconIndex>5</IconIndex><flags>0</flags><Width>0</Width><Height>0</Height></i0000>"
    "<i0001><FileID>1023</FileID><IconIndex>65535</IconIndex><flags>32</flags><Width>0</Width><Height>0</Height></i0001>"
    "</IconList></i0000></BackgroundDefinitions>"
)
ICON_MAP = (
    "<IconFileMap><IconFile><IconFileID>7</IconFileID><IconFilename>data/graphics/ui/icons.tga</IconFilename>"
    "<IconWidth>16</IconWidth><IconHeight>16</IconHeight><IsGameIcon>1</IsGameIcon></IconFile></IconFileMap>"
)


STYLED = """<FRAME><PATHID>STYLED</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<BUTTON><PATHID>GO</PATHID><BACKGROUND>data/config/gui/backgrounds/button.bkg</BACKGROUND><COLOR>HSV;0;100;50</COLOR>
<COLOROPERATION>3</COLOROPERATION><ICONGUID>100</ICONGUID><ICONSPACE><ICONLEFT>4</ICONLEFT><ICONTOP>2</ICONTOP>
<ICONWIDTH>0</ICONWIDTH><ICONHEIGHT>0</ICONHEIGHT></ICONSPACE><EXTENT><WIDTH>120</WIDTH><HEIGHT>30</HEIGHT></EXTENT>
<TEXTSETTING><TEXTGUID>6</TEXTGUID><FONT>Headlines</FONT>
<TEXTCOLOR>Blueish</TEXTCOLOR><MOUSEOVERTEXTCOLOR>16711680</MOUSEOVERTEXTCOLOR></TEXTSETTING></BUTTON>
<PANEL><PATHID>GROWS</PATHID><AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>1</AUTOSIZEORIENTATION>
<PADDINGBOTTOM>5</PADDINGBOTTOM><MAXSIZE>0; 60</MAXSIZE><EXTENT><TOP>100</TOP><WIDTH>50</WIDTH><HEIGHT>10</HEIGHT></EXTENT>
<PANEL><PATHID>IN</PATHID><EXTENT><TOP>20</TOP><WIDTH>10</WIDTH><HEIGHT>20</HEIGHT></EXTENT></PANEL></PANEL>
<LABEL><PATHID>STRETCHED</PATHID><ICONGUID>100</ICONGUID><ICONSTRETCH>1</ICONSTRETCH>
<EXTENT><TOP>200</TOP><WIDTH>40</WIDTH><HEIGHT>40</HEIGHT></EXTENT></LABEL></FRAME>"""
PROPERTIES = """<Properties><DefaultValues><Colors><KnownColors><Item><Color>-16776961</Color><ColorName>Blueish</ColorName>
</Item></KnownColors></Colors><Fonts><LocaFont><German><KnownFonts><Item><FontName>Headlines</FontName>
<FontFamilyName>MagistralTT Bold</FontFamilyName><FontFileName>fonts/MGS65__U.TTF</FontFileName><FontSize>22</FontSize>
<Weight>600</Weight></Item></KnownFonts></German></LocaFont></Fonts></DefaultValues></Properties>"""
ICONS = "<Icons><i><GUID>100</GUID><Icons><i><IconFileID>7</IconFileID><IconIndex>3</IconIndex></i></Icons></i></Icons>"


def button_background() -> str:
    """Two states of one 8 x 8 tile: at rest, and the hover state tinted light blue (the menu bar's highlight)."""
    states = []
    for name, (h, s) in (("Normal", (0, 1)), ("Normal+MouseOver", (200, 0.2))):
        states.append(
            f"<i><LayoutName>{name}</LayoutName><flags>0</flags><m_XSize>1</m_XSize><m_YSize>1</m_YSize>"
            f"<m_Color_H>{h}</m_Color_H><m_Color_S>{s}</m_Color_S><m_Color_V>1</m_Color_V><m_Color_A>1</m_Color_A>"
            "<IconList><i><LocalFileID>0</LocalFileID><tileX>0</tileX><tileY>0</tileY><tileWidth>8</tileWidth>"
            "<tileHeight>8</tileHeight><flags>68</flags><Width>0</Width><Height>0</Height></i></IconList></i>"
        )
    return ("<BackgroundLayout><m_localIconFileMap><i>data/graphics/ui/button.png</i></m_localIconFileMap>"
            f"<BackgroundInfo>{''.join(states)}</BackgroundInfo></BackgroundLayout>")  # fmt: skip


def placed_nodes(tmp_path: Path, dialog: str, extra: dict | None = None, **options) -> dict[str, scene.SNode]:
    for name, text in {"menudefinitions/one.dlg": dialog, **(extra or {})}.items():
        path = tmp_path / "game" / GUI / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    old = files.COldGui(gametree.loose_tree(tmp_path / "game"))
    return {n.name: n for n in scene.build(old, old.dialog(GUI + "menudefinitions/one.dlg"), **options).walk()}


def middle_of(root: scene.SNode, name: str) -> tuple[float, float]:
    """The point in the middle of the node ``name``, where a test points the mouse."""
    x, y, width, height = node_of(root, name).rect
    return x + width / 2, y + height / 2
