/* The engine's world, under the caller's SEH: areas and their components, deposits (`LimitedLode`), the map, the
   camera, sounds, water and heights, and a unit's move order. Start at hlib_area. */
#include "hlib.h"
#include "compwalk_logic.h"
#include "enginestr_logic.h"
#include "targets.h"
#include "util.h"

static const HlibEStrLayout k_str = HLIB_ESTR_NARROW;
static const HlibEStrLayout k_wstr = HLIB_ESTR_WIDE;

/* An island area's `LimitedLode` component: the area keeps a pointer to it at a fixed offset, 0 when it has none
   (as the engine's own sum over a participant's areas reads it). */
static void *lode_component(void *area) {
    return area ? *(void **)((unsigned char *)area + T_AREA_LODE_COMPONENT_OFF) : NULL;
}

/* The `LimitedLode` amount an island area currently holds for a deposit fertility (0 if none); the getter takes
   (component, fertilityGuid). */
int hlib_lode_amount(void *area, uint32_t fertility) {
    void *fn = hlib_target(T_LODE_GET_CURRENT);
    if (!fn || !area) return -1;
    void *comp = lode_component(area);
    return comp ? (int)((unsigned long long (*)(void *, uint32_t))fn)(comp, fertility) : 0;
}

/* An area of the session whose context the thread holds (the simulation step, a command, a script call
   the engine scoped to a session). */
void *hlib_area(int area_id) {
    char *(*gsm)(void) = (char *(*)(void))hlib_target(T_SESSION_GSM);
    void *(*get)(void *, short) = (void *(*)(void *, short))hlib_target(T_AREA_GET);
    char *g = gsm ? gsm() : NULL;
    return g && get ? get(g + T_OFF_GSM_AREAS, (short)area_id) : NULL;
}

int hlib_lode_add(void *area, uint32_t fertility, int amount) {
    void (*f)(void *, uint32_t, int) = (void (*)(void *, uint32_t, int))hlib_target(T_LODE_ADD);
    void *comp = lode_component(area);
    if (!f || !comp || amount <= 0) return 0;
    f(comp, fertility, amount);
    return 1;
}

int hlib_lode_remove(void *area, uint32_t fertility, int amount) {
    void (*f)(void *, uint32_t, int) = (void (*)(void *, uint32_t, int))hlib_target(T_LODE_REMOVE);
    void *comp = lode_component(area);
    if (!f || !comp || amount <= 0) return 0;
    f(comp, fertility, amount);
    return 1;
}

/* the area id the session's area grid holds for a tile (16x16 blocks, a block of one id or its own tiles) */
int hlib_area_at(float x, float z) {
    char *(*gsm)(void) = (char *(*)(void))hlib_target(T_SESSION_GSM);
    char *g = gsm ? gsm() : NULL;
    if (!g || !(x >= 0.0f) || !(z >= 0.0f)) return -1; /* also NaN: its int is the most negative one, an index off the grid */
    int w = *(int *)(g + T_OFF_GSM_AREAGRID_W), h = *(int *)(g + T_OFF_GSM_AREAGRID_H);
    if (x >= (float)w || z >= (float)h) return -1; /* before the cast: a huge float has no int */
    int tx = (int)x, tz = (int)z;
    char *cells = *(char **)(g + T_OFF_GSM_AREAGRID_T);
    long idx = (long)(((tx >> T_AREAGRID_SHIFT) + (tz >> T_AREAGRID_SHIFT) * *(int *)(g + T_OFF_GSM_AREAGRID_BR)) * T_AREAGRID_ENTRY);
    char *block = *(char **)(cells + idx + T_OFF_AREAGRID_BLOCK);
    return block ? *(unsigned short *)(block + (((tz & T_AREAGRID_CELL_MASK) << T_AREAGRID_SHIFT) + (tx & T_AREAGRID_CELL_MASK)) * 2) : *(unsigned short *)(cells + idx);
}

int hlib_session_map_rect(float rect[4]) {
    char *(*gsm)(void) = (char *(*)(void))hlib_target(T_SESSION_GSM);
    char *g = gsm ? gsm() : NULL, *rec = g ? *(char **)(g + T_OFF_GSM_MINIMAP_REC) : NULL;
    const int *a = rec ? (const int *)(rec + T_OFF_MINIMAP_REC_AREA) : NULL;
    if (!a || a[2] <= a[0] || a[3] <= a[1]) return 0;
    for (int i = 0; i < 4; i++) rect[i] = (float)a[i];
    return 1;
}

