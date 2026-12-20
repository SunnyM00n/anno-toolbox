"""How the game picks a scene's data from its assets, per scene: which assets a list of the scene's data object
holds (the quick tools' pinned buttons, the religion scene's patrons, the options pages), which asset a child object
stands for (the patron shown), and the asset fields some data fields are named differently from.

``plan_for(scene)`` is a scene's ``SPlan``; ``gamedata`` walks a path with it. Each rule and where it was read:
docs/ui/117/game-data.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from types import SimpleNamespace

REGIONS = ("Roman", "Celtic", "Egyptian")
Node = tuple[int, str]  # an asset and a path inside its values ("" for the asset itself), what a path stands on


@dataclass(frozen=True)
class SPlan:
    """One scene. ``config``: its config asset's template (empty: the one named like the scene); ``extra``: more
    config templates whose fields answer by name; ``lists``: an array field -> its elements; ``objects``: a child
    object field -> the node it stands for; ``aliases``: a data field -> the asset field (a path) that holds it."""

    config: str = ""
    extra: tuple[str, ...] = ()
    lists: dict[str, Callable] = field(default_factory=dict)
    objects: dict[str, Callable] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)
    main: Callable | None = None  # the object the whole scene shows (an object menu's building)
    classes: dict[str, Callable] = field(default_factory=dict)  # a child object field -> its data class's name
    own: tuple[str, ...] = ()  # the field paths under ``main`` that show its name, icon or GUID (dotted ends)
    holders: tuple[str, ...] = ()  # ``objects`` whose nested fields do not show the node's name (as under ``main``)
    blank: tuple[str, ...] = ()  # the field paths under ``main`` that are empty where it holds no value
    empties: tuple[str, ...] = ()  # the ``lists`` that are empty where the asset holds no element (not made up)
    # fields (dotted ends) the game holds off or empty here: a flag reads False, an ``...Icon`` reads ""
    off: tuple[str, ...] = ()


def config_template(scene: str) -> str:
    """The template of the config asset a scene file reads (``quicktoolsscene`` -> ``QuickToolsScene``,
    ``omproductionscene`` -> ``ObjectmenuProductionScene``), compared without case."""
    stem = scene.lower()
    if stem.startswith("om") and not stem.startswith("omni"):
        stem = "objectmenu" + stem[2:]
    return stem


def region_of(game) -> str:
    name = getattr(game.m_defaults, "region_name", None)
    found = name() if callable(name) else "Roman"
    return found if found in REGIONS else "Roman"


def _guids(values) -> list[Node]:
    return [(int(value), "") for value in values if value and value.strip().isdigit()]


def _first_of(template: str, path: str) -> Callable:
    """The GUIDs a template's first asset names under ``path`` (an ElementTree path below the asset)."""

    def query(game, _ctx) -> list[Node]:
        found = game.m_assets.by_template(template)
        element = game.m_assets.element(found[0]) if found else None
        return _guids(x.text for x in element.findall(path)) if element is not None else []

    return query


def _sub(path: str) -> Callable:
    """The items under ``path`` of the node the path stands on (a patron's effect milestones)."""

    def query(game, ctx) -> list[Node]:
        guid, base = ctx.node or (None, "")
        element = game.m_assets.element(guid)
        if element is None:
            return []
        at = f"{base}/{path}" if base else f"Values/*/{path}"
        return [(guid, f"{at}[{i + 1}]") for i in range(len(element.findall(at)))]

    return query


def _pinned(game, ctx) -> list[Node]:
    """The quick tools wheel: the config asset's pinned buttons of the player's region."""
    element = game.m_assets.element(ctx.config)
    found = element.find(f"Values/*/PinsPerRegion/{region_of(game)}") if element is not None else None
    return _guids(x.text for x in found.iter("Asset")) if found is not None else []


def _options_pages(game, ctx) -> list[Node]:
    """The options pages the player's input shows (``VisibleWithDevice``: the gamepad's controls page is not shown
    with mouse and keyboard, so the game's tab bar holds 7)."""
    element = game.m_assets.element(ctx.config)
    device = "MouseKeyboard" if getattr(game.m_defaults, "input", "mouse") == "mouse" else "Gamepad"
    pages = _guids(x.text for x in element.iter("SettingsMenu")) if element is not None else []
    return [page for page in pages if device in (_page_devices(game, page[0]) or device).split(";")]


