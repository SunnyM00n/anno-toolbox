/* The session the thread works in, under the caller's SEH: the game's thread-local block, session contexts and their
   times, the area scope switch (feeding the session watch) and the synchronised randomness. Start at
   hlib_scope_enter. */
#include "hlib.h"
#include "framework.h"
#include "targets.h"
#include "util.h"
#include <intrin.h>

/* Synchronised randomness: the session's own generator, the one the simulation draws from, reached
   through the engine's thread-local session context (valid on the simulation step and inside a command).
   Peers draw in the same order, so they get the same numbers. */
typedef void *(*RandMgrFn)(void);
typedef unsigned long long (*RangeFn)(void *state, int lo, int hi);

static void *rand_state(void) {
    RandMgrFn mgr = (RandMgrFn)hlib_target(T_SESSION_RANDOM);
    if (!mgr || !hlib_target(T_SIM_RANDOM_U32)) return NULL;
    void *m = mgr();
    return m ? *(void **)((char *)m + T_OFF_RANDOM_STATE) : NULL;
}

int hlib_rand_ok(void) { return rand_state() != NULL; }

uint32_t hlib_rand(void *session, uint32_t upper_exclusive) {
    (void)session;
    if (upper_exclusive <= 1) return 0;
    void *st = rand_state();
    if (!st) return 0;
    return (uint32_t)((RangeFn)hlib_target(T_SIM_RANDOM_U32))(st, 0, (int)(upper_exclusive - 1));
}

/* the game's thread-local block (its TLS slot 0) of the calling thread */
char *hlib_tls_block(void) {
    char **slots = (char **)__readgsqword(0x58);
    return slots ? slots[0] : NULL;
}

void *hlib_session_ctx(void) {
    char *block = hlib_tls_block();
    return block ? *(void **)(block + T_TLS_CTX) : NULL;
}

/* the meta game manager: the session table's holder minus 8 (T_OFF_META_ACTIVE_CTX and the loads hang on it) */
void *hlib_meta_manager(void) {
    void **holder = (void **)hlib_target(T_DATA_SESSION_TABLE);
    return holder && *holder ? (char *)*holder - 8 : NULL;
}

/* the context the camera views: the meta manager's active one (not the thread's own, hlib_session_ctx) */
void *hlib_viewed_ctx(void) {
    char *meta = (char *)hlib_meta_manager();
    return meta ? *(void **)(meta + T_OFF_META_ACTIVE_CTX) : NULL;
}

/* the context of a session index, as the engine's scope guard reads it from the session table */
void *hlib_session_ctx_of(int sid) {
    char *meta = (char *)hlib_meta_manager();
    if (!meta || sid < 0 || sid > 63) return NULL;
    char *ctx = *(char **)(meta + T_OFF_SESSTAB_LIST + (size_t)sid * 8);
    return ctx && *(int *)(ctx + T_OFF_CTX_STATE) != T_CTX_STATE_NONE ? ctx : NULL;
}

int hlib_session_index(void) {
    char *ctx = (char *)hlib_session_ctx();
    return ctx && *(int *)(ctx + T_OFF_CTX_STATE) != T_CTX_STATE_NONE ? *(int16_t *)(ctx + T_OFF_CTX_INDEX) : -1;
}

/* The pause manager's applied game speed (stability_logic.h SL_SPEED_*); 0 when it is not there (no game, not located) */
int hlib_game_speed(int *speed) {
    void **h = hlib_target_ok(T_DATA_PAUSE_MANAGER) ? (void **)hlib_target(T_DATA_PAUSE_MANAGER) : NULL;
    int ok = 0;
    __try {
        unsigned char *v = h ? (unsigned char *)*h : NULL;
        if (v) *speed = *(int *)(v - T_OFF_PAUSE_HOLDER + T_OFF_PAUSE_SPEED), ok = 1;
    } __except (hlib_fault_filter(GetExceptionCode())) {
        ok = 0;
    }
    return ok;
}

