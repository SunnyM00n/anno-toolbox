/* Host test of the script wrapper (locks.c, included) with the guard, the log, the lifecycle and the script stack
   stood in: a module that is off or faults answers 0, false or "" by what the function returns. build.cmd test. */
#include "locks.c"
#include <stdio.h>
#include "hosttest.h"

/* the last value pushed: 'n' a number, 'b' a bool, 's' a string */
static char s_kind;
static double s_value;
int hlib_lua_pushnumber(void *L, double v) {
    (void)L;
    s_kind = 'n', s_value = v;
    return 1;
}
int hlib_lua_pushbool(void *L, int b) {
    (void)L;
    s_kind = 'b', s_value = b;
    return 1;
}
int hlib_lua_pushstring(void *L, const char *s, int len) {
    (void)L;
    (void)s;
    s_kind = 's', s_value = len;
    return 1;
}

static int s_open = 1;
int core_lc_lock_open(const HlibLock *k) { return (void)k, s_open; }
static int s_faults, s_fault_module;
void core_lc_fault(int module, const char *site) { (void)site, s_faults++, s_fault_module = module; }
static int s_released, s_released_owner;
int hlib_pause_release_owner(int owner) { return s_released++, s_released_owner = owner, 0; }
int hlib_installing_module(void) { return -1; }
void hlib_logf(const char *fmt, ...) { (void)fmt; }
void hlib_log(const char *line) { (void)line; }
int hlib_guarded(const char *site, HlibThunk fn, void *ctx) {
    (void)site;
    __try {
        fn(ctx);
        return 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}
void hlib_dispatch_budget(int seconds) { (void)seconds; }

static HlibLock g_lock;
static int s_faulting;
static void maybe_fault(void) {
    volatile int *nowhere = NULL;
    if (s_faulting) *nowhere = 1;
}
static int ro_count(void *L) {
    maybe_fault();
    return hlib_lua_pushnumber(L, 7);
}
static int ro_can(void *L) {
    maybe_fault();
    return hlib_lua_pushbool(L, 1);
}
static int ro_name(void *L) {
    maybe_fault();
    return hlib_lua_pushstring(L, "abc", 3);
}
HLIB_LOCKED_SCRIPT(g_lock, ro_count)
HLIB_LOCKED_FLAG(g_lock, ro_can)
HLIB_LOCKED_TEXT(g_lock, ro_name)

/* every wrapper answers with its own type's "nothing" */
static void answers_nothing(void) {
    s_kind = 0;
    CHECK(lua_ro_count(NULL) == 1 && s_kind == 'n' && s_value == 0);
    CHECK(lua_ro_can(NULL) == 1 && s_kind == 'b' && s_value == 0);
    CHECK(lua_ro_name(NULL) == 1 && s_kind == 's' && s_value == 0);
}

/* a module's own fault: off once, the lifecycle told once with its module; a lock never made names none */
static void lock_fault(void) {
    static HlibLock made, bare;
    hlib_lock_init(&made, "made");
    made.module = 3;
    s_faults = 0;
    CHECK(hlib_lock_fault(&made, "why") && made.dead && s_faults == 1 && s_fault_module == 3);
    CHECK(!hlib_lock_fault(&made, "again") && s_faults == 1);
    CHECK(hlib_lock_fault(&bare, "early") && bare.dead && s_fault_module == -1);
}

/* a lock that several modules share for one pause owner (energy and eco): its death, by whichever route, releases the
   owner's claims once, though the faulted module is the other one; a lock with no owner releases nothing */
static void shared_owner(void) {
    static HlibLock shared, plain, script;
    hlib_lock_init(&shared, "shared");
    shared.module = 5, shared.pause_owner = 1;
    s_released = 0;
    CHECK(hlib_lock_fault(&shared, "why") && s_released == 1 && s_released_owner == 1 && s_fault_module == 5);
    CHECK(!hlib_lock_fault(&shared, "again") && s_released == 1);
    hlib_lock_init(&plain, "plain");
    CHECK(hlib_lock_fault(&plain, "why") && s_released == 1);
    hlib_lock_init(&script, "script");
    script.pause_owner = 4;
    s_open = 1, s_faulting = 1;
    for (int i = 0; i < HLIB_SCRIPT_MUTE_AFTER; i++) hlib_locked_script(&script, ro_count, NULL, HLIB_OFF_NUMBER);
    CHECK(script.dead && s_released == 2 && s_released_owner == 4);
    s_faulting = 0;
    {
        static HlibLock run;
        hlib_lock_init(&run, "run");
        run.pause_owner = 2;
        s_faulting = 1;
        CHECK(!hlib_locked(&run, "site", (HlibThunk)ro_count, NULL) && run.dead && s_released == 3 && s_released_owner == 2);
        s_faulting = 0;
    }
}

int main(void) {
    lock_fault();
    shared_owner();
    hlib_lock_init(&g_lock, "test");
    CHECK(lua_ro_count(NULL) == 1 && s_kind == 'n' && s_value == 7);
    CHECK(lua_ro_can(NULL) == 1 && s_kind == 'b' && s_value == 1);
    CHECK(lua_ro_name(NULL) == 1 && s_kind == 's' && s_value == 3);
    s_open = 0; /* the module is off */
    answers_nothing();
    s_open = 1, s_faulting = 1;
    answers_nothing();
    HOSTTEST_END("locks_test");
}