def _open_page(game, ctx) -> list[Node]:
    """The options page shown: the one Play mode selected (``TabsData.SelectedTabID``, an index into the tabs), else
    the first, as the game opens the scene."""
    pages = _options_pages(game, ctx)
    chosen = chosen_value(game, "TabsData.SelectedTabID")
    i = chosen if isinstance(chosen, int) and not isinstance(chosen, bool) and 0 <= chosen < len(pages) else 0
    return pages[i : i + 1]


def _page_class(game, ctx) -> str:
    """The data class of the options page shown: ``OptionsData`` is typed generic page or controls page, and the
    one page asset with a ``Type`` (``ControlsMK``, no entries of its own) is the controls page [I]."""
    page = game.m_assets.element(ctx.node[0]) if ctx.node else None
    kind = page.findtext("Values/SettingsMenu/Type") if page is not None else None
    return "rdgs.CControlOptionsPageData" if (kind or "").startswith("Controls") else "rdgs.CGenericOptionsPageData"


def _entry_class(game, ctx) -> str | None:
    """The data class of an options entry, by the template its ``Element`` names."""
    guid, base = ctx.node or (None, "")
    element = game.m_assets.element(guid)
    template = element.findtext(f"{base}/Element/Template") if element is not None and base else None
    return OPTION_CLASSES.get(template or "")


def chosen_value(game, field: str):
    """What Play mode chose for a field of the open scene's data object (named by its last fields), None if nothing;
    what asked is dropped when such a choice is made (``playstate.choice_tokens``)."""
    note = getattr(game, "m_note", None)
    if note is not None:
        from .playstate import TOKEN

        note((TOKEN, f"tail:{field.rpartition('.')[2]}"))
    values = getattr(getattr(game, "m_play", None), "values", None) or {}
    return next(
        (value for k, value in values.items() if k.startswith(f"{game.m_scene}.") and k.endswith(f".{field}")), None
    )


def _page_devices(game, guid: int) -> str:
    page = game.m_assets.element(guid)
    return (page.findtext("Values/SettingsMenu/VisibleWithDevice") or "") if page is not None else ""


def _option_entries(game, ctx) -> list[Node]:
    """An options page's entries as the PC shows them: its ``Elements`` without those hidden on the PC."""
    guid, _ = ctx.node or (None, "")
    element = game.m_assets.element(guid)
    items = element.findall("Values/SettingsMenu/Elements/Item") if element is not None else []
    at = "Values/SettingsMenu/Elements/Item"
    return [(guid, f"{at}[{i + 1}]") for i, it in enumerate(items) if "PC" not in (it.findtext("HideOnPlatform") or "")]


def _categories(game, ctx) -> list[Node]:
    """The construction menu's categories of the player's region (``LinearBuildingsMenu``): its infrastructure
    category first, then its need categories, as the game showed them (2026-11-23)."""
    element = game.m_assets.element(ctx.config)
    menu = element.find(f"Values/*/LinearBuildingsMenu/{region_of(game)}") if element is not None else None
    if menu is None:
        return []
    return _guids(
        [menu.findtext("InfrastructureCategory")] + [x.text for x in menu.findall("NeedCategories/Item/TierCategory")]
    )


def _pins(group: str) -> Callable:
    """The buildings of a pin group of the player's region (``PinButtons/<region>/<group>``, a construction
    category)."""

    def query(game, ctx) -> list[Node]:
        element = game.m_assets.element(ctx.config)
        found = element.findtext(f"Values/*/PinButtons/{region_of(game)}/{group}") if element is not None else None
        category = _guids([found])
        return _category_buildings(game, SimpleNamespace(node=category[0])) if category else []

    return query


def _ornament_categories(game, ctx) -> list[Node]:
    """The ornament menu's categories of the player's region (``OrnamentsMenu/<region>/SortingMode``)."""
    element = game.m_assets.element(ctx.config)
    at = f"Values/*/OrnamentsMenu/{region_of(game)}/SortingMode/OrnamentsCategory/Content"
    return _guids(x.text for x in element.findall(at)) if element is not None else []


def _category_buildings(game, ctx) -> list[Node]:
    """A construction category's buttons: its ``BuildingList``, in order."""
    element = game.m_assets.element(ctx.node[0]) if ctx.node else None
    found = element.findall("Values/ConstructionCategory/BuildingList/Item/Building") if element is not None else []
    return _guids(x.text for x in found)