long long hlib_unit_move_order(long long oid, float x, float z) {
    void *(*owner)(void) = (void *(*)(void))hlib_target(T_UNIT_CMD_OWNER);
    void *(*buffer)(void *, long long *, void *, void *, char) =
        (void *(*)(void *, long long *, void *, void *, char))hlib_target(T_UNIT_BUFFER_MOVE);
    char *own = owner && buffer ? (char *)owner() : NULL;
    void *cmds = own ? *(void **)(own + T_OFF_UNITCMD_BUFFER) : NULL;
    if (!cmds) return -1;
    long long id = oid, made = 0, *units[3] = {&id, &id + 1, &id + 1}; /* a std::vector of the one unit */
    uint64_t cmd[T_MOVECMD_SIZE / sizeof(uint64_t)] = {0};                /* the buffer copies both */
    char *c = (char *)cmd;
    *(void **)c = hlib_target(T_DATA_UNIT_MOVE_VT);
    *(uint32_t *)(c + T_OFF_MOVECMD_FLAGS) = T_MOVECMD_FLAGS;
    ((float *)(c + T_OFF_MOVECMD_POS))[0] = x, ((float *)(c + T_OFF_MOVECMD_POS))[1] = z;
    buffer(cmds, &made, units, c, 0);
    return made;
}

int hlib_camera_look(float *x, float *z) {
    void **h = (void **)hlib_target(T_DATA_SESSION_TABLE);
    unsigned char *meta = h && *h ? (unsigned char *)*h - 8 : NULL;
    unsigned char *ctx = meta ? *(unsigned char **)(meta + T_OFF_META_ACTIVE_CTX) : NULL;
    unsigned char *mgr = ctx ? *(unsigned char **)(ctx + T_OFF_CTX_CAMERA) : NULL;
    unsigned char *view = mgr ? *(unsigned char **)(mgr + T_OFF_CAM_VIEW) : NULL;
    if (!view) return 0;
    const float *look = (const float *)(view + T_OFF_VIEW_LOOK);
    *x = look[0], *z = look[2];
    return 1;
}

typedef uint32_t (*PostEventFn)(uint32_t event, uint64_t object, uint32_t flags, void *callback, void *cookie,
                                uint32_t external_count, void *externals, uint32_t playing_id);

uint32_t hlib_sound_post(uint32_t event) {
    char *const *holder = (char *const *)hlib_target(T_DATA_SOUND_ENGINE);
    char *engine = holder ? *holder : NULL;
    PostEventFn post = (PostEventFn)hlib_target(T_AK_POST_EVENT);
    if (!event || !post || !engine || !engine[T_OFF_SOUND_READY]) return 0;
    return post(event, *(uint64_t *)(engine + T_OFF_SE_LISTENER), 0, NULL, NULL, 0, NULL, 0);
}

typedef struct {
    float *levels;
    int *ids, n, max;
} Lakes;

static void lake_component(void *comp, void *ctx) {
    Lakes *l = (Lakes *)ctx;
    char *c = (char *)comp;
    if (l->n >= l->max || !(*(unsigned *)(c + T_OFF_RIVER_FLAGS) & T_RIVER_FLAG_LAKE)) return;
    void *obj = hlib_comp_object(c);
    int id = *(int *)(c + T_OFF_RIVER_RENDER_ID);
    if (!obj || id == -1) return;
    l->levels[l->n] = hlib_obj_pos(obj)[1];
    l->ids[l->n++] = id;
}

int hlib_area_lakes(int area_id, float *levels, int *ids, int max) {
    Lakes l = {levels, ids, 0, max};
    hlib_area_components(area_id, T_PROP_RIVER, lake_component, &l);
    return l.n;
}

int hlib_inland_water_offset(int water_id, float offset) {
    void (*set)(void *, int, int, float) = (void (*)(void *, int, int, float))hlib_target(T_INLAND_WATER_HEIGHT);
    int *(*slotfn)(void *, int *) = (int *(*)(void *, int *))hlib_target(T_GSM_RENDER_SLOT);
    void *(*gsm)(void) = (void *(*)(void))hlib_target(T_SESSION_GSM);
    void **ri = (void **)hlib_target(T_DATA_RENDER_IF);
    void *g = gsm ? gsm() : NULL;
    int slot = 0;
    if (!set || !slotfn || !g || !ri || !*ri) return 0;
    int *sp = slotfn(g, &slot);
    set(*ri, sp ? *sp : slot, water_id, offset);
    return 1;
}

/* Safe for synced decisions (fleet dive, harbor reach): the valid byte is 0 only when the session has no height grid
   or the position lies outside it, and the grid is the session's own data, whole before the first step on every
   peer; the flags word is the constant at T_DATA_HEIGHT_CTX, so the camera's underwater clamp never reaches it. */