int hlib_first_session(void) {
    for (int sid = 0; sid < 64; sid++) {
        char *ctx = (char *)hlib_session_ctx_of(sid);
        int state = ctx ? *(int *)(ctx + T_OFF_CTX_STATE) : T_CTX_STATE_NONE;
        if (state != T_CTX_STATE_NONE) return sid; /* a session there, played or not */
    }
    return -1;
}

/* as the Maintenance tick reads it: the context's clock, in the played states the game clock (sessrec.c) */
long long hlib_meta_time_ms(void) {
    char **clock = (char **)hlib_target(T_DATA_GAME_CLOCK);
    return clock && *clock ? *(long long *)(*clock + T_OFF_GAME_CLOCK_MS) + T_GAME_CLOCK_LEAD_MS : -1;
}

long long hlib_session_time_ms(void) {
    char *ctx = (char *)hlib_session_ctx();
    if (!ctx) return -1;
    int state = *(int *)(ctx + T_OFF_CTX_STATE);
    return hlib_game_time_pick(1, state, *(long long *)(ctx + T_OFF_CTX_TIME), hlib_meta_time_ms());
}

long long hlib_step_time_ms(void) {
    long long t = hlib_session_time_ms();
    return t >= 0 ? t : hlib_meta_time_ms();
}

int hlib_scope_save(HlibScope *s) {
    char *block = hlib_tls_block();
    if (!block) return 0;
    s->ctx = *(void **)(block + T_TLS_CTX);
    s->aux = *(void **)(block + T_TLS_CTX_AUX);
    s->scope = *(void **)(block + T_TLS_SCOPE);
    return 1;
}

int hlib_scope_enter(HlibScope *s, int area_id) {
    char *block = hlib_tls_block();
    char *ctx = area_id > 0 ? (char *)hlib_session_ctx_of(area_id & T_AREA_SESSION_MASK) : NULL;
    if (!block || !ctx || !hlib_scope_save(s)) return 0;
    *(void **)(block + T_TLS_CTX) = ctx;
    *(void **)(block + T_TLS_CTX_AUX) = *(void **)(ctx + T_OFF_CTX_AUX);
    void *area = hlib_island_area(area_id); /* the island area, as the engine's guard puts there (not hlib_area's) */
    if (area) *(void **)(block + T_TLS_SCOPE) = area;
    else { /* the context is the island's session, the scope still the caller's: seen in the log, not guessed at */
        static HlibLogRate rate;
        hlib_log_every(&rate, 60000, "scope: area %#x has no island area, only its session context is entered", area_id);
    }
    hlib_session_note(area_id & T_AREA_SESSION_MASK, hlib_session_key(), ctx, hlib_session_time_ms());
    return 1;
}

void hlib_scope_leave(const HlibScope *s) {
    char *block = hlib_tls_block();
    if (!block) return;
    *(void **)(block + T_TLS_CTX) = s->ctx;
    *(void **)(block + T_TLS_CTX_AUX) = s->aux;
    *(void **)(block + T_TLS_SCOPE) = s->scope;
}

void hlib_each_session(const int area_of[HLIB_SESSION_SLOTS], HlibSidFn fn, void *ctx) {
    for (int sid = 0; sid < HLIB_SESSION_SLOTS; sid++) {
        HlibScope sc;
        if (!area_of[sid] || !hlib_scope_enter(&sc, area_of[sid])) continue;
        fn(sid, ctx);
        hlib_scope_leave(&sc);
    }
}

void *hlib_comp_object(const void *comp) {
    return comp ? *(void *const *)((const char *)comp + T_OFF_COMP_OBJ) : NULL;
}

void hlib_upkeep_sessions(void *const *comps, int n, HlibSidFn fn, void *ctx) {
    int area_of[HLIB_SESSION_SLOTS] = {0};
    for (int i = 0; i < n; i++) {
        void *obj = hlib_comp_object(comps[i]);
        if (obj) area_of[hlib_obj_area(obj) & T_AREA_SESSION_MASK] = hlib_obj_area(obj);
    }
    hlib_each_session(area_of, fn, ctx);
}

void *hlib_session_key(void) {
    void *(*f)(void) = (void *(*)(void))hlib_target(T_SESSION_REGROW);
    return f ? f() : NULL;
}
