/* Shared engine points more than one module acts on, each one layer placed by its first listener: the placement's
   verdict and a session's unit step. A listener keeps its own gate, lock and guard, as its layer did; they run
   last-registered first (listeners_logic.h). Start at hlib_on_placement; hookpoints_test.c covers it. */
#include "framework.h"
#include "targets.h"

int hlib_shared_add(HlibSharedPoint *p, const char *owner, void *fn, const HlibLayer *layer) {
    if (!fn || !hlib_target_ok(layer->target)) return 0;
    if (!p->placed) p->placed = hlib_layers(owner, layer, 1) ? 1 : 2; /* installs run one after another */
    if (p->placed != 1) return 0;
    if (hlib_listeners_add(&p->list, fn)) return 1;
    hlib_logf("hook points: no room for another listener, %s's is dropped", owner);
    return 0;
}

/* the placement's verdict */
typedef int *(*RunFn)(int *, long long, long long, long long, long long, float *, long long, long long, long long,
                      long long, long long, long long);
static RunFn o_run;
static HlibSharedPoint s_placement;

static int *placement_observer(int *out, long long guid, long long a3, long long a4, long long a5, float *pos,
                               long long a7, long long a8, long long a9, long long a10, long long a11, long long a12) {
    int *r = o_run(out, guid, a3, a4, a5, pos, a7, a8, a9, a10, a11, a12);
    HlibPlacement p = {out, (uint32_t)guid, pos};
    for (LONG i = s_placement.list.n - 1; i >= 0; i--) ((HlibPlacementFn)s_placement.list.fn[i])(&p);
    return r;
}

int hlib_on_placement(const char *owner, HlibPlacementFn fn) {
    const HlibLayer l = {T_BUILD_PLACEMENT, HLIB_AFTER, (void *)placement_observer, (void **)&o_run, 0};
    return hlib_shared_add(&s_placement, owner, (void *)fn, &l);
}

/* a session's unit step */
typedef void *(*UnitTickFn)(void *sys, char paused);
static UnitTickFn o_tick;
static HlibSharedPoint s_units;

static void *units_observer(void *sys, char paused) {
    void *r = o_tick(sys, paused);
    if (sys && !paused)
        for (LONG i = s_units.list.n - 1; i >= 0; i--) ((HlibUnitsStepFn)s_units.list.fn[i])(sys);
    return r;
}

int hlib_on_units_stepped(const char *owner, HlibUnitsStepFn fn) {
    const HlibLayer l = {T_UNIT_TICK, HLIB_AFTER, (void *)units_observer, (void **)&o_tick, 0};
    return hlib_shared_add(&s_units, owner, (void *)fn, &l);
}
