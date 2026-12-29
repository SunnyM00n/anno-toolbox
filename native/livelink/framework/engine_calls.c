/* The engine's quest manager, effect manager, asset unlock and relock, effect start and story line start, each called
   for a participant: the thread's acting participant is set for the call and put back after it, also when the engine call
   faults (a fault is caught by the guard above, which does not know the participant). Start at hlib_unlock_asset. */
#include "hlib.h"
#include "engine_calls.h"
#include "targets.h"

/* the managers hang 8 bytes into the holder the data target names */
static void *manager_of(int target) {
    void **h = (void **)hlib_target(target);
    return h && *h ? (char *)*h - 8 : NULL;
}
void *hlib_buildmode_mgr(void) {
    void *(*get)(void) = (void *(*)(void))hlib_target(T_BUILDMODE_MGR_GET);
    return get ? get() : NULL;
}
char *hlib_island_record(int island_id) {
    void *(*imgr)(void) = (void *(*)(void))hlib_target(T_SESSION_ISLANDMGR);
    char *(*find)(void *, short) = (char *(*)(void *, short))hlib_target(T_ISLANDMGR_FIND);
    void *m = imgr && find ? imgr() : NULL;
    return m ? find(m, (short)island_id) : NULL;
}
uint32_t hlib_slots_take(void *slots, uint32_t item, uint32_t amount) {
    typedef uint64_t (*TakeFn)(void *, uint32_t, uint32_t, char);
    TakeFn take = (TakeFn)hlib_target(T_ITEM_SLOTS_REMOVE);
    return take && slots ? (uint32_t)take(slots, item, amount, 1) : 0;
}

uint32_t hlib_slots_take_in(int area_id, void *slots, uint32_t item, uint32_t amount) {
    HlibScope sc;
    int in = hlib_target_ok(T_ITEM_SLOTS_REMOVE) && slots ? hlib_scope_enter(&sc, area_id) : 0;
    uint32_t taken = hlib_slots_take(slots, item, amount);
    if (in) hlib_scope_leave(&sc);
    return taken;
}

void *hlib_quest_manager(void) { return manager_of(T_DATA_QUEST_MANAGER); }
void *hlib_effect_manager(void) { return manager_of(T_DATA_EFFECT_MANAGER); }

int hlib_unlock_asset(uint32_t participant, uint32_t guid) {
    typedef unsigned long long (*UnlockFn)(void *, uint32_t, uint32_t, void *);
    UnlockFn u = (UnlockFn)hlib_target(T_UNLOCK_ASSET);
    if (!u) return 0;
    uint32_t old = hlib_set_participant(participant);
    __try {
        u(NULL, guid, participant, NULL);
    } __finally {
        hlib_set_participant(old);
    }
    return 1;
}

int hlib_relock_asset(uint32_t participant, uint32_t guid) {
    typedef void *(*RelockFn)(void *, uint32_t);
    RelockFn f = (RelockFn)hlib_target(T_UNLOCK_RELOCK_NET);
    if (!f) return 0;
    uint32_t old = hlib_set_participant(participant);
    __try {
        f(NULL, guid);
    } __finally {
        hlib_set_participant(old);
    }
    return 1;
}

int hlib_effect_start_stop(uint32_t participant, uint32_t effect, unsigned long long *where, int on, int stop_first) {
    typedef char (*StartStopFn)(void *, uint32_t, unsigned long long *, char, uint32_t);
    StartStopFn f = (StartStopFn)hlib_target(T_EFFECT_START_STOP);
    void *mgr = hlib_effect_manager();
    char ok = 0;
    if (!f || !mgr) return -1;
    uint32_t old = hlib_set_participant(participant);
    __try {
        if (stop_first) f(mgr, effect, where, 0, 0);
        ok = on || !stop_first ? f(mgr, effect, where, (char)on, 0) : 1;
    } __finally {
        hlib_set_participant(old);
    }
    return ok != 0;
}

int hlib_story_start(uint32_t participant, uint32_t storyline, uint32_t out[4]) {
    typedef void *(*StartFn)(void *, uint32_t *, uint32_t, uint32_t, unsigned long long *);
    StartFn start = (StartFn)hlib_target(T_QUEST_START_STORYLINE);
    void *qm = hlib_quest_manager();
    unsigned long long where = 0; /* no place: the participant's own, as the action with no area passes */
    out[0] = out[1] = out[2] = out[3] = 0;
    if (!start || !qm) return -1;
    uint32_t old = hlib_set_participant(participant);
    __try {
        start(qm, out, participant, storyline, &where);
    } __finally {
        hlib_set_participant(old);
    }
    return out[0] && out[1] && out[2];
}