int hlib_ground_height(float x, float z, float *h) {
    void *(*mgr)(void) = (void *(*)(void))hlib_target(T_TERRAIN_MGR);
    void *(*get)(void *, float *, float *, void *, short) = (void *(*)(void *, float *, float *, void *, short))hlib_target(T_TERRAIN_HEIGHT);
    void *ctx = hlib_target(T_DATA_HEIGHT_CTX);
    void *m = mgr ? mgr() : NULL;
    float out[2] = {0, 0}, pos[2] = {x, z};
    *h = 0.0f;
    if (!m || !get || !ctx) return 0;
    get(m, out, pos, ctx, 0);
    if (!((unsigned char *)out)[T_OFF_HEIGHT_VALID]) return 0; /* the query's valid byte */
    *h = out[0];
    return 1;
}

uint32_t hlib_area_owner(int area_id) {
    char *a = area_id > 0 ? (char *)hlib_area(area_id) : NULL;
    return a ? *(uint32_t *)(a + T_OFF_AREA_OWNER) : 0;
}

/* The island area the scope guard holds and the component manager hangs on: the session manager's area list, read
   as the guard's own lookup reads it (compwalk_logic.c). Not hlib_area: that is the construction area of the same id, whose
   +0xf0 is no component manager (the walk read garbage there until 2026-11-01). */
void *hlib_island_area(int area_id) {
    char *(*gsm)(void) = (char *(*)(void))hlib_target(T_SESSION_GSM);
    char *g = gsm && area_id > 0 ? gsm() : NULL;
    return cw_island_area(g, area_id);
}

/* -1: no island area of that id, or its component manager is not built yet (its maps hold other values then) */
static int components_walk(int area_id, uint16_t prop, HlibCompFn fn, void *ctx) {
    const char *maps[2];
    int n = 0;
    if (!cw_maps((const char *)hlib_island_area(area_id), maps)) return -1;
    for (int m = 0; m < 2; m++) {
        void **pool = (void **)cw_pool(maps[m], prop);
        void **vt = cw_followable(pool) ? *(void ***)pool : NULL;
        if (!vt || !hlib_in_image(vt) || !hlib_in_image(vt[T_VT_POOL_COUNT]) || !hlib_in_image(vt[T_VT_POOL_AT])) continue;
        int count = ((int (*)(void *))vt[T_VT_POOL_COUNT])(pool);
        for (int i = 0; i < count && i < 100000; i++) {
            void *c = ((void *(*)(void *, int))vt[T_VT_POOL_AT])(pool, i);
            if (cw_followable(c)) {
                fn(c, ctx);
                n++;
            }
        }
    }
    return n;
}

int hlib_area_components_ok(int area_id, uint16_t prop, HlibCompFn fn, void *ctx) {
    __try {
        return components_walk(area_id, prop, fn, ctx);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return -1;
    }
}

int hlib_area_components(int area_id, uint16_t prop, HlibCompFn fn, void *ctx) {
    int n = hlib_area_components_ok(area_id, prop, fn, ctx);
    return n < 0 ? 0 : n;
}

/* the island component's file name: a std::wstring or std::string, ascii either way */
int hlib_island_stem(int area_id, char *out, int cap) {
    void *(*imgr)(void) = (void *(*)(void))hlib_target(T_SESSION_ISLANDMGR);
    void *(*find)(void *, short) = (void *(*)(void *, short))hlib_target(T_ISLANDMGR_FIND);
    void *m = imgr && area_id > 0 ? imgr() : NULL;
    char *isle = m && find ? (char *)find(m, (short)((area_id >> T_AREA_ISLAND_SHIFT) & T_AREA_ISLAND_MASK)) : NULL;
    char *comp = isle ? *(char **)(isle + T_OFF_ISLAND_COMP) : NULL;
    char name[260];
    if (!comp || cap < 2) return 0;
    const unsigned char *s = (const unsigned char *)comp + T_OFF_ISLANDCOMP_NAME;
    for (int wide = 1; wide >= 0; wide--) {
        size_t size;
        const unsigned char *d = (const unsigned char *)hlib_estr_data(s, wide ? &k_wstr : &k_str, 250, &size);
        if (!d || !size) continue;
        int ok = 1;
        for (size_t i = 0; ok && i < size; i++) {
            unsigned c = wide ? ((const unsigned short *)d)[i] : d[i];
            ok = c >= 0x20 && c <= 0x7e;
            name[i] = (char)c;
        }
        if (!ok) continue;
        name[size] = 0;
        return hlib_stem(name, out, cap);
    }
    return 0;
}
