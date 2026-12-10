/* Host test of the island area's component manager walk (compwalk_logic.c) on memory laid out as build117.h says. build.cmd test. */
#include "compwalk_logic.h"
#include "targets.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hosttest.h"

/* The island area's component manager on memory laid out as build117.h says: the session manager's area list, an island
   area with its manager and two maps, a bucket of two nodes; managers not built yet are refused, never followed. */
static unsigned long long cw_hash(uint32_t key) {
    unsigned long long h = 0xcbf29ce484222325ULL;
    for (int i = 0; i < 4; i++) h = (h ^ ((key >> (8 * i)) & 0xff)) * 0x100000001b3ULL;
    return h;
}

static void test_compwalk(void) {
    enum { MASK = 7, AREA_BYTES = T_OFF_AREA_COMPONENTS + 8, MGR_BYTES = T_OFF_COMPMGR_MAPS + 16 };
    static unsigned long long list[4][T_GSM_AREA_ENTRY / 8], gsm[T_OFF_GSM_AREA_LIST / 8 + 2], isl[4][AREA_BYTES / 8 + 1];
    static unsigned long long cmgr[2][MGR_BYTES / 8 + 1], map[2][T_OFF_CMAP_MASK / 8 + 1];
    static unsigned long long buckets[2][(MASK + 1) * 2], endnode[4], node[2][4], pool[2];
    const uint16_t ids[4] = {0x1, 0x2081, 0x20c1, 0x2101};
    for (int i = 0; i < 4; i++) {
        *(uint16_t *)((char *)list[i]) = ids[i];
        *(void **)((char *)list[i] + T_OFF_GSM_AREA_ENTRY_AREA) = isl[i];
        *(uint16_t *)((char *)isl[i] + T_OFF_SCOPE_AREAID) = ids[i];
    }
    *(uint16_t *)((char *)isl[3] + T_OFF_SCOPE_AREAID) = 0x2141; /* the list points at an object of another id */
    *(void **)((char *)gsm + T_OFF_GSM_AREA_LIST) = list;
    *(void **)((char *)gsm + T_OFF_GSM_AREA_LIST + 8) = list + 4;
    CHECK(cw_island_area((const char *)gsm, 0x2081) == isl[1] && cw_island_area((const char *)gsm, 0x1) == isl[0]);
    CHECK(cw_island_area((const char *)gsm, 0x20c1) == isl[2]);
    CHECK(!cw_island_area((const char *)gsm, 0x2041) && !cw_island_area((const char *)gsm, 0x3001));
    CHECK(!cw_island_area((const char *)gsm, 0) && !cw_island_area((const char *)gsm, 0x2101));
    CHECK(!cw_island_area(NULL, 0x2081));
    /* the island ids as the list's objects carry them (a session's own scope left out), in list order, capped */
    short ids_out[8];
    CHECK(cw_island_ids((const char *)gsm, ids_out, 8) == 3 && ids_out[0] == 0x2081 && ids_out[1] == 0x20c1 && ids_out[2] == 0x2141);
    CHECK(cw_island_ids((const char *)gsm, ids_out, 2) == 2 && cw_island_ids(NULL, ids_out, 8) == 0);
    /* a construction area carries its id at its own field; its +8 is something else (0x5d20 in session 7's log) */
    static unsigned long long carea[T_OFF_CAREA_ID / 8 + 2];
    *(uint16_t *)((char *)carea + T_OFF_SCOPE_AREAID) = 0x5d20;
    *(uint16_t *)((char *)carea + T_OFF_CAREA_ID) = 0x2081;
    CHECK(cw_carea_id(carea) == 0x2081 && cw_carea_id(NULL) == 0);
    /* what every tick subscriber takes from it: an island of session 1 (the +8 value named session 32) */
    CHECK((cw_carea_id(carea) & T_AREA_ISLAND_FLAG) && (cw_carea_id(carea) & T_AREA_SESSION_MASK) == 1);
    CHECK((*(uint16_t *)((char *)carea + T_OFF_SCOPE_AREAID) & T_AREA_SESSION_MASK) != 1);

    /* island 1: a built manager; its first map holds the module pool and a second key in the same bucket */
    uint32_t key = T_PROP_BUILDING_MODULE, other = 0;
    for (uint32_t k = 1; k < 0x1000 && !other; k++)
        if (k != key && (cw_hash(k) & MASK) == (cw_hash(key) & MASK)) other = k;
    CHECK(other != 0);
    for (int m = 0; m < 2; m++) {
        for (int b = 0; b <= MASK; b++) buckets[m][2 * b] = buckets[m][2 * b + 1] = (unsigned long long)(uintptr_t)endnode;
        *(void **)((char *)map[m] + T_OFF_CMAP_END) = endnode;
        *(void **)((char *)map[m] + T_OFF_CMAP_BUCKETS) = buckets[m];
        *(unsigned long long *)((char *)map[m] + T_OFF_CMAP_MASK) = MASK;
        *(void **)((char *)cmgr[0] + T_OFF_COMPMGR_MAPS + 8 * m) = map[m];
    }
    int b = (int)(cw_hash(key) & MASK);
    *(uint32_t *)((char *)node[0] + T_OFF_HMAP_KEY) = key; /* the bucket's last node */
    *(void **)((char *)node[0] + T_OFF_HMAP_VALUE) = &pool[0];
    *(void **)((char *)node[0] + 8) = node[1];
    *(uint32_t *)((char *)node[1] + T_OFF_HMAP_KEY) = other; /* its first */
    *(void **)((char *)node[1] + T_OFF_HMAP_VALUE) = &pool[1];
    *(void **)((char *)node[1] + 8) = endnode;
    buckets[0][2 * b] = (unsigned long long)(uintptr_t)node[1];
    buckets[0][2 * b + 1] = (unsigned long long)(uintptr_t)node[0];
    *(void **)((char *)isl[1] + T_OFF_AREA_COMPONENTS) = cmgr[0];
    const char *maps[2] = {NULL, NULL};
    CHECK(cw_maps((const char *)isl[1], maps) == 1 && maps[0] == (const char *)map[0] && maps[1] == (const char *)map[1]);
    CHECK(cw_pool(maps[0], (uint16_t)key) == &pool[0] && cw_pool(maps[0], (uint16_t)other) == &pool[1]);
    CHECK(!cw_pool(maps[1], (uint16_t)key) && !cw_pool(maps[0], T_PROP_RIVER));

    /* island 0: no manager yet; island 2: a manager whose second map still reads -1 (seen in the game) */
    CHECK(cw_maps((const char *)isl[0], maps) == 0);
    *(void **)((char *)cmgr[1] + T_OFF_COMPMGR_MAPS) = map[0];
    *(unsigned long long *)((char *)cmgr[1] + T_OFF_COMPMGR_MAPS + 8) = ~0ULL;
    *(void **)((char *)isl[2] + T_OFF_AREA_COMPONENTS) = cmgr[1];
    CHECK(cw_maps((const char *)isl[2], maps) == 0 && cw_maps(NULL, maps) == 0);
    CHECK(cw_followable(isl[0]) && !cw_followable((void *)(uintptr_t)~0ULL) && !cw_followable((char *)isl[0] + 4));
}

int main(void) {
    test_compwalk();
    HOSTTEST_END("compwalk_test");
}
