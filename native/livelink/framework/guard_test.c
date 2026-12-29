/* Host test of the SEH guard (guard.c, the engine's thread block stood in by a variable): a call that ends by a fault
   or an exception puts the acting participant back, a saved 0 as well, and one that ends cleanly leaves what it set.
   build.cmd test. */
#include "core_int.h"
#include "framework.h"
#include <stdio.h>
#include "hosttest.h"

static uint32_t g_block;     /* the thread block's acting participant */
static int g_has_block = 1;  /* 0: a thread without the block */
static int g_scope_left;

uint32_t hlib_current_participant(void) { return g_has_block ? g_block : 0; }
uint32_t hlib_set_participant(uint32_t p) {
    uint32_t old = g_block;
    if (!g_has_block) return 0;
    g_block = p;
    return old;
}
int hlib_scope_save(HlibScope *s) { return (void)s, 1; }
void hlib_scope_leave(const HlibScope *s) { (void)s, g_scope_left++; }
void hlib_log_every(HlibLogRate *r, unsigned ms, const char *fmt, ...) { (void)r, (void)ms, (void)fmt; }
int hlib_in_image(const void *p) { return (void)p, 0; }
unsigned long long hlib_exe_addr(const void *p) { return (void)p, 0; }

static void switch_then_fault(void *ctx) {
    (void)ctx;
    hlib_set_participant(7);
    RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL);
}
static void switch_clean(void *ctx) {
    (void)ctx;
    hlib_set_participant(7);
}
static void switch_then_cpp(void *ctx) {
    (void)ctx;
    hlib_set_participant(7);
    RaiseException(0xE06D7363, 0, 0, NULL); /* a C++ exception: the guard passes it on, the participant still goes back */
}

static int cpp_passes_through(void) {
    __try {
        hlib_guarded("guard_test cpp", switch_then_cpp, NULL);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 1;
    }
    return 0;
}

static int g_steps_run, g_step_arg;
static void step_ok(int arg) { g_steps_run++, g_step_arg = arg; }
static void step_fault(int arg) { (void)arg, RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL); }

int main(void) {
    /* a list of steps: one that faults is counted and the ones after it still run, each with the same argument */
    static const HlibGuardStep steps[] = {{"step a", step_ok}, {"step b", step_fault}, {"step c", step_ok}};
    CHECK(hlib_guard_each(steps, 3, 5) == 1 && g_steps_run == 2 && g_step_arg == 5);
    CHECK(hlib_guard_each(steps, 0, 0) == 0);
    g_scope_left = 0; /* the faulting step left its scope: counted from here for the checks below */
    g_block = 3;
    CHECK(hlib_guarded("guard_test fault", switch_then_fault, NULL) == 0);
    CHECK(g_block == 3 && g_scope_left == 1); /* back to the saved one, the scope too */
    g_block = 0; /* the thread acted for nobody: 0 is put back as well */
    CHECK(hlib_guarded("guard_test zero", switch_then_fault, NULL) == 0);
    CHECK(g_block == 0);
    g_block = 3;
    CHECK(hlib_guarded("guard_test clean", switch_clean, NULL) == 1);
    CHECK(g_block == 7); /* an ordinary end leaves what the call set */
    g_block = 3;
    CHECK(cpp_passes_through() && g_block == 3);
    g_has_block = 0; /* no block: nothing to read or write, and no crash */
    CHECK(hlib_guarded("guard_test no block", switch_then_fault, NULL) == 0);
    HOSTTEST_END("guard_test");
}