def _device_of(game) -> str:
    """The input mask word of the player's device (an ``InputMask`` lists the devices that show an entry)."""
    return "MouseKeyboard" if getattr(game.m_defaults, "input", "mouse") == "mouse" else "Gamepad"


def _pause_buttons(game, ctx) -> list[Node]:
    """The pause menu's buttons the player's device shows (``PauseMenuButtons``, in order). ``Surrender`` is left
    out: the running game's single-player scenes show no such button [I]."""
    element = game.m_assets.element(ctx.config)
    at = "Values/PauseMenuScene/PauseMenuButtons/Item"
    items = element.findall(at) if element is not None else []
    device = _device_of(game)
    return [
        (ctx.config, f"{at}[{i + 1}]")
        for i, item in enumerate(items)
        if device in (item.findtext("InputMask") or device).split(";") and item.findtext("ButtonType") != "Surrender"
    ]


def _maintenance(game, ctx) -> list[Node] | None:
    """The upkeep items of the node's asset (``Maintenance/Maintenances``), None without an asset."""
    if not ctx.node:
        return None
    guid = ctx.node[0]
    element = game.m_assets.element(guid)
    if element is None:
        return None
    at = "Values/Maintenance/Maintenances/Item"
    return [(guid, f"{at}[{i + 1}]") for i in range(len(element.findall(at)))]


def _goods(list_path: str, begin: int = 0, end: int | None = None) -> Callable:
    """The goods a production asset names in a ``FactoryBase`` list (``begin`` to ``end``), each element the product's
    asset; None without an asset."""

    def query(game, ctx) -> list[Node] | None:
        element = game.m_assets.element(ctx.node[0]) if ctx.node else None
        if element is None:
            return None
        found = element.findall(f"Values/FactoryBase/{list_path}/Item/Product")
        return _guids(x.text for x in found)[begin:end]

    return query


def _first(query: Callable) -> Callable:
    def one(game, ctx) -> list[Node]:
        return query(game, ctx)[:1]

    return one


PATRONS = _first_of("ReligionBalancing", "Values/ReligionBalancing/Patrons/Item/PatronAsset")
PATRON_FIELDS = {
    "DeityName": "PatronName", "SelectedDeityName": "PatronName", "EquippedDeityName": "PatronName",
    "DeityDescription": "PatronDescription", "DeityArtwork": "PortraitBig", "DeityArtworkOLD": "PortraitBig",
    "DeityBackground": "PortraitBackground", "DeityBackgroundOLD": "PortraitBackground",
    "DeityPortrait": "PortraitSmall", "DominantPatronPortrait": "PortraitBig",
    "DominantPatronBackground": "PortraitBackground", "DominantPatronHeader": "PatronName",
    "FirstEffectName": "LocalEffects/Item[1]/Title", "SecondEffectName": "LocalEffects/Item[2]/Title",
    "FirstEffectDescription": "LocalEffects/Item[1]/Description",
    "SecondEffectDescription": "LocalEffects/Item[2]/Description",
    "GlobalEffectTitle": "DominantEffects/Item[1]/Title",
    "GlobalEffectDescription": "DominantEffects/Item[1]/Description",
    "DominanceThreshold": "DominantPatronThreshold", "ShrineThreshold": "ShrineTreshold",
    "UnlockDevotion": "Devotion",
    # run-time values: the first milestone's devotion stands for a patron's belief [I]
    "GlobalDeityBelief": "LocalEffects/Item[1]/Milestones/Item[1]/Devotion",
    "GlobalDeityBeliefString": "LocalEffects/Item[1]/Milestones/Item[1]/Devotion",
    "CurrentBelief": "LocalEffects/Item[1]/Milestones/Item[1]/Devotion",
    "CurrentDevotion": "LocalEffects/Item[1]/Milestones/Item[1]/Devotion",
}  # fmt: skip

