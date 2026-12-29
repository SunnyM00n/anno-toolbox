"""``editor/toolitems``: every command has a home, and the tables that name items name items there are."""

from annotoolbox.editor import modes, toolitems

# The ribbon's items before it became a command bar, a tool palette and a tool-options bar (docs/apps/
# island-editor.md, "Layout"): each is still an item, or went to the palette under the id given here.
RIBBON_BEFORE = (
    "undo redo save build target tool_select deselect focus goto layer_objects layer_markers layer_props layer_grass "
    "layer_forest layer_water layer_foam tool_place models gizmo_move gizmo_turn gizmo_tilt gizmo_scale delete "
    "duplicate tool_plant tool_clear tool_spray radius spacing foliage show_hidden tool_raise tool_lower tool_flatten "
    "tool_smooth tool_noise tool_terrace tool_ramp tool_despike tool_paint materials tool_tint tint tool_surf_on "
    "tool_surf_off strength tool_cell_on tool_cell_off tool_ford_on tool_ford_off tool_area_on tool_area_off "
    "tool_areakind areakind tool_herd_on tool_herd_off tool_zone zone check_rules check_slots check_falls tool_water "
    "point_delete point_insert tool_block tool_free road_pieces perf_shadows perf_waves perf_reflections perf_sky_haze "
    "perf_clouds perf_temporal_scattering perf_cloud_cache perf_ambient_occlusion perf_still_frame perf_idle_rate "
    "perf_gpu_culling perf_background_pipelines perf_distance_clusters"
).split()
TO_PALETTE = {
    "tool_select": "pick_select",
    "tool_place": "pick_place",
    "tool_paint": "pick_paint",
    "tool_spray": "pick_spray",
    "tool_water": "pick_water",
}  # the tools that have no variant: their button is the palette's


def test_every_command_of_the_old_ribbon_has_a_home():
    homes = {item.id: item.home for item in toolitems.ITEMS}
    for old in RIBBON_BEFORE:
        assert homes.get(TO_PALETTE.get(old, old)) in toolitems.HOMES, f"{old} lost its home"
    assert set(TO_PALETTE.values()) <= set(homes)


def test_the_palette_has_one_button_per_tool_and_every_option_belongs_to_a_tool():
    palette = [item for item in toolitems.ITEMS if item.home == toolitems.PALETTE]
    assert sorted(item.at[0] for item in palette) == sorted(modes.TOOLS) and set(modes.TOOL_LETTERS) == set(modes.TOOLS)
    for item in toolitems.ITEMS:
        if item.home in (toolitems.PALETTE, toolitems.OPTIONS):
            assert item.at and set(item.at) <= set(modes.TOOLS), item.id
        if item.home in (toolitems.MENU, toolitems.BAR):
            assert item.at and item.at[0] in ("file", "edit", "view", "tools"), item.id


def test_every_table_of_the_items_names_only_items_it_has():
    ids = {item.id for item in toolitems.ITEMS}
    for name in ("ITEM_GAMES", "ITEM_FEATURES"):
        stale = set(getattr(toolitems, name)) - ids
        assert not stale, f"{name} names items that are gone: {sorted(stale)}"


def test_every_need_is_asked_by_an_item():
    asked = {item.requirement for item in toolitems.ITEMS}
    assert not set(toolitems.NEEDS) - asked, "a need no item asks for stands in NEEDS"


def test_a_game_without_a_tool_has_neither_its_palette_button_nor_its_options():
    only_select = {item.id for item in toolitems.items_for(("anno1800",), {"select"})}
    assert "pick_select" in only_select and "gizmo_move" in only_select
    assert not {"pick_height", "tool_raise", "radius", "pick_water", "point_delete"} & only_select
