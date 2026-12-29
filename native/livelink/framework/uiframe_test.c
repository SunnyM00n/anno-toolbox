/* Host test of the scene-reload listeners (uiframe.c over the real module locks, locks.c) with the guard, the log, the
   lifecycle and the hook primitives stood in: a listener that faults switches its module off and does not skip the
   others, a listener past the table is logged. build.cmd test. */
#include "uiframe.c"
#include <stdio.h>
#include "hosttest.h"

static int s_logs;

void hlib_logf(const char *fmt, ...) {
    (void)fmt;
    s_logs++;
}
void hlib_log(const char *line) {
    (void)line;
    s_logs++;
}
int hlib_guarded(const char *site, HlibThunk fn, void *ctx) {
    (void)site;
    __try {
        fn(ctx);
        return 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}
int hlib_installing_module(void) { return -1; }
static int s_faulted_modules;
int hlib_pause_release_owner(int owner) { return (void)owner, 0; }
void core_lc_fault(int module, const char *site) { (void)module, (void)site, s_faulted_modules++; }
int core_lc_lock_open(const HlibLock *k) { return k->ready && !k->dead; }
void hlib_dispatch_budget(int seconds) { (void)seconds; }
int hlib_lua_pushnumber(void *L, double v) { return (void)L, (void)v, 1; }
int hlib_lua_pushbool(void *L, int b) { return (void)L, (void)b, 1; }
int hlib_lua_pushstring(void *L, const char *s, int len) { return (void)L, (void)s, (void)len, 1; }
int hlib_module_open(int module) { return module < 0; }
int hlib_target_ok(int id) { return (void)id, 0; }
int hlib_subscribe(const char *owner, HlibPoint at, HlibLane lane, void *fn) {
    return (void)owner, (void)at, (void)lane, (void)fn, 0;
}
int hlib_dispatch(HlibPoint at, HlibRunner run, void *ctx) { return (void)at, (void)run, (void)ctx, 0; }
int hlib_layers(const char *owner, const HlibLayer *layers, int count) { return (void)owner, (void)layers, (void)count, 0; }
void hlib_point_set_live(HlibPoint at) { (void)at; }

static int s_ran, s_faulting_ran;
static HlibLock g_bad, g_good;
static void faulting(void) {
    volatile int *nowhere = NULL;
    s_faulting_ran++;
    *nowhere = 1;
}
static void counting(void) { s_ran++; }

static void a_fault_switches_its_module_off_and_skips_no_listener(void) {
    int faulted = 0;
    hlib_lock_init(&g_bad, "bad");
    hlib_lock_init(&g_good, "good");
    hlib_on_scenes_reloaded(&g_bad, faulting);
    hlib_on_scenes_reloaded(&g_good, counting);
    __try {
        hlib_scenes_reloaded();
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        faulted = 1; /* the fault reached the caller (the live link's request) */
    }
    CHECK(!faulted && s_ran == 1);
    CHECK(g_bad.dead && !g_good.dead && s_faulted_modules == 1);
    hlib_scenes_reloaded(); /* the module that is off is told no more */
    CHECK(s_faulting_ran == 1 && s_ran == 2);
}

static void a_listener_past_the_table_is_logged(void) {
    while (hlib_scenes_owned(-1) < MAX_RELOADED) hlib_on_scenes_reloaded(&g_good, counting);
    s_logs = 0;
    hlib_on_scenes_reloaded(&g_good, counting);
    CHECK(s_logs == 1 && hlib_scenes_owned(-1) == MAX_RELOADED);
}

int main(void) {
    a_fault_switches_its_module_off_and_skips_no_listener();
    a_listener_past_the_table_is_logged();
    HOSTTEST_END("uiframe_test");
}
