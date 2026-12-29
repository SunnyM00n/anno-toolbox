/* Engine access to game objects: what an object carries, its components (pause, buffs, factory, residence, health),
   its upgrade, and the lookups by id and by selection. Reads mirror the engine's own, under the caller's SEH. */
#include "hlib.h"
#include "areaslots_logic.h"
#include "health_logic.h"
#include "pauseclaim_logic.h"
#include "targets.h"
#include "util.h"
#include <string.h>

/* Game objects: GUID, owner, area, id and position at fixed offsets; components through the object's own
   lookup by property id, as every engine system fetches them. */
uint32_t hlib_obj_guid(const void *obj) { return obj ? *(const uint32_t *)((const char *)obj + T_OFF_OBJ_GUID) : 0; }
uint32_t hlib_obj_owner(const void *obj) { return obj ? *(const uint32_t *)((const char *)obj + T_OFF_OBJ_OWNER) : 0; }
int hlib_session_area(const void *obj, int sid) {
    int area = hlib_obj_area(obj);
    return asl_in_session(area, sid) ? area : 0;
}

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

/* The pause arbiter: one table of claims, one lock (the claimants run on different threads). The engine's bit follows it. */
static PcTable s_claims;
static PcPending s_pending;         /* engine bits to write again on the simulation thread (a stopped owner's), under the lock */
static volatile LONG s_dead;        /* owners that stopped or faulted: their claims are refused (hlib_pause_owner_live) */
static SRWLOCK s_claims_lock = SRWLOCK_INIT;

typedef char pc_owners_match[(int)PC_ENERGY == (int)HLIB_PAUSE_ENERGY && (int)PC_INFLUENCE == (int)HLIB_PAUSE_INFLUENCE && (int)PC_TREES == (int)HLIB_PAUSE_TREES && PC_SLOT_MASK == T_AREA_SESSION_MASK && PC_SLOT_SHIFT == T_OID_AREA_SHIFT ? 1 : -1];

/* a claim is judged only in the session the thread works in: another session's objects are not found from here */
static int claim_gone(long long oid) {
    return pc_judged_here(oid, hlib_session_index()) && hlib_obj_by_id(oid) == NULL;
}

/* The engine's bit is written under the lock, from the mask read in it: two claimants on one building cannot cross.
   The __finally keeps the lock free when the engine's call faults into the caller's guard. The setter runs under the
   exclusive lock: no path of the library calls hlib_pause_claim from what the setter fires (nothing layers it, the
   claimants run in their own passes and events), so it does not re-enter; a new caller from such a handler would deadlock. */
int hlib_pause_claim(void *obj, int bit, int owner, int on) {
    long long oid = hlib_obj_id(obj);
    int r = PC_UNCHANGED, refused = 0;
    if (!obj || bit < 0 || bit > 11 || (s_dead & owner)) return 0;
    AcquireSRWLockExclusive(&s_claims_lock);
    __try {
        /* a release on another thread sets s_dead before it takes the lock: looked at again here, it cannot be outrun */
        if (s_dead & owner) {
            refused = 1;
        } else {
            r = pc_claim(&s_claims, oid, bit, owner, on);
            if (r == PC_FULL && pc_prune(&s_claims, claim_gone)) r = pc_claim(&s_claims, oid, bit, owner, on);
            int w = pc_write_for(r, pc_mask(&s_claims, oid, bit)); /* asserted on every call */
            if (w != PC_WRITE_NONE) hlib_set_paused(obj, bit, w == PC_WRITE_ON);
        }
    } __finally {
        ReleaseSRWLockExclusive(&s_claims_lock);
    }
    if (refused) return 0;
    if (r == PC_FULL) { /* no room: the claim is refused, the bit is never set by the old direct rule */
        static int n_full;
        hlib_log_n(&n_full, 1, "pause claims: the table is full (%d), a claim is refused", PC_MAX);
        return 0;
    }
    return r == PC_CHANGED;
}

