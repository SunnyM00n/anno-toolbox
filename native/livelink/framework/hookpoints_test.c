/* Host test of the shared engine points (hookpoints.c, with the layer placement stubbed): one layer per point, the
   listeners last-registered first, the engine's arguments passed through, a refusal seen by the later ones, and a
   failed placement. build.cmd test. */
#define _CRT_SECURE_NO_WARNINGS
#include "hookpoints.c"
#include <string.h>
#include "hosttest.h"

static int s_layers, s_layers_ok = 1, s_target_ok = 1;
static void *s_observer[8]; /* the failure test places more layers than the first two tests read */

int hlib_target_ok(int id) { return (void)id, s_target_ok; }
void hlib_logf(const char *fmt, ...) { (void)fmt; }
int hlib_layers(const char *owner, const HlibLayer *l, int count) {
    (void)owner, (void)count;
    if (!s_layers_ok) return 0;
    s_observer[s_layers++] = l->fn;
    return 1;
}

static char s_order[64];
static long long s_args[12];
static int s_result;

static int *engine_run(int *out, long long guid, long long a3, long long a4, long long a5, float *pos, long long a7,
                       long long a8, long long a9, long long a10, long long a11, long long a12) {
    long long got[12] = {(long long)out, guid, a3, a4, a5, (long long)pos, a7, a8, a9, a10, a11, a12};
    memcpy(s_args, got, sizeof(got));
    strcat(s_order, "e");
    return out;
}
static void *engine_tick(void *sys, char paused) { return strcat(s_order, "e"), (void)paused, sys; }

static void first(const HlibPlacement *p) { strcat(s_order, *p->result ? "A" : "a"); }
static void second(const HlibPlacement *p) {
    strcat(s_order, "b");
    CHECK(p->building == 77 && p->pos[1] == 2.0f);
    *p->result = 2;
}
static void unit_first(void *sys) { strcat(s_order, sys ? "a" : "?"); }
static void unit_second(void *sys) { strcat(s_order, sys ? "b" : "?"); }

static void test_placement(void) {
    CHECK(hlib_on_placement("one", first) && hlib_on_placement("two", second));
    CHECK(s_layers == 1); /* one layer for both */
    o_run = engine_run;
    float pos[2] = {1.0f, 2.0f};
    int *r = ((RunFn)s_observer[0])(&s_result, 77, 3, 4, 5, pos, 7, 8, 9, 10, 11, 12);
    CHECK(r == &s_result && s_result == 2);
    CHECK(!strcmp(s_order, "ebA")); /* the original, the last registered, then the first, which sees the refusal */
    for (int i = 2; i < 5; i++) CHECK(s_args[i] == i + 1);
    for (int i = 6; i < 12; i++) CHECK(s_args[i] == i + 1);
}

static void test_units(void) {
    s_order[0] = 0;
    CHECK(hlib_on_units_stepped("one", unit_first) && hlib_on_units_stepped("two", unit_second));
    CHECK(s_layers == 2);
    o_tick = engine_tick;
    int sys;
    UnitTickFn step = (UnitTickFn)s_observer[1];
    CHECK(step(&sys, 0) == &sys && !strcmp(s_order, "eba"));
    s_order[0] = 0;
    step(&sys, 1); /* paused: the engine's step only */
    step(NULL, 0);
    CHECK(!strcmp(s_order, "ee"));
}

static void test_failures(void) {
    HlibSharedPoint p = {0};
    HlibLayer l = {0};
    s_layers_ok = 0;
    CHECK(!hlib_shared_add(&p, "x", (void *)unit_first, &l));
    s_layers_ok = 1;
    CHECK(!hlib_shared_add(&p, "y", (void *)unit_second, &l)); /* the placement failed: nobody rides it */
    CHECK(p.list.n == 0);
    HlibSharedPoint q = {0};
    for (int i = 0; i < HLIB_LISTENERS_MAX; i++) CHECK(hlib_shared_add(&q, "z", (void *)unit_first, &l));
    CHECK(!hlib_shared_add(&q, "z", (void *)unit_first, &l) && q.list.n == HLIB_LISTENERS_MAX);
    s_target_ok = 0;
    HlibSharedPoint n = {0};
    CHECK(!hlib_shared_add(&n, "t", (void *)unit_first, &l) && !n.placed);
}

int main(void) {
    test_placement();
    test_units();
    test_failures();
    HOSTTEST_END("hookpoints_test");
}
