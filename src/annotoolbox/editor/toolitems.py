"""The island editor's commands as plain data: every command with the place it lives in (``HOMES``), what each needs,
and the games and extensions an item rests on (``items_for``). ``desktoptools`` draws the palette and the tool
options, ``desktopmenus`` the menus. No Qt. The homes (docs/apps/island-editor.md, "Layout"): PALETTE
(``at``: the tool), OPTIONS (``at``: the tools whose row shows it), VIEWPORT, MENU (``at``: the menu path) and BAR
(a menu entry the shell's command bar shows too, by its key).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..infra.i18n import N_
from ..islandkit.cellbrush import AREA_KINDS
from ..islandkit.islandgrids import ZONES
from ..islandkit.tintbrush import PRESETS
from ..suite.apps import features
from .modes import BRUSHES, TOOLS

PALETTE, OPTIONS, VIEWPORT, MENU, BAR = "palette", "options", "viewport", "menu", "bar"
HOMES = (PALETTE, OPTIONS, VIEWPORT, MENU, BAR)

# What an item needs before it is enabled (``available``): the island's state, or a tool its mode offers.
NEEDS = (
    "",  # always
    "island",  # an island is open
    "editable",  # ... and not view only
    "undo",
    "redo",
    "buildable",  # its edits can be built into a mod
    "selection",  # an object is selected (and editable)
    "river_point",  # a river point is selected (water tool)
    "slots",  # the slot check applies (an island built for 117)
    "brush",  # a brush tool is offered
    "kind117",  # a vanilla 117 island (how it is saved)
    "sea_mirror",  # the island's sea draws a mirror of the scene (the 2070, 1404 and 1701 seas)
    "game_sky",  # the game look draws a visible sky, haze and clouds (117's)
    "game_occlusion",  # the game look makes an ambient occlusion (1800's and 2205's)
    "game_foam",  # the game look's sea has a coast foam to leave out (117's)
    *TOOLS,
)


@dataclass(frozen=True)
class SItem:
    """One command: a button, a toggle, a number field, a combo box or a text field, with its home."""

    id: str
    label: str
    icon: str = ""
    kind: str = "button"  # button | toggle | spin | combo | text
    requirement: str = ""
    tip: str = ""
    home: str = MENU
    at: tuple[str, ...] = ()  # PALETTE, OPTIONS: the tools it shows with; MENU, BAR: the menu's path
    min_value: float = 0
    max_value: float = 0
    step: float = 1
    value: float = 0
    decimals: int = 0
    choices: tuple[str, ...] = ()


def _palette(tool: str, label: str, icon: str, tip: str) -> SItem:
    return SItem(f"pick_{tool}", label, icon, "toggle", tool, tip, PALETTE, (tool,))


def _option(id, label, icon, tools, requirement="", tip="") -> SItem:
    """A button of the tool options: a toggle for a tool's variant (``tool_*``, ``gizmo_*``), else a plain button."""
    kind = "toggle" if id.startswith(("tool_", "gizmo_")) else "button"
    return SItem(id, label, icon, kind, requirement, tip, OPTIONS, tools)


def _field(id, label, tools, span, value, requirement, tip="", decimals=0) -> SItem:
    """A number field over ``span`` (lowest, highest, step) in the tool options."""
    lowest, highest, step = span
    return SItem(id, label, "", "spin", requirement, tip, OPTIONS, tools, lowest, highest, step, value, decimals)


def _combo(id, label, tools, requirement, tip, choices) -> SItem:
    return SItem(id, label, "", "combo", requirement, tip, OPTIONS, tools, choices=choices)


def _menu(id, label, icon, path, requirement="", tip="", kind="button", home=MENU) -> SItem:
    return SItem(id, label, icon, kind, requirement, tip, home, path)