_HEADLINES = ("Headline", "ComboboxHeadline", "ToggleHeadline", "SliderHeadline", "ButtonHeadline", "TextInputHeadline")
_OPTION_HEADLINE = "|".join(f"Element/Values/*/{headline}" for headline in _HEADLINES)
OPTION_FIELDS = {
    "Text": _OPTION_HEADLINE,
    "TextLabelID": _OPTION_HEADLINE,
    "Icon": "Element/Values/*/Icon",
    "ButtonText": "Element/Values/*/ButtonText",
    "CurrentValue": "Element/Values/*/Entries/Item[1]/Text|Element/Values/*/ActivatedText",
    "Header": "InfoPanelHeadline", "SubHeader": "InfoPanelDescription",
    # the info panel's data (``COptionsInfoPanelData``)
    "Image": "InfoPanelImage/PC/Image", "SubHeadlineText": "InfoPanelHeadline", "InfoText": "InfoPanelDescription",
}  # fmt: skip
# an options entry's data class by its ``Element/Template`` (the type files' ``COptions...`` classes). A combobox is
# shown by the dropdown button [I]: no child of the entry's loader reads a combobox's ``ComboboxData``
OPTION_CLASSES = {
    "OptionHeadline": "rdgs.COptionsCategoryHeadline",
    "OptionIconHeadline": "rdgs.COptionsCategoryIconHeadline",
    "OptionSeparator": "rdgs.COptionsCategorySeparator",
    "OptionCombobox": "rdgs.COptionsElementDropdownButton",
    "OptionSlider": "rdgs.COptionsElementSlider",
    "OptionToggle": "rdgs.COptionsElementSwitchChoice",
    "OptionButton": "rdgs.COptionsElementButton",
}

PLANS: dict[str, SPlan] = {
    "quicktoolsscene": SPlan(lists={"QuicktoolsArray": _pinned}),
    "religionscene": SPlan(
        extra=("ReligionBalancing",),
        lists={
            "DeityWheelArray": PATRONS,
            "ArrayRanking": PATRONS,
            "ArrayPins": _sub("LocalEffects/Item[1]/Milestones/Item"),
        },  # fmt: skip
        objects={
            "LocalOverview": _first(PATRONS),
            "DeitySelection": _first(PATRONS),
            "GlobalOverview": _first(PATRONS),
        },  # fmt: skip
        aliases=PATRON_FIELDS,
    ),
    "optionsscene": SPlan(
        lists={"TabsBtnsList": _options_pages, "OptionsData.Entries": _option_entries},
        # the info panel shows the focused entry: the first, as a group's first is selected [I]. The game's field
        # table also names it ``InoPanelData``
        objects={
            "OptionsData": _open_page,
            "InfoPanelData": _first(_option_entries),
            "InoPanelData": _first(_option_entries),
        },
        aliases=OPTION_FIELDS,
        classes={"OptionsData": _page_class, "Entries[]": _entry_class},
        holders=("OptionsData",),  # the page's popups and buttons have texts of their own, not the page's name
    ),
}
PLANS["constructionmenuscene"] = SPlan(
    config="ConstructionMenu",
    lists={
        "ConstructionData.CategoryBuildingsData": _categories,
        "OrnamentsData.CategoryBuildingsData": _ornament_categories,
        "BuildingsBtns": _category_buildings,
        "PinSlots_Left": _pins("PinGroupLeft"),
        "PinSlots_Center": _pins("MaterialPinGroup"),
        "PinSlots_Right": _pins("PinGroupRight"),
    },
    aliases={"CategoryImage": "CategoryIcon"},  # an Icon asset's GUID, or the category itself (its portrait)
    # a pin holds a building: its loader shows the building button, never the unit's (the game's recordings)
    classes={"PinnedObject": lambda _game, _ctx: "rdgs.CConstructionMenuEntryBtnData"},
    # recorded buttons never hold the preview style (``IsGood``); the lists are the player's region's own
    # no favourite, reward, news or DLC mark: nothing is marked in a new game [I]
    off=tuple(f"AdditionalElements.{name}" for name in
              ("IsGood", "IsWrongRegion", "IsFavorite", "IsNew", "IsConnectReward", "DLCIcon")),
)  # fmt: skip
PLANS["gamepausescene"] = SPlan(
    config="PauseMenuScene",
    lists={"ButtonListData": _pause_buttons},
    aliases={"TextData": "Text", "VerticalSpacer": "AddGap"},
)
# the first popup asset [I]; its portrait is the participant's own picture
PLANS["explainerpopupscene"] = SPlan(
    config="ExplainerPopup",
    lists={"Content": _sub("Content/Item")},
    aliases={"Header": "Topic", "Model2D": "Participant"},
)
EMPTY = SPlan()


