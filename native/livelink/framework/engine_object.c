/* Engine access to game objects: what an object carries, its components (pause, buffs, factory, residence, health),
   its upgrade, and the lookups by id and by selection. Reads mirror the engine's own, under the caller's SEH. */
#include "hlib.h"
#include "health_logic.h"
#include "targets.h"
#include "util.h"

/* Game objects: GUID, owner, area, id and position at fixed offsets; components through the object's own
   lookup by property id, as every engine system fetches them. */
uint32_t hlib_obj_guid(const void *obj) { return obj ? *(const uint32_t *)((const char *)obj + T_OFF_OBJ_GUID) : 0; }
uint32_t hlib_obj_owner(const void *obj) { return obj ? *(const uint32_t *)((const char *)obj + T_OFF_OBJ_OWNER) : 0; }
int hlib_obj_area(const void *obj) { return obj ? *(const unsigned short *)((const char *)obj + T_OFF_OBJ_AREA) : -1; }
long long hlib_obj_id(const void *obj) {
    return obj ? *(const long long *)((const char *)obj + T_OFF_OBJ_ID) & T_OID_MASK : 0;
}
const float *hlib_obj_pos(const void *obj) { return (const float *)((const char *)obj + T_OFF_OBJ_POS); }
/* the engine's own move compares this word as a float with the rotation it is given; radians as the islands'
   Direction is [I] */
float hlib_obj_rotation(const void *obj) { return obj ? *(const float *)((const char *)obj + T_OFF_OBJ_ROTATION) : 0.0f; }

void *hlib_obj_property(void *obj, unsigned prop) {
    if (!obj) return NULL;
    void *(*getc)(void *, unsigned, int) = (void *(*)(void *, unsigned, int))(*(void ***)obj)[T_VT_OBJ_COMPONENT];
    return getc(obj, prop, 1);
}

void *hlib_obj_component(void *obj, int which) {
    static const unsigned short ids[HLIB_COMP_COUNT] = {
        [HLIB_COMP_PAUSABLE] = T_PROP_PAUSABLE,   [HLIB_COMP_BUFFABLE] = T_PROP_BUFFABLE,
        [HLIB_COMP_FACTORY] = T_PROP_FACTORY7,    [HLIB_COMP_RESIDENCE] = T_PROP_RESIDENCE7,
        [HLIB_COMP_LOGISTIC] = T_PROP_LOGISTIC,   [HLIB_COMP_WAREHOUSE] = T_PROP_WAREHOUSE,
        [HLIB_COMP_ITEMS] = T_PROP_ITEMCONTAINER};
    return which >= 0 && which < HLIB_COMP_COUNT ? hlib_obj_property(obj, ids[which]) : NULL;
}

int hlib_health_hit(void *obj, const HlibHit *hit) {
    void *(*add)(void *, float, void *, short) = (void *(*)(void *, float, void *, short))hlib_target(T_HEALTH_ADD_DAMAGE);
    void *health = hlib_obj_property(obj, T_PROP_HEALTH);
    unsigned char rec[T_DMGREC_SIZE];
    HlibScope sc;
    if (!health || !add || !(hit->damage > 0)) return 0;
    hh_damage_record(rec, hit);
    int in = hlib_scope_enter(&sc, hlib_obj_area(obj));
    __try {
        add(health, hit->damage, rec, 0);
    } __finally {
        if (in) hlib_scope_leave(&sc);
    }
    return 1;
}

void *hlib_obj_by_id(long long id) {
    void *(*mgr)(void) = (void *(*)(void))hlib_target(T_OBJ_MGR);
    void *(*byid)(void *, long long, int) = (void *(*)(void *, long long, int))hlib_target(T_OBJ_BY_ID);
    void *m = mgr ? mgr() : NULL;
    return m && byid && id > 0 ? byid(m, id, T_OBJ_BY_ID_FLAGS) : NULL;
}

void *hlib_selected_object(void) {
    char *(*sel)(void) = (char *(*)(void))hlib_target(T_UI_SELECTION);
    void *(*first)(void *) = (void *(*)(void *))hlib_target(T_UI_SELECTED_OBJECT);
    char *s = sel ? sel() : NULL;
    return s && first ? first(s + T_OFF_SELECTION_LIST) : NULL;
}

/* The selection's list as the engine's own first-object walk reads it: a circular list whose sentinel is the pointer at
   list + T_OFF_SELLIST_HEAD, each node's next pointer first, the object id at T_OFF_SELNODE_ID and a flag at
   T_OFF_SELNODE_SKIP that leaves the node out. Ids only (a dead one is the caller's to test). */
int hlib_selected_ids(unsigned long long *out, int max) {
    char *(*sel)(void) = (char *(*)(void))hlib_target(T_UI_SELECTION);
    char *s = sel ? sel() : NULL;
    if (!s || !out || max <= 0) return 0;
    char *head = *(char **)(s + T_OFF_SELECTION_LIST + T_OFF_SELLIST_HEAD);
    int n = 0, guard = 0;
    for (char *node = head ? *(char **)head : NULL; node && node != head && n < max && guard < 100000; node = *(char **)node, guard++) {
        if (*(char *)(node + T_OFF_SELNODE_SKIP)) continue;
        out[n++] = *(unsigned long long *)(node + T_OFF_SELNODE_ID);
    }
    return n;
}

void *hlib_factory_object(void *factory) { return factory ? *(void **)((char *)factory + T_OFF_FACTORY_OBJ) : NULL; }