# The palette, in the order of the column; the key of each tool is ``modes.TOOL_LETTERS``.
_TOOL_BUTTONS = (
    _palette("select", N_("islands.select"), "select", N_("islands.select_move_objects_s")),
    _palette("place", N_("islands.place"), "place", N_("islands.place_picked_model_ground_turn")),
    _palette("height", N_("islands.height"), "raise", N_("islands.tool_tip.height")),
    _palette("paint", N_("islands.paint"), "paint", N_("islands.paint_grounds_materials_p")),
    _palette("forest", N_("islands.layer_forest"), "plant", N_("islands.tool_tip.forest")),
    _palette("spray", N_("islands.spray_model"), "spray", N_("islands.spray_picked_model_over_ground")),
    _palette("water", N_("islands.rivers_lakes"), "water", N_("islands.rivers_points_lakes_levels_l")),
    _palette("blocker", N_("islands.path_blockers"), "block", N_("islands.paint_cells_units_cannot_walk")),
    _palette("active", N_("islands.active_map"), "cell_on", N_("islands.active_map_draw_8_tile")),
    _palette("surf", N_("islands.surf"), "surf_on", N_("islands.sea_map_set_coast_waves")),
)

_HEIGHT, _FOREST, _BLOCKER, _ACTIVE, _SURF = ("height",), ("forest",), ("blocker",), ("active",), ("surf",)
_SELECT = ("select",)

