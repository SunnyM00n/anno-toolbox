"""The scene plans over synthetic assets: the construction menu's categories and their buttons, a field an asset
leaves out shown empty, a reference to another asset left to a placeholder, and the object menus' objects."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import gamedata, gameplans, listlayout, previewdefaults

MENU, DATA, CATEGORIES, BUTTONS, IMAGE, SECONDARY, ICON, TEXT, HEAD, SUB, TIP, GUID = range(0x21000001, 0x2100000D)
HEADER, REPAIR, TIP_ID, CONTEXT = range(0x2100000D, 0x21000011)
NAMES = {MENU: "ConstructionMenuData", DATA: "ConstructionData", CATEGORIES: "CategoryBuildingsData",
         BUTTONS: "BuildingsBtns", IMAGE: "CategoryImage", SECONDARY: "SecondaryIcon", ICON: "Icon", TEXT: "Text",
         HEAD: "Headline", SUB: "SubHeadline", TIP: "InfotipGUID", GUID: "Guid", HEADER: "HeaderData",
         REPAIR: "Repair_Btn", TIP_ID: "InfoTipID", CONTEXT: "Context"}  # fmt: skip
KINDS = {"ConstructionMenuData": "child", "ConstructionData": "child", "CategoryBuildingsData": "array",
         "BuildingsBtns": "array"}  # fmt: skip
NAME_LINE, CATEGORY_LINE = -6900000000000000011, -6900000000000000012
TEXTS = {"english": {NAME_LINE: "Porridge Stand", CATEGORY_LINE: "Kitchen"}}


def _category(guid: int, buildings: tuple[int, ...], extra: str = "") -> str:
    items = "".join(f"<Item><Building>{b}</Building></Item>" for b in buildings)
    return (f"<Asset><Template>ConstructionCategory</Template><Values><Standard><GUID>{guid}</GUID>{extra}"
            f"</Standard><ConstructionCategory><BuildingList>{items}</BuildingList>"
            f"<CategoryIcon>{700 if guid == 410 else guid}</CategoryIcon>"
            f"{'' if guid == 410 else '<SecondaryIcon>701</SecondaryIcon>'}</ConstructionCategory></Values></Asset>")  # fmt: skip


def _icon(guid: int, path: str) -> str:
    return (f"<Asset><Template>Icon</Template><Values><Standard><GUID>{guid}</GUID>"
            f"<IconFilename>{path}</IconFilename></Standard></Values></Asset>")  # fmt: skip


def _building(guid: int, has_category_line: bool = True) -> str:
    category = f"<Building><BuildingCategoryName>{CATEGORY_LINE}</BuildingCategoryName></Building>"
    return (f"<Asset><Template>FactoryBuilding7</Template><Values><Standard><GUID>{guid}</GUID>"
            f"<IconFilename>data/ui/b{guid}.png</IconFilename></Standard>{category if has_category_line else ''}"
            f"<Text><OasisId>{NAME_LINE}</OasisId></Text></Values></Asset>")  # fmt: skip


MENU_ASSET = ("<Asset><Template>ConstructionMenu</Template><Values><Standard><GUID>400</GUID></Standard>"
              "<ConstructionMenu><LinearBuildingsMenu><Roman><NeedCategories>"
              "<Item><TierCategory>411</TierCategory></Item><Item><TierCategory>412</TierCategory></Item>"
              "</NeedCategories><InfrastructureCategory>410</InfrastructureCategory><MaterialCategory>413"
              "</MaterialCategory></Roman></LinearBuildingsMenu></ConstructionMenu></Values></Asset>")  # fmt: skip
ASSETS = {
    400: MENU_ASSET,
    410: _category(410, (501, 502)),
    411: _category(411, (503,), "<IconFilename>data/ui/tier1.png</IconFilename>"),
    412: _category(412, (), "<IconFilename>data/ui/tier2.png</IconFilename>"),
    413: _category(413, (501,)),
    700: _icon(700, "data/ui/crane.png"),
    701: _icon(701, "data/ui/numeric_1.png"),
    **{guid: _building(guid) for guid in (501, 502, 503)},
    3192: _building(3192),
    3145: _building(3145, has_category_line=False),
}


def _game(scene: str) -> gamedata.CGameData:
    game = gamedata.CGameData(gamedata.CAssets.from_xml(ASSETS, lambda _language: TEXTS["english"]),
                              gamedata.CFieldTable(NAMES), KINDS)  # fmt: skip
    game.m_scene, game.m_defaults = scene, previewdefaults.SDefaults()
    return game


def _key(*ids: int) -> str:
    return "/".join(["constructionmenuscene", "10000002", *(f"{i:08x}" for i in ids)])


def _om_key(scene: str, *ids: int) -> str:
    return "/".join([scene, "10000002", *(f"{i:08x}" for i in ids)])


def _element(i: int) -> int:
    return listlayout.ELEMENT + i


def test_the_construction_menu_lists_its_regions_categories_infrastructure_first():
    game = _game("constructionmenuscene")
    categories = _key(MENU, DATA, CATEGORIES)
    assert game.elements(categories) == [(410, ""), (411, ""), (412, "")]  # not the material pins
    assert game.resolve(_key(MENU, DATA, CATEGORIES, _element(0), IMAGE), "picture").value == "data/ui/crane.png"
    assert game.resolve(_key(MENU, DATA, CATEGORIES, _element(1), IMAGE), "picture").value == "data/ui/tier1.png"
    buttons = _key(MENU, DATA, CATEGORIES, _element(0), BUTTONS)
    assert (
        game.elements(buttons) == [(501, ""), (502, "")]
        and game.count(_key(MENU, DATA, CATEGORIES, _element(2), BUTTONS)) is None
    )
    assert game.resolve(f"{buttons}/{_element(1):08x}/{ICON:08x}", "picture").value == "data/ui/b502.png"


def test_the_construction_menus_pin_groups_and_ornament_categories_are_its_regions():
    menu = ("<Asset><Template>ConstructionMenu</Template><Values><Standard><GUID>400</GUID></Standard>"
            "<ConstructionMenu><PinButtons><Roman><PinGroupLeft>410</PinGroupLeft><MaterialPinGroup>413"
            "</MaterialPinGroup><PinGroupRight>412</PinGroupRight></Roman></PinButtons><OrnamentsMenu><Roman>"
            "<SortingMode><OrnamentsCategory><Content>411</Content></OrnamentsCategory></SortingMode></Roman>"
            "</OrnamentsMenu></ConstructionMenu></Values></Asset>")  # fmt: skip
    game = gamedata.CGameData(gamedata.CAssets.from_xml({**ASSETS, 400: menu}), gamedata.CFieldTable(NAMES), KINDS)
    game.m_scene, game.m_defaults = "constructionmenuscene", previewdefaults.SDefaults()
    plan = gameplans.plan_for(game.m_scene)
    ctx = SimpleNamespace(config=400, node=(400, ""))
    for names, buildings in ((["PinSlots_Left"], [501, 502]), (["PinSlots_Center"], [501]),
                             (["PinSlots_Right"], [])):  # fmt: skip
        assert gameplans.list_query(plan, names)(game, ctx) == [(guid, "") for guid in buildings], names
    assert gameplans.list_query(plan, ["OrnamentsData", "CategoryBuildingsData"])(game, ctx) == [(411, "")]


def test_a_field_the_asset_leaves_out_shows_empty_where_its_template_has_it():
    game = _game("constructionmenuscene")
    tier = game.resolve(_key(MENU, DATA, CATEGORIES, _element(1), SECONDARY), "picture")
    assert tier.value == "data/ui/numeric_1.png"
    infrastructure = game.resolve(_key(MENU, DATA, CATEGORIES, _element(0), SECONDARY), "picture")
    assert infrastructure.value == "" and infrastructure.origin.endswith("none")  # the game shows no tier number
    assert game.resolve_left_out(501, "SecondaryIcon", "picture") is None  # no asset of its template holds the field
    assert game.resolve_left_out(410, "SecondaryIcon", "bool") is None  # a flag or a number is never made empty


def test_a_reference_to_another_asset_is_not_the_nodes_name():
    game = _game("constructionmenuscene")
    button = f"{_key(MENU, DATA, CATEGORIES, _element(0), BUTTONS)}/{_element(0):08x}"
    assert game.resolve(f"{button}/{TIP:08x}", "value") is None  # an info tip's GUID: a placeholder stays
    assert gamedata._leaf_kind("refguid", "value") == "guid"


def test_every_object_menu_shows_the_object_chosen_for_its_kind():
    assert gameplans._selected(_game("omproductionscene"), None) == [(previewdefaults.PRODUCTION, "")]
    assert gameplans._selected(_game("omresidencescene"), None) == [(previewdefaults.RESIDENCE, "")]
    assert gameplans._selected(_game("omkontorwarehousescene"), None) == []  # no warehouse known: not the jeweller's
    warehouse = _game("omkontorwarehousescene")
    warehouse.m_defaults = previewdefaults.SDefaults(kinds={"Warehouse": [3310, 3311]})
    assert gameplans._selected(warehouse, None) == [(3310, "")]  # the install's first (plainest) warehouse
    warehouse.m_defaults.menu_objects["Warehouse"] = 3311
    assert gameplans._selected(warehouse, None) == [(3311, "")]  # the one chosen in the Preview settings
    assert gameplans._selected(_game("quicktoolsscene"), None) == []  # a scene no selection opens
    assert [gameplans.menu_of(kind) for kind in ("Kontor", "Warehouse", "Note", "[NONE]")] == [
        "Warehouse", "Warehouse", None, None
    ]  # fmt: skip
    game = _game("omproductionscene")
    head, sub = (_om_key("omproductionscene", HEADER, part, TEXT) for part in (HEAD, SUB))
    assert game.resolve(head, "text").value == "Porridge Stand" and game.resolve(sub, "text").value == "Kitchen"
    guid = _om_key("omproductionscene", HEADER, GUID)
    assert game.resolve(guid, "number") is None  # not one of the paths that show the object
    shown = _om_key("omproductionscene", HEADER, CONTEXT, GUID)
    assert game.resolve(shown, "number") is None  # only the header's info corner names the object's GUID
    assert gamedata._leaf_kind("infotipguid", "bool") is None  # a reference to another asset says nothing


def test_an_object_menus_buttons_and_widget_files_do_not_show_the_objects_name():
    game = _game("omproductionscene")
    scene = "omproductionscene"
    assert game.resolve(_om_key(scene, REPAIR, TEXT), "text") is None  # a button's caption is not the building's name
    own = "/".join([f"{scene}:4cf3e780", f"{HEAD:08x}", f"{TEXT:08x}"])  # a widget file's own property
    assert game.walk(own).node is None and game.resolve(own, "text") is None
    assert gamedata._leaf_kind("infotipid", "long") is None  # no description for a name that only holds the word
    assert gamedata._leaf_kind("infotipalignment", "long") is None
    assert gamedata._leaf_kind("iconinuse", "picture") is None
    assert gamedata._leaf_kind("headericon", "picture") == "picture"
    for other in ("dlcicon", "jumptobuttonicon", "unlockfeatureicon"):
        assert gamedata._leaf_kind(other, "picture") is None, other  # not the building's own icon


def test_the_sub_headline_of_an_object_without_a_category_is_empty():
    game = _game("omresidencescene")
    found = game.resolve(_om_key("omresidencescene", HEADER, SUB, TEXT), "text")
    assert found.value == "" and found.origin.endswith("none")  # not the building's name a second time
    assert game.resolve(_om_key("omresidencescene", HEADER, HEAD, TEXT), "text").value == "Porridge Stand"


PAUSE = {
    "SceneData": 0x22000001, "ButtonListData": 0x22000002, "Button": 0x22000003, "Data": 0x22000004,
    "TextData": 0x22000005, "Text": 0x22000006,
}  # fmt: skip
PAUSE_LINES = {-6900000000000000021: "Resume Game", -6900000000000000022: "Options Menu"}
PAUSE_ASSET = (
    "<Asset><Template>PauseMenuScene</Template><Values><Standard><GUID>600</GUID></Standard><PauseMenuScene>"
    "<PauseMenuButtons>"
    "<Item><Text>-6900000000000000021</Text><InputMask>Gamepad</InputMask></Item>"
    "<Item><ButtonType>ResumeGame</ButtonType><Text>-6900000000000000021</Text>"
    "<InputMask>MouseKeyboard;Gamepad</InputMask></Item>"
    "<Item><ButtonType>Options</ButtonType><Text>-6900000000000000022</Text>"
    "<InputMask>MouseKeyboard;Gamepad</InputMask></Item>"
    "<Item><ButtonType>UbisoftConnect</ButtonType><InputMask>MouseKeyboard;Gamepad</InputMask></Item>"
    "<Item><ButtonType>Surrender</ButtonType><Text>-6900000000000000021</Text>"
    "<InputMask>MouseKeyboard;Gamepad</InputMask></Item>"
    "</PauseMenuButtons></PauseMenuScene></Values></Asset>"
)
PAUSE_PATH = ("SceneData", "ButtonListData", "Button", "Data", "TextData", "Text")


def _pause_game() -> gamedata.CGameData:
    names = {uid: name for name, uid in PAUSE.items()}
    kinds = {"SceneData": "child", "ButtonListData": "array", "Button": "child", "Data": "child", "TextData": "child"}
    game = gamedata.CGameData(gamedata.CAssets.from_xml({600: PAUSE_ASSET}, lambda _language: PAUSE_LINES),
                              gamedata.CFieldTable(names), kinds)  # fmt: skip
    game.m_scene, game.m_defaults = "gamepausescene", previewdefaults.SDefaults()
    return game


def _pause_key(*names: str, element: int | None = None) -> str:
    ids = [PAUSE[name] for name in names[:2]]
    if element is not None:
        ids.append(_element(element))
    ids += [PAUSE[name] for name in names[2:]]
    return "/".join(["gamepausescene", "10000002", *(f"{i:08x}" for i in ids)])


def test_the_pause_menu_lists_the_buttons_the_players_device_shows_and_not_the_surrender_button():
    game = _pause_game()
    buttons = _pause_key("SceneData", "ButtonListData")
    assert game.elements(buttons) == [
        (600, f"Values/PauseMenuScene/PauseMenuButtons/Item[{i}]") for i in (2, 3, 4)
    ]  # not the gamepad's first item, not Surrender
    game.m_defaults = previewdefaults.SDefaults(input="gamepad")
    game.m_lists.clear()
    assert len(game.elements(buttons)) == 4  # the gamepad shows its first item too, still not Surrender


def test_a_buttons_text_id_is_its_line_whether_or_not_the_binding_names_a_type():
    game = _pause_game()
    first, second = _pause_key(*PAUSE_PATH, element=0), _pause_key(*PAUSE_PATH, element=1)
    assert game.resolve(first, "text").value == "Resume Game"
    assert game.resolve(second, "value").value == "Options Menu"  # a target of no declared type: a text id is certain
    assert game._typed("1234", "value") is None  # a plain number is not taken for a text


def test_a_button_without_a_text_shows_none_where_another_button_has_one():
    game = _pause_game()
    found = game.resolve(_pause_key(*PAUSE_PATH, element=2), "text")  # Ubisoft Connect: the game shows an empty label
    assert found is not None and found.value == "" and found.origin.endswith("none")


FOOTER = {"SceneData": 0x24000001, "OMBaseData": 0x24000002, "FooterData": 0x24000003,
          "MaintenanceArray": 0x24000004, "IconText": 0x24000005, "Icon": 0x24000006, "OMProductionData": 0x24000007,
          "ProductionData": 0x24000008, "ArrayByProducts": 0x24000009, "OutputData": 0x2400000A}  # fmt: skip


def _factory_game(guid: int) -> gamedata.CGameData:
    item = "<Item><Product>{}</Product><Amount>1</Amount></Item>"
    factory = ("<Asset><Template>Production</Template><Values><Standard><GUID>10</GUID></Standard>"
               f"<Maintenance><Maintenances>{item.format(20)}{item.format(21)}</Maintenances></Maintenance>"
               f"<FactoryBase><FactoryInputs>{item.format(22)}</FactoryInputs>"
               f"<FactoryOutputs>{item.format(23)}</FactoryOutputs></FactoryBase></Values></Asset>")  # fmt: skip
    idle = ("<Asset><Template>Production</Template><Values><Standard><GUID>11</GUID></Standard><FactoryBase/>"
            "</Values></Asset>")  # fmt: skip
    goods = {
        g: f"<Asset><Template>Product</Template><Values><Standard><GUID>{g}</GUID><IconFilename>data/ui/{g}.png"
        "</IconFilename></Standard></Values></Asset>"
        for g in (20, 21, 22, 23)
    }
    names = {uid: name for name, uid in FOOTER.items()}
    kinds = dict.fromkeys(
        ("SceneData", "OMBaseData", "FooterData", "IconText", "OMProductionData", "OutputData"), "child"
    )
    kinds |= {"ProductionData": "child", "MaintenanceArray": "array", "ArrayByProducts": "array"}
    game = gamedata.CGameData(gamedata.CAssets.from_xml({10: factory, 11: idle, **goods}), gamedata.CFieldTable(names),
                              kinds)  # fmt: skip
    game.m_scene = "omproductionscene"
    game.m_defaults = previewdefaults.SDefaults(menu_objects={"Production": guid})
    return game


def _factory_key(*names: str, element: tuple[int, int] | None = None) -> str:
    ids = [FOOTER[name] for name in names]
    if element is not None:
        ids.insert(element[0], _element(element[1]))
    return "/".join(["omproductionscene", "10000002", *(f"{i:08x}" for i in ids)])


def test_an_object_menus_footer_and_goods_come_from_the_asset():
    game = _factory_game(10)
    footer = _factory_key("SceneData", "OMBaseData", "FooterData", "MaintenanceArray")
    assert game.count(footer) == 2
    icon = _factory_key("SceneData", "OMBaseData", "FooterData", "MaintenanceArray", "IconText", "Icon", element=(4, 1))
    assert game.resolve(icon, "picture").value == "data/ui/21.png"
    inputs = _factory_key("SceneData", "OMProductionData", "ProductionData", "ProductionData")
    assert game.elements(inputs) == [(22, "")]
    assert game.resolve(f"{inputs}/{_element(0):08x}/{FOOTER['Icon']:08x}", "picture").value == "data/ui/22.png"
    output = _factory_key("SceneData", "OMProductionData", "ProductionData", "OutputData", "Icon")
    assert game.resolve(output, "picture").value == "data/ui/23.png"


def test_an_asset_without_goods_has_empty_lists_and_no_object_none():
    game = _factory_game(11)
    for names in (("SceneData", "OMBaseData", "FooterData", "MaintenanceArray"),
                  ("SceneData", "OMProductionData", "ProductionData", "ArrayByProducts")):  # fmt: skip
        assert game.count(_factory_key(*names)) == 0  # empty in the game, not three made-up rows
    gone = _factory_game(99)  # no such asset: nothing is known
    assert gone.count(_factory_key("SceneData", "OMBaseData", "FooterData", "MaintenanceArray")) is None


OPTIONS = {"SceneData": 0x23000001, "OptionsData": 0x23000002, "Entries": 0x23000003, "TextLabelID": 0x23000004,
           "InfoPanelData": 0x23000005, "InfoText": 0x23000006, "SubHeadlineText": 0x23000007,
           "BenchmarkBtnData": 0x23000008, "Text": 0x23000009}  # fmt: skip
LABEL_LINE, INFO_LINE = -6900000000000000031, -6900000000000000032


def _options_game() -> gamedata.CGameData:
    entry = ("<Item><Element><Template>{}</Template><Values><X><{}>{}</{}></X></Values></Element>"
             "<InfoPanelHeadline>{}</InfoPanelHeadline><InfoPanelDescription>{}</InfoPanelDescription></Item>")  # fmt: skip
    page = ("<Asset><Template>SettingsMenu</Template><Values><Standard><GUID>801</GUID><Name>Display</Name>"
            "</Standard><SettingsMenu><Elements>"
            + entry.format("OptionHeadline", "Headline", LABEL_LINE, "Headline", LABEL_LINE, INFO_LINE)
            + entry.format("OptionSlider", "SliderHeadline", LABEL_LINE, "SliderHeadline", LABEL_LINE, INFO_LINE)
            + "</Elements></SettingsMenu></Values></Asset>")  # fmt: skip
    scene = ("<Asset><Template>OptionsScene</Template><Values><Standard><GUID>800</GUID></Standard><OptionsScene>"
             "<OptionsPages><Item><SettingsMenu>801</SettingsMenu></Item></OptionsPages></OptionsScene></Values></Asset>")  # fmt: skip
    lines = {LABEL_LINE: "Resolution", INFO_LINE: "The picture's size."}
    game = gamedata.CGameData(gamedata.CAssets.from_xml({800: scene, 801: page}, lambda _language: lines),
                              gamedata.CFieldTable({uid: name for name, uid in OPTIONS.items()}),
                              {"SceneData": "child", "OptionsData": "child", "Entries": "array"})  # fmt: skip
    game.m_scene, game.m_defaults = "optionsscene", previewdefaults.SDefaults()
    return game


def _options_key(*names: str, element: int | None = None) -> str:
    ids = [OPTIONS[name] for name in names]
    if element is not None:
        ids.insert(3 if len(ids) > 3 else len(ids), _element(element))
    return "/".join(["optionsscene", "10000002", *(f"{i:08x}" for i in ids)])


def test_an_options_entry_names_its_class_and_gives_its_labels_text_id():
    game = _options_game()
    first, second = (_options_key("SceneData", "OptionsData", "Entries", element=i) for i in (0, 1))
    assert game.class_of(first) == "rdgs.COptionsCategoryHeadline"
    assert game.class_of(second) == "rdgs.COptionsElementSlider"
    label = f"{second}/{OPTIONS['TextLabelID']:08x}"
    assert game.resolve(label, "loca").value == f"{LABEL_LINE & 0xFFFFFFFFFFFFFFFF:016X}"  # for a LocalizationId
    assert game.resolve(label, "text").value == "Resolution"
    info = _options_key("SceneData", "OptionsData", "InfoPanelData", "InfoText")
    assert game.resolve(info, "long").value == "The picture's size."
    button = _options_key("SceneData", "OptionsData", "BenchmarkBtnData", "Text")
    assert game.resolve(button, "text") is None  # not the page's name


def test_the_explainer_popup_shows_the_first_popups_topic_pictures_and_speaker():
    topic, text = -6900000000000000041, -6900000000000000042
    popup = ("<Asset><Template>ExplainerPopup</Template><Values><Standard><GUID>950</GUID></Standard>"
             f"<ExplainerPopup><Topic>{topic}</Topic><Participant>951</Participant><Content>"
             f"<Item><Image>data/ui/a.png</Image><Description>{text}</Description></Item></Content>"
             "</ExplainerPopup></Values></Asset>")  # fmt: skip
    speaker = ("<Asset><Template>Participant</Template><Values><Standard><GUID>951</GUID>"
               "<IconFilename>data/ui/portrait.png</IconFilename></Standard></Values></Asset>")  # fmt: skip
    ids = {name: 0x25000001 + i for i, name in enumerate(("SceneData", "Content", "Image", "Header", "Text",
                                                          "Portrait", "Model2D"))}  # fmt: skip
    game = gamedata.CGameData(gamedata.CAssets.from_xml({950: popup, 951: speaker},
                                                        lambda _language: {topic: "Needs", text: "Optional."}),
                              gamedata.CFieldTable({uid: name for name, uid in ids.items()}), {})  # fmt: skip
    game.m_scene, game.m_defaults = "explainerpopupscene", previewdefaults.SDefaults()

    def key(*names: str, is_element: bool = False) -> str:
        found = [ids[name] for name in names]
        if is_element:
            found.insert(2, _element(0))
        return "/".join(["explainerpopupscene", "10000002", *(f"{i:08x}" for i in found)])

    assert game.resolve(key("SceneData", "Header", "Text"), "text").value == "Needs"
    assert game.resolve(key("SceneData", "Portrait", "Model2D"), "picture").value == "data/ui/portrait.png"
    assert game.count(key("SceneData", "Content")) == 1
    assert game.resolve(key("SceneData", "Content", "Image", is_element=True), "picture").value == "data/ui/a.png"


def test_a_menu_whose_config_has_no_scene_in_its_name_finds_it():
    asset = ("<Asset><Template>ObjectmenuAqueduct</Template><Values><Standard><GUID>700</GUID></Standard>"
             "</Values></Asset>")  # fmt: skip
    game = gamedata.CGameData(gamedata.CAssets.from_xml({700: asset}), gamedata.CFieldTable({}), {})
    game.m_scene = "omaqueductscene"
    assert game._config(gameplans.plan_for("omaqueductscene")) == 700