# the game's own table: the object menu scene a selected object of the player's opens, by the object's
# ``Selection/GUIType`` (read from update 3.0, 2026-11-16; docs/ui/117/game-data.md "Object menus")
MENU_KINDS = {
    "omaqueductscene": "Aqueduct", "omblueprintscene": "Blueprint", "omcityinstitutionscene": "CityInstitution",
    "omdefensivebuildingscene": "Defensive", "omdepotscene": "Depot", "omdrainagescene": "Drainage",
    "omgenericscene": "Generic", "omgovernorvillascene": "Villa", "omguesthousescene": "Guesthouse",
    "omkontorwarehousescene": "Warehouse", "omlandunitscene": "LandUnit", "omlighthousescene": "Lighthouse",
    "ommonumenteventscene": "MonumentEvent", "ommonumentscene": "Monument", "ommusichallscene": "MusicHall",
    "omnarrativeruinsscene": "Ruin", "omproductionscene": "Production", "ompublicservicescene": "PublicService",
    "omrecruitmentscene": "Recruitment", "omreligionscene": "Religion", "omresidencescene": "Residence",
    "omsettlementrightsscene": "SettlementRights", "omshipunitscene": "ShipUnit", "omslotbuildingscene": "Slot",
    "omtradepierscene": "TradePier",
}  # fmt: skip


ALSO_OPENS = {"Kontor": "Warehouse"}  # a kind that opens the same menu as another (the harbour's warehouse)


def menu_kind(scene: str) -> str | None:
    """The ``Selection/GUIType`` of the objects whose menu the scene is, None for a scene no selection opens."""
    return MENU_KINDS.get(scene.lower())


def menu_of(kind: str) -> str | None:
    """The kind whose menu an object of ``kind`` opens (``Kontor`` -> ``Warehouse``), None for no menu."""
    kind = ALSO_OPENS.get(kind, kind)
    return kind if kind in MENU_KINDS.values() else None


def _first_product(game, ctx) -> list[Node]:
    """A production's output good (``CProductionGoodsData.OutputData``)."""
    return _goods("FactoryOutputs", 0, 1)(game, ctx) or []


def _selected(game, _ctx) -> list[Node]:
    """An object menu's object: the one the Preview settings chose for the scene's kind of object
    (``previewdefaults.SDefaults.menu_object``)."""
    kind = menu_kind(game.m_scene)
    pick = getattr(game.m_defaults, "menu_object", None)
    guid = pick(kind) if kind and callable(pick) else 0
    return [(int(guid), "")] if isinstance(guid, int | str) and guid else []


# the header's second line is the building's category under its name (the game's object menus, 2026-11-23), empty for
# an object without one. Only these paths show the object itself [I]: its buttons, tabs and goods have their own names
OBJECT_MENU = SPlan(
    main=_selected,
    lists={
        "FooterData.MaintenanceArray": _maintenance,
        "ProductionData.ProductionData": _goods("FactoryInputs"),  # the output stands apart, in ``OutputData``
        "ProductionData.ArrayByProducts": _goods("FactoryOutputs", 1),
    },
    empties=("FooterData.MaintenanceArray", "ProductionData.ProductionData", "ProductionData.ArrayByProducts"),
    objects={"OutputData": _first_product},
    aliases={"SubHeadline": "BuildingCategoryName", "IconText": "Product"},
    own=(
        "HeaderData.Headline.Text",
        "HeaderData.Header_Icon",
        "HeaderData.InfoCornerEntryPoint.EntryPointData.Context.Guid",
        "OverviewData.Icon",
        "OMGenericData.GenericIcon",
        "OMDefensiveBuildingData.BuildingIcon",
    ),
    blank=("HeaderData.SubHeadline.Text",),
)


def plan_for(scene: str) -> SPlan:
    """A scene's plan; an object menu (``om...scene``) shows the preview's selected object."""
    low = scene.lower()
    found = PLANS.get(low)
    if found is None and low.startswith("om") and low.endswith("scene"):
        return OBJECT_MENU
    return found or EMPTY


def list_query(plan: SPlan, names: list[str]) -> Callable | None:
    """The query of the array a path ends at: a plan names it by its field, or by the field with the ones above it
    (``OptionsData.Entries``), the longest that matches."""
    for count in range(len(names), 0, -1):
        found = plan.lists.get(".".join(names[-count:]))
        if found is not None:
            return found
    return None