_OPTION_ITEMS = (
    # Select: the gizmo, then what acts on the selection
    _option("gizmo_move", N_("islands.move"), "move", _SELECT, "editable", N_("islands.move_along_axis_over_ground")),
    _option("gizmo_turn", N_("islands.turn"), "turn", _SELECT, "editable", N_("islands.turn_about_vertical_e")),
    _option("gizmo_tilt", N_("islands.tilt"), "tilt", _SELECT, "editable", N_("islands.tilt_about_models_own_axes")),
    _option("gizmo_scale", N_("islands.scale"), "scale", _SELECT, "editable", N_("islands.scale_r_prop_per_axis")),
    _option("delete", N_("common.delete"), "delete", _SELECT, "selection", N_("islands.delete_selection_del")),
    _option(
        "duplicate",
        N_("islands.duplicate"),
        "duplicate",
        _SELECT,
        "selection",
        N_("islands.duplicate_selection_ctrl_plus_d"),
    ),
    _option("focus", N_("islands.focus"), "focus", _SELECT, "selection", N_("islands.fly_camera_selection_f")),
    _option("deselect", N_("islands.de_select"), "deselect", _SELECT, "island", N_("islands.select_nothing_esc")),
    # Place
    _option("models", N_("islands.object_groups"), "models", ("place",), "island", N_("islands.model_library")),
    # Height: the brushes, then the relief
    _option("tool_raise", N_("islands.raise"), "raise", _HEIGHT, "height", N_("islands.height_brush_raise_h")),
    _option("tool_lower", N_("islands.lower"), "lower", _HEIGHT, "height", N_("islands.height_brush_lower_h")),
    _option(
        "tool_flatten",
        N_("islands.flatten"),
        "flatten",
        _HEIGHT,
        "height",
        N_("islands.height_brush_flatten_where_stroke"),
    ),
    _option("tool_smooth", N_("islands.smooth"), "smooth", _HEIGHT, "height", N_("islands.height_brush_smooth_h")),
    _option("tool_noise", N_("islands.noise"), "noise", _HEIGHT, "height", N_("islands.height_brush_rough_up_ground")),
    _option(
        "tool_terrace", N_("islands.terrace"), "terrace", _HEIGHT, "height", N_("islands.height_brush_pull_ground_onto")
    ),
    _option("tool_ramp", N_("islands.ramp"), "ramp", _HEIGHT, "height", N_("islands.height_brush_drag_one_point")),
    _option(
        "tool_despike",
        N_("islands.spike_removal"),
        "despike",
        _HEIGHT,
        "height",
        N_("islands.height_brush_level_single_corners"),
    ),
    # Paint
    _option(
        "materials",
        N_("islands.material_gallery"),
        "materials",
        ("paint",),
        "island",
        N_("islands.ground_materials_game_they_come"),
    ),
    # Forest
    _option("tool_plant", N_("islands.plant_forest"), "plant", _FOREST, "forest", N_("islands.plant_forest_tiles_t")),
    _option("tool_clear", N_("islands.clear_forest"), "clear", _FOREST, "forest", N_("islands.clear_forest_tiles_t")),
    # Water
    _option(
        "point_delete",
        N_("islands.delete_point"),
        "point_delete",
        ("water",),
        "river_point",
        N_("islands.remove_river_point_del"),
    ),
    _option(
        "point_insert",
        N_("islands.insert_point"),
        "point_insert",
        ("water",),
        "river_point",
        N_("islands.insert_point_after_ctrl_plus"),
    ),
    # Path blockers
    _option(
        "tool_block",
        N_("islands.block_path"),
        "block",
        _BLOCKER,
        "blocker",
        N_("islands.paint_cells_units_cannot_walk"),
    ),
    _option("tool_free", N_("islands.free_path"), "free", _BLOCKER, "blocker", N_("islands.clear_blocked_cells_b")),
    # Active map: the cells, the ford, the construction area, the herds, the environment zone and the tint
    _option(
        "tool_cell_on", N_("islands.draw_cells"), "cell_on", _ACTIVE, "active", N_("islands.active_map_draw_8_tile")
    ),
    _option(
        "tool_cell_off",
        N_("islands.erase_cells"),
        "cell_off",
        _ACTIVE,
        "active",
        N_("islands.active_map_erase_cells_g"),
    ),
    _option(
        "tool_ford_on", N_("islands.lay_ford"), "ford_on", _ACTIVE, "active", N_("islands.ford_lay_fords_river_tiles")
    ),
    _option("tool_ford_off", N_("islands.erase_ford"), "ford_off", _ACTIVE, "active", N_("islands.ford_erase_fords_g")),
    _option(
        "tool_area_on",
        N_("islands.add_area"),
        "cell_on",
        _ACTIVE,
        "active",
        N_("islands.construction_area_add_tiles_g"),
    ),
    _option(
        "tool_area_off",
        N_("islands.remove_area"),
        "cell_off",
        _ACTIVE,
        "active",
        N_("islands.construction_area_remove_tiles_g"),
    ),
    _option(
        "tool_areakind",
        N_("islands.paint_area_id"),
        "zone",
        _ACTIVE,
        "active",
        N_("islands.construction_area_paint_chosen_id"),
    ),
    _combo(
        "areakind",
        N_("islands.area_id"),
        _ACTIVE,
        "active",
        N_("islands.id_islands_other_area_brush"),
        tuple(name for _id, name in AREA_KINDS),
    ),
    _option(
        "tool_herd_on", N_("islands.add_herds"), "cell_on", _ACTIVE, "active", N_("islands.herd_area_add_tiles_herds")
    ),
    _option(
        "tool_herd_off",
        N_("islands.remove_herds"),
        "cell_off",
        _ACTIVE,
        "active",
        N_("islands.herd_area_remove_tiles_herds"),
    ),
    _option(
        "tool_zone", N_("islands.paint_zone"), "zone", _ACTIVE, "active", N_("islands.environment_paint_chosen_zone_4")
    ),
    _combo(
        "zone",
        N_("islands.zone"),
        _ACTIVE,
        "active",
        N_("islands.environment_zone_brush_paints"),
        tuple(name for _number, name in ZONES),
    ),
    _option("tool_tint", N_("islands.tint"), "paint", _ACTIVE, "active", N_("islands.tint_ground_build_writes_pages")),
    _combo(
        "tint",
        N_("islands.tint"),
        _ACTIVE,
        "active",
        N_("islands.tint_brush_lays"),
        tuple(name for name, _factor in PRESETS),
    ),
    # Surf
    _option("tool_surf_on", N_("islands.waves"), "surf_on", _SURF, "surf", N_("islands.sea_map_set_coast_waves")),
    _option("tool_surf_off", N_("islands.calm"), "surf_off", _SURF, "surf", N_("islands.sea_map_no_coast_waves")),
    # The brush: one radius, strength and spacing for the tools that have them
    _field("radius", N_("islands.radius"), BRUSHES, (1, 24, 1), 6, "brush", N_("islands.brushs_radius_tiles")),
    _field(
        "strength",
        N_("islands.strength"),
        BRUSHES,
        (0.1, 1.0, 0.05),
        0.5,
        "brush",
        N_("islands.brushs_strength"),
        decimals=2,
    ),
    _field(
        "spacing",
        N_("islands.spacing"),
        ("spray",),
        (0.5, 12, 0.5),
        2.0,
        "spray",
        N_("islands.tiles_between_sprayed_models_least"),
        decimals=1,
    ),
)