void hlib_pause_reset(void) {
    AcquireSRWLockExclusive(&s_claims_lock);
    pc_reset(&s_claims);
    s_pending.n = 0;
    ReleaseSRWLockExclusive(&s_claims_lock);
}

void hlib_pause_session_over(int slot) {
    if (slot < 0 || slot > PC_SLOT_MASK) {
        hlib_pause_reset();
        return;
    }
    AcquireSRWLockExclusive(&s_claims_lock);
    pc_drop_slot(&s_claims, slot);
    pc_pending_drop_slot(&s_pending, slot); /* a reloaded session's ids repeat: the old writes must not hit them */
    ReleaseSRWLockExclusive(&s_claims_lock);
}

/* an entry the owner left: the table forgets it now, the engine's bit is written on the simulation thread (flush) */
static void release_apply(long long oid, int bit, int mask, void *ctx) {
    (void)mask;
    pc_pending_add((PcPending *)ctx, oid, bit);
}

/* An owner stopped or faulted (the core calls this from any thread): its claims go and are refused until it is up
   again; the bits follow at the next game step, per session, in that session's scope. */
int hlib_pause_release_owner(int owner) {
    int n;
    InterlockedOr(&s_dead, owner);
    AcquireSRWLockExclusive(&s_claims_lock);
    __try {
        n = pc_release_owner(&s_claims, owner, release_apply, &s_pending);
    } __finally {
        ReleaseSRWLockExclusive(&s_claims_lock);
    }
    hlib_logf("pause claims: owner %d stopped, its %d claim(s) are released at the next game step", owner, n);
    return n;
}

void hlib_pause_owner_up(int owner) { InterlockedAnd(&s_dead, ~(LONG)owner); }
int hlib_pause_owner_live(int owner) { return !(s_dead & owner); }

/* one session's share of the release: each pending bit of its objects follows the table's mask, written under the lock
   (the scope was entered before the lock is taken: entering may end a session, which takes the lock) */
static PcPending s_flush;
static void flush_session(int sid, void *ctx) {
    (void)ctx;
    for (int i = 0; i < s_flush.n; i++) {
        void *obj = PC_SLOT(s_flush.oid[i]) == sid ? hlib_obj_by_id(s_flush.oid[i]) : NULL;
        if (!obj) continue;
        AcquireSRWLockExclusive(&s_claims_lock);
        __try {
            hlib_set_paused(obj, s_flush.bit[i], pc_mask(&s_claims, s_flush.oid[i], s_flush.bit[i]) != 0);
        } __finally {
            ReleaseSRWLockExclusive(&s_claims_lock);
        }
    }
}

static void flush_work(void *p) {
    int area_of[HLIB_SESSION_SLOTS];
    (void)p;
    AcquireSRWLockExclusive(&s_claims_lock);
    memcpy(s_flush.oid, s_pending.oid, sizeof(long long) * (size_t)s_pending.n);
    memcpy(s_flush.bit, s_pending.bit, (size_t)s_pending.n);
    s_flush.n = s_pending.n;
    s_pending.n = 0;
    ReleaseSRWLockExclusive(&s_claims_lock);
    pc_pending_areas(&s_flush, area_of);
    hlib_each_session(area_of, flush_session, NULL);
    s_flush.n = 0;
}

/* the game step (one thread at a time), under the fault guard */
void hlib_pause_flush(void) {
    if (s_pending.n > 0) hlib_guarded("pause release", flush_work, NULL);
}

int hlib_energy_pause_bit(void) {
    return pc_energy_bit(hlib_config_int("balance_pause_bit", 11));
}

int hlib_pause_claims(void *obj, int bit) {
    int mask;
    if (!obj) return 0;
    AcquireSRWLockShared(&s_claims_lock);
    mask = pc_mask(&s_claims, hlib_obj_id(obj), bit);
    ReleaseSRWLockShared(&s_claims_lock);
    return mask;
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
