"""The fill plan of the production object menu (``objectmenu_manufactory``): the building's name and icon, its card of
raw materials, the product, the gear wheels and the action buttons (docs/ui/2070/object-menus-1.md).

``fill`` is the entry; the selected building comes from the state, everything else about it from its asset.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...sources.assetdb import SAsset, optional_int
from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, placeholder, shown
from .planinput import SPlanInput

SIMPLE, SINGLE, TWO = "PRODUCTION_SIMPLE_RESOURCE", "PRODUCTION_SINGLE_RESOURCE", "PRODUCTION_TWO_RESOURCES"
CARDS = "PRODUCTION_LAYOUT"
LARGE_BOX = "LARGE_ACTION_BUTTON_BOX"
HEAD_BOX = "HEAD_RIGHT_BOX"
PAUSE = "STOPPRODUCTION"
PAUSE_SIGN = 2600100  # the icon the dialog stores on that button


@dataclass(frozen=True)
class _SRecipe:
    product: str  # the product it makes, "" none
    materials: tuple[str, ...]
    fields: int  # farm fields it can have, 0 for no farm


def _recipe(asset: SAsset) -> _SRecipe:
    materials = tuple(
        str(name) for name in (asset.get("Factory/RawMaterial1"), asset.get("Factory/RawMaterial2")) if name
    )
    farm = asset.get("Farm/FarmFieldGUID")
    return _SRecipe(
        str(asset.get("WareProduction/Product") or ""),
        materials,
        optional_int(asset.get("Farm/FarmfieldCount"), 0) if farm else 0,
    )


def _head(plan: SPlanInput, guid: int) -> list[SFill]:
    category = plan.data.category_text(guid)
    return [
        plan.data_text("NAME", guid, "the building's name"),
        SFill("MANUFACTORY_OBJECT_BUTTON", "ICONGUID", guid, ESource.GAME_DATA, GAME_RULE, "the building's icon"),
        placeholder("CATEGORY", "TEXT", "[ASSET_CATEGORY_NAME]: the asset has no named category")
        if category is None
        else plan.data_text("CATEGORY", category, "[ASSET_CATEGORY_NAME]: the asset's category group names it [I]"),
    ]


def _ware(plan: SPlanInput, window: str, product: str) -> list[SFill]:
    """A ``WARE_PRODUCTION`` instance showing a good: the card of goods and its icon on both goods buttons [F]."""
    icon = plan.data.icons["ProductIconGUID"].get(product)
    out = [SFill(f"{window}/WARE_TYPE", "CARD", "WARE", ESource.STORED, FILES, "the model's SelectWare")]
    if icon is None:
        return [*out, placeholder(f"{window}/WARE_TYPE/WARE/WARE_BUTTON", "ICONGUID", f"no icon for {product}")]
    out.append(
        SFill(f"{window}/WARE_TYPE/WARE/WARE_BUTTON", "ICONGUID", icon, ESource.GAME_DATA, GAME_RULE, "ProductIconGUID")
    )
    return out


def _fields(plan: SPlanInput, window: str, count: int) -> list[SFill]:
    """A farm's raw material slot: the field button with the placed and the possible fields."""
    card = f"{window}/WARE_TYPE"
    value = f"{card}/FARM_FIELD_BUTTON/AMOUNT_VALUE"
    out = [SFill(card, "CARD", "FARM_FIELD_BUTTON", ESource.STORED, INFERRED, "a farm shows its fields")]
    placed = plan.state.farm_fields
    if placed is None:
        return [*out, placeholder(value, "TEXT", "the fields placed")]
    text = f"{plan.number(placed)}/{plan.number(count)}"
    if placed == count:
        text = f"<positivevaluedark>{text}</positivevaluedark>"
    out.append(SFill(value, "TEXT", text, plan.state.source, FILES, "the model's UpdateAmountText"))
    return out


def _inputs(plan: SPlanInput, recipe: _SRecipe) -> list[SFill]:
    """The card of the raw materials [I]: by the farm's fields or the number of raw materials."""
    if recipe.fields:
        card, slots = SINGLE, (("", recipe.fields),)
    elif len(recipe.materials) >= 2:
        card, slots = TWO, tuple((name, 0) for name in recipe.materials[:2])
    elif recipe.materials:
        card, slots = SINGLE, ((recipe.materials[0], 0),)
    else:
        card, slots = SIMPLE, ()
    out = [SFill(CARDS, "CARD", card, ESource.GAME_DATA, INFERRED, "by the building's raw materials")]
    for index, (name, count) in enumerate(slots, 1):
        window = f"{card}/RESOURCE_{index}"
        out += _fields(plan, window, count) if count else _ware(plan, window, name)
        if not count:
            amount = f"{window}/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_VALUE"
            out.append(placeholder(amount, "TEXT", "the raw material in the building"))
    return out