_FILE, _EDIT, _VIEW, _TOOLS = ("file",), ("edit",), ("view",), ("tools",)
_LAYERS, _RENDERING, _PERFORMANCE = ("view", "layers"), ("view", "rendering"), ("view", "rendering", "performance")

_MENU_ITEMS = (
    # the shell's command bar shows these four by their keys (Ctrl+Z, Ctrl+Y, Ctrl+S, Ctrl+Shift+B)
    _menu("undo", N_("islands.undo"), "undo", _EDIT, "undo", N_("islands.undo_last_change_ctrl_plus"), home=BAR),
    _menu("redo", N_("islands.redo"), "redo", _EDIT, "redo", N_("islands.redo_ctrl_plus_y"), home=BAR),
    _menu("save", N_("common.save"), "save", _FILE, "editable", N_("islands.write_edit_file_ctrl_plus"), home=BAR),
    _menu("build", N_("islands.build_install"), "build", _FILE, "buildable",
          N_("islands.build_open_island_saved_edits"), home=BAR),
    SItem("target", N_("islands.saved"), "", "combo", "kind117", N_("islands.how_117_island_saved"), MENU,
          ("file", "target"), choices=(N_("islands.replaces_original"), N_("islands.new_island_lower"))),
    # the view: what the view draws
    _menu("layer_objects", N_("islands.layer_objects"), "models", _LAYERS, "island", N_("islands.tip.layer_objects"),
          "toggle"),
    _menu("layer_markers", N_("islands.layer_markers"), "focus", _LAYERS, "island", N_("islands.tip.layer_markers"),
          "toggle"),
    _menu("layer_props", N_("islands.layer_effects"), "noise", _LAYERS, "island", N_("islands.tip.layer_effects"),
          "toggle"),
    _menu("layer_grass", N_("islands.layer_grass"), "plant", _LAYERS, "island", N_("islands.tip.layer_grass"),
          "toggle"),
    _menu("layer_forest", N_("islands.layer_forest"), "plant", _LAYERS, "island", N_("islands.tip.layer_forest"),
          "toggle"),
    _menu("layer_water", N_("islands.layer_water"), "water", _LAYERS, "island", N_("islands.tip.layer_water"),
          "toggle"),
    _menu("layer_foam", N_("islands.layer_foam"), "surf_on", _LAYERS, "game_foam", N_("islands.tip.layer_foam"),
          "toggle"),
    _menu("foliage", N_("islands.hide_foliage"), "hide", _VIEW, "island", N_("islands.trees_bushes_grass_out_view"),
          "toggle"),
    _menu("show_hidden", N_("islands.show_hidden"), "eye", _VIEW, "island", N_("islands.show_everything_hidden_again")),
    SItem("goto", N_("islands.go_x_z_distance_turn"), "", "text", "island", N_("islands.x_z_tiles_how_far"), VIEWPORT),
    # the checks and the road piece editor
    _menu("check_rules", N_("islands.check_rules"), "rules", _TOOLS, "island", N_("islands.island_against_games_rules")),
    _menu("check_slots", N_("islands.check_slots"), "slots", _TOOLS, "slots", N_("islands.river_slots_both_banks_build")),
    _menu("check_falls", N_("islands.check_falls"), "falls", _TOOLS, "island", N_("islands.waterfalls_run_through_rock")),
    _menu("road_pieces", N_("islands.road_pieces"), "road", _TOOLS, "", N_("islands.road_piece_editor")),
    # the Performance switches, under View > Rendering > Performance; Shadows is View > Rendering > Shadows itself
    _menu("perf_shadows", N_("islands.perf_shadows"), "hide", _RENDERING, "island", N_("islands.tip.perf_shadows"),
          "toggle"),
    _menu("perf_waves", N_("islands.perf_waves"), "water", _PERFORMANCE, "island", N_("islands.tip.perf_waves"),
          "toggle"),
    _menu("perf_reflections", N_("islands.perf_reflections"), "surf_on", _PERFORMANCE, "sea_mirror",
          N_("islands.tip.perf_reflections"), "toggle"),
    _menu("perf_sky_haze", N_("islands.perf_sky_haze"), "eye", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_sky_haze"), "toggle"),
    _menu("perf_clouds", N_("islands.perf_clouds"), "noise", _PERFORMANCE, "game_sky", N_("islands.tip.perf_clouds"),
          "toggle"),
    _menu("perf_temporal_scattering", N_("islands.perf_temporal_scattering"), "noise", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_temporal_scattering"), "toggle"),
    _menu("perf_cloud_cache", N_("islands.perf_cloud_cache"), "noise", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_cloud_cache"), "toggle"),
    _menu("perf_ambient_occlusion", N_("islands.perf_ambient_occlusion"), "focus", _PERFORMANCE, "game_occlusion",
          N_("islands.tip.perf_ambient_occlusion"), "toggle"),
    _menu("perf_still_frame", N_("islands.perf_still_frame"), "hide", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_still_frame"), "toggle"),
    _menu("perf_idle_rate", N_("islands.perf_idle_rate"), "water", _PERFORMANCE, "island",
          N_("islands.tip.perf_idle_rate"), "toggle"),
    _menu("perf_gpu_culling", N_("islands.perf_gpu_culling"), "hide", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_gpu_culling"), "toggle"),
    _menu("perf_background_pipelines", N_("islands.perf_background_pipelines"), "eye", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_background_pipelines"), "toggle"),
    _menu("perf_distance_clusters", N_("islands.perf_distance_clusters"), "models", _PERFORMANCE, "game_sky",
          N_("islands.tip.perf_distance_clusters"), "toggle"),
)  # fmt: skip

ITEMS = (*_TOOL_BUTTONS, *_OPTION_ITEMS, *_MENU_ITEMS)


# Items that belong to some games only; an application restricted to other games leaves them out (``items_for``).
ITEM_GAMES = {
    "road_pieces": ("anno117", "anno2070"),
    "check_slots": ("anno117",),
    "check_falls": ("anno117", "anno2070"),
    "point_delete": ("anno117", "anno1800"),
    "point_insert": ("anno117", "anno1800"),
    "target": ("anno117",),
    "layer_foam": ("anno117",),
    "perf_reflections": ("anno2070", "anno1404", "anno1701"),
    "perf_sky_haze": ("anno117",),
    "perf_clouds": ("anno117",),
    "perf_temporal_scattering": ("anno117",),
    "perf_cloud_cache": ("anno117",),
    "perf_ambient_occlusion": ("anno1800", "anno2205"),
    "perf_still_frame": ("anno117",),
    "perf_gpu_culling": ("anno117",),
    "perf_background_pipelines": ("anno117",),
    "perf_distance_clusters": ("anno117",),
}


# Items that rest on an extension (``features``: the point and the name registered there); an edition without it
# leaves them out.
ITEM_FEATURES = {
    "road_pieces": (features.TOOLS, "road_pieces"),
    "check_slots": (features.CHECKS, "slots"),
    "check_falls": (features.CHECKS, "falls"),
}


def _has_feature(item_id: str) -> bool:
    """Whether this edition has the extension the item rests on."""
    return features.extension(*ITEM_FEATURES[item_id]) is not None


def items_for(games: tuple[str, ...] | None, tools: set[str]) -> tuple[SItem, ...]:
    """``ITEMS`` for an application restricted to ``games`` (None: all): without the items of other games, the palette
    buttons and tool options of the tools none of its islands offers, and the items whose module this edition lacks."""
    if games is None and all(_has_feature(item_id) for item_id in ITEM_FEATURES):
        return ITEMS

    def keep(item: SItem) -> bool:
        if item.id in ITEM_FEATURES and not _has_feature(item.id):
            return False
        if games is None:
            return True
        if item.home in (PALETTE, OPTIONS) and not set(item.at) & tools:
            return False
        return item.id not in ITEM_GAMES or any(game in games for game in ITEM_GAMES[item.id])

    return tuple(item for item in ITEMS if keep(item))
