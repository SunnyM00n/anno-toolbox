/* Part of targets.h: the GUID block the library keeps its families in. */
#ifndef HLIB_TARGET_GUIDS_H
#define HLIB_TARGET_GUIDS_H

#include <stdint.h>

typedef struct {
    uint32_t first, last;
} HlibGuidSpan;
typedef struct {
    uint32_t epoch;
    char digest[33];
    HlibGuidSpan block;
    uint32_t region, session, debug_ai;
    HlibGuidSpan buildings, islands, sets, resources, fertilities, slots, trees, slot_marks;
    HlibGuidSpan addon_buildings, addon_islands;
} HlibGuids;
#define T_GUIDS_MOD                                                                                                     \
    {0, "", {520000000u, 520999999u}, 520200000u, 520200001u, 520200633u, {520001000u, 520089999u},            \
     {520201000u, 520279999u}, {520200108u, 520200207u}, {520200027u, 520200066u}, {520200067u, 520200106u}, \
     {520200011u, 520200026u}, {520000105u, 520000120u}, {T_SLOTMARK_ICON_FIRST, T_SLOTMARK_ICON_LAST}, \
     {520450000u, 520479999u}, {520485000u, 520487999u}}
const HlibGuids *hlib_guids(void);
static inline int hlib_guid_is_building(uint32_t g) {
    const HlibGuids *t = hlib_guids();
    return g && ((g >= t->buildings.first && g <= t->buildings.last) ||
                 (g >= t->addon_buildings.first && g <= t->addon_buildings.last));
}
static inline int hlib_guid_is_island(uint32_t g) {
    const HlibGuids *t = hlib_guids();
    return g && ((g >= t->islands.first && g <= t->islands.last) ||
                 (g >= t->addon_islands.first && g <= t->addon_islands.last));
}
#define T_ISLAND_WORLD(g)                                                                                             \
    hlib_world_of2((g), hlib_guids()->islands.first, hlib_guids()->islands.last, hlib_guids()->addon_islands.first, \
                   hlib_guids()->addon_islands.last)
#define T_MOD_REGION (hlib_guids()->region)
#define T_MOD_ISLAND_FIRST (hlib_guids()->islands.first)
#define T_MOD_ISLAND_LAST (hlib_guids()->islands.last)
#define T_MOD_FERTSET_FIRST (hlib_guids()->sets.first)
#define T_MOD_FERTSET_LAST (hlib_guids()->sets.last)
#define T_MOD_RES_FIRST (hlib_guids()->resources.first)
#define T_MOD_RES_LAST (hlib_guids()->resources.last)
#define T_MOD_FERT_FIRST (hlib_guids()->fertilities.first)
#define T_MOD_FERT_LAST (hlib_guids()->fertilities.last)
#define T_MOD_FERT_WILDCARD (hlib_guids()->fertilities.last + 1u)
#define T_MOD_SLOT_FIRST (hlib_guids()->slots.first)
#define T_MOD_SLOT_LAST (hlib_guids()->slots.last)
#define T_MOD_TREE_FIRST (hlib_guids()->trees.first)
#define T_MOD_TREE_LAST (hlib_guids()->trees.last)
#define T_MOD_BUILDING_FIRST (hlib_guids()->buildings.first)
#define T_MOD_BUILDING_LAST (hlib_guids()->buildings.last)
#define T_SESSION_OVERRIDE (hlib_guids()->session)
#define T_AI_DEBUG_IDLE (hlib_guids()->debug_ai)
#define T_SLOT_MARK_FIRST (hlib_guids()->slot_marks.first)
#define T_SLOT_MARK_LAST (hlib_guids()->slot_marks.last)
#define T_BLOCK_FIRST (hlib_guids()->block.first)
#define T_BLOCK_LAST (hlib_guids()->block.last)
#define T_REGION_OVERRIDE 3225u

#endif