int hlib_paused_bits(void *obj) {
    char *pc = (char *)hlib_obj_component(obj, HLIB_COMP_PAUSABLE);
    return pc ? (int)(*(unsigned *)(pc + T_OFF_PAUSE_FLAGS) & T_PAUSE_REASON_MASK) : -1;
}

int hlib_set_paused(void *obj, int bit, int on) {
    unsigned long long (*setr)(void *, int, char) = (unsigned long long (*)(void *, int, char))hlib_target(T_PAUSE_REASON);
    char *pc = (char *)hlib_obj_component(obj, HLIB_COMP_PAUSABLE);
    if (!pc || !setr || bit < 0 || bit > 11) return 0;
    int held = (*(unsigned *)(pc + T_OFF_PAUSE_FLAGS) >> bit) & 1;
    if (held == !!on) return 0;
    setr(pc, bit, (char)!!on);
    return 1;
}

/* The buff component keeps its buffs as 32-byte entries {GUID, pad, source id, ...}; the library's own carry
   T_BUFF_SOURCE, which the engine treats as no effect instance (no merge with an effect's buffs). */
int hlib_buff_has(void *obj, uint32_t buff) {
    char *bc = (char *)hlib_obj_component(obj, HLIB_COMP_BUFFABLE);
    if (!bc) return 0;
    char *b = *(char **)(bc + T_OFF_BUFFS_BEGIN), *e = *(char **)(bc + T_OFF_BUFFS_END);
    for (int k = 0; b && b < e && k < HLIB_WALK_MAX; b += T_BUFF_ENTRY_SIZE, k++)
        if (*(uint32_t *)b == buff && *(long long *)(b + T_OFF_BUFF_SOURCE) == T_BUFF_SOURCE) return 1;
    return 0;
}

int hlib_buff_add(void *obj, uint32_t buff) {
    void (*add)(void *, int, long long, float) = (void (*)(void *, int, long long, float))hlib_target(T_BUFF_ADD);
    void *bc = hlib_obj_component(obj, HLIB_COMP_BUFFABLE);
    if (!add || !bc || !buff || hlib_buff_has(obj, buff)) return 0;
    add(bc, (int)buff, T_BUFF_SOURCE, 1.0f);
    return 1;
}

int hlib_buff_carried(uint32_t buff, void *obj) { return hlib_buff_has(obj, buff) == 1; }

int hlib_buff_remove(void *obj, uint32_t buff) {
    long long (*rem)(void *, int, long long) = (long long (*)(void *, int, long long))hlib_target(T_BUFF_REMOVE);
    void *bc = hlib_obj_component(obj, HLIB_COMP_BUFFABLE);
    if (!rem || !bc || !hlib_buff_has(obj, buff)) return 0;
    rem(bc, (int)buff, T_BUFF_SOURCE);
    return 1;
}

/* the factory's base productivity, as its script readout computes it (three factors, 0 while it cannot work) */
float hlib_factory_productivity(void *obj) {
    char *f = (char *)hlib_obj_component(obj, HLIB_COMP_FACTORY);
    if (!f) return -1.0f;
    if (!*(f + T_OFF_FACTORY_WORKING)) return 0.0f;
    const float *p = (const float *)(f + T_OFF_FACTORY_PRODUCTIVITY);
    return p[0] * p[1] * p[2];
}

uint32_t hlib_factory_fertility(void *factory) {
    return factory ? *(uint32_t *)((char *)factory + T_OFF_FACTORY_FERTILITY) : 0;
}

float hlib_residents(void *obj) {
    char *r = (char *)hlib_obj_component(obj, HLIB_COMP_RESIDENCE);
    return r ? *(float *)(r + T_OFF_RESIDENCE_COUNT) : -1.0f;
}

float hlib_residents_max(void *obj) {
    char *r = (char *)hlib_obj_component(obj, HLIB_COMP_RESIDENCE);
    return r ? *(float *)(r + T_OFF_RESIDENCE_MAX) : -1.0f;
}

/* 0 the asset is swapped in place (Change), 1 the object is rebuilt (Replace): as the lower tier's upgrade entry says */
static int upgrade_mode(uint32_t from, uint32_t to) {
    char *prop = (char *)hlib_prop(hlib_asset(from), T_PROP_UPGRADABLE);
    char *b = prop ? *(char **)(prop + T_OFF_UPGRADABLE_LIST) : NULL, *e = prop ? *(char **)(prop + T_OFF_UPGRADABLE_LIST + 8) : NULL;
    for (int k = 0; b && b < e && k < 64; b += T_UPGRADABLE_ENTRY, k++)
        if (*(uint32_t *)b == to) return *(int *)(b + T_OFF_UPGRADABLE_MODE) == 1;
    return 0;
}

int hlib_obj_upgrade(void *obj, int area, uint32_t to) {
    int64_t (*change)(void *, int, int, char) = (int64_t(*)(void *, int, int, char))hlib_target(T_OBJ_CHANGE_GUID);
    uint64_t (*replace)(void *, int, char, char) = (uint64_t(*)(void *, int, char, char))hlib_target(T_OBJ_REPLACE_GUID);
    HlibScope sc;
    if (!obj || !to || !change || !replace) return 0;
    int replace_mode = upgrade_mode(hlib_obj_guid(obj), to);
    if (!hlib_scope_enter(&sc, area)) return 0; /* not in the island's session: the engine call would run in the caller's */
    __try {
        if (replace_mode) replace(obj, (int)to, 0, 1);
        else change(obj, (int)to, *(int *)((char *)obj + T_OFF_OBJ_VARIATION), 1);
    } __finally {
        hlib_scope_leave(&sc); /* also when the engine call throws */
    }
    return 1;
}