def _product(plan: SPlanInput, recipe: _SRecipe) -> list[SFill]:
    out = [shown("PRODUCT", True, ESource.GAME_DATA, INFERRED, "a building that makes goods")]
    out += _ware(plan, "PRODUCT", recipe.product)
    value = "PRODUCT/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_VALUE"
    amount = plan.state.product_amount
    out.append(plan.from_state(value, amount, None if amount is None else plan.number(amount), "the stored goods"))
    bar = "PRODUCT/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_BAR"
    if amount == 0:  # nothing stored fills no share of any storage
        out.append(SFill(bar, "CURRENTVALUE", 0, plan.state.source, INFERRED, "an empty storage"))
    else:
        out.append(placeholder(bar, "CURRENTVALUE", "the storage's fill"))
    return out


def _state_flag(plan: SPlanInput, window: str, flag: bool | None, note: str) -> SFill:
    """A button the code shows by a flag of the state; the dialog's own value where the state does not say [I]."""
    if flag is None:
        return placeholder(window, "VISIBLE", note)
    return SFill(window, "VISIBLE", flag, plan.state.source, INFERRED, note)


def _usable(plan: SPlanInput, window: str, flag: bool | None, note: str) -> SFill:
    """An ability button the code greys while it cannot be used (a screenshot of the game shows both greyed); the dialog's own
    state where the state does not say [I]."""
    if flag is None:
        return placeholder(window, "STATE", note)
    return SFill(window, "STATE", "Normal" if flag else "Normal+Disabled", plan.state.source, INFERRED, note)


def _pause(plan: SPlanInput) -> SFill:
    """The stop button draws its pause sign only while production is stopped: a screenshot of a running building
    shows the ring and the efficiency alone [I]."""
    if plan.state.is_paused is None:
        return placeholder(PAUSE, "ICONGUID", "whether production is stopped")
    sign = PAUSE_SIGN if plan.state.is_paused else -1
    return SFill(PAUSE, "ICONGUID", sign, plan.state.source, INFERRED, "the pause sign shows while stopped")


def _parts(plan: SPlanInput, recipe: _SRecipe) -> list[SFill]:
    farm = bool(recipe.fields)
    out = [
        shown("BG_GEARWHEELS", True, ESource.GAME_DATA, INFERRED, "a building that makes goods turns its wheels"),
        shown("BG_TURBINE", False, ESource.GAME_DATA, INFERRED, "the turbine belongs to power plants"),
        shown("PRODUCT_SIMPLE", False, ESource.GAME_DATA, INFERRED, "the product shows in PRODUCT"),
        shown(f"{HEAD_BOX}/BUILD_FARMFIELD", farm, ESource.GAME_DATA, INFERRED, "only a farm has fields"),
        _state_flag(plan, f"{HEAD_BOX}/RELOCATE_BUILDING", plan.state.can_relocate, "a building the player may move"),
        shown(f"{LARGE_BOX}/AFFOREST_VERY_LARGE", False, ESource.STORED, INFERRED, "the larger size is not seen"),
        shown(f"{LARGE_BOX}/INSTANT_PICKUP_VERY_LARGE", False, ESource.STORED, INFERRED, "the larger size is not seen"),
        shown(f"{LARGE_BOX}/AFFOREST_LARGE", farm, ESource.GAME_DATA, INFERRED, "it places a farm's fields"),
        placeholder(f"{LARGE_BOX}/INSTANT_PICKUP_LARGE", "VISIBLE", "whether the pickup ability is there"),
        placeholder(f"{LARGE_BOX}/INSTANT_PICKUP_LARGE/COOLDOWN", "VISIBLE", "a running cooldown"),
        _usable(plan, f"{LARGE_BOX}/AFFOREST_LARGE", plan.state.can_afforest, "the afforest ability is usable"),
        _usable(plan, f"{LARGE_BOX}/INSTANT_PICKUP_LARGE", plan.state.can_pick_up, "the pickup ability is usable"),
    ]
    out.append(_pause(plan))
    efficiency = plan.state.efficiency
    text = None if efficiency is None else f"{plan.number(efficiency)}%"
    out.append(plan.from_state("PRODUCTION_EFFICIENCY", efficiency, text, "[SEL_BUILDING_EFFICIENCY]"))
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    guid = plan.state.selected
    asset = plan.data.asset(guid) if guid is not None else None
    if guid is None or asset is None:
        return [placeholder("NAME", "TEXT", "no building is selected (state field 'selected')")]
    recipe = _recipe(asset)
    fills = [*_head(plan, guid), *_inputs(plan, recipe), *_parts(plan, recipe)]
    if recipe.product:
        fills += _product(plan, recipe)
    return fills
