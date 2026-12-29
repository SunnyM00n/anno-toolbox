/* The engine's event bus as subscriptions (hlib.h hlib_on_engine_event): a module names an engine event and a lane;
   the framework hands the engine one delegate per event and lane through the dispatcher's own listener add, and the
   engine calls it on that lane (8 the simulation's, 10 the UI's) at its dispatch point. The listener add, the
   dispatcher, the invoker and the descriptors are rows of build117.h (placed on 3.0 2026-11-14); where one does not
   resolve the subscriptions are kept and logged, and the modules keep their older paths (hlib_engine_event_live). */
#include "framework.h"
#include "targets.h"

#define BUS_MAX 8 /* subscribers per event and lane */

typedef void (*AddFn)(void *dispatcher, unsigned long long lane, void *descriptor, void *delegate);

static const int s_descriptor[HLIB_EV_COUNT] = {
    [HLIB_EV_META_GAME_UNLOADED] = T_EVT_META_UNLOADED,
    [HLIB_EV_SESSION_LOADED] = T_EVT_SESSION_LOADED,
    [HLIB_EV_DESYNC_DETECTED] = T_EVT_DESYNC,
};
static const char *const s_name[HLIB_EV_COUNT] = {
    [HLIB_EV_META_GAME_UNLOADED] = "MetaGameUnloaded",
    [HLIB_EV_SESSION_LOADED] = "SessionLoaded",
    [HLIB_EV_DESYNC_DETECTED] = "MPDeSyncDetected",
};

typedef struct {
    const char *owner[BUS_MAX];
    HlibEventFn fn[BUS_MAX];
    int module[BUS_MAX]; /* the installing module (the lifecycle's gate), -1 the framework's */
    volatile LONG dead[BUS_MAX];
    volatile int n; /* read by the delivery while a later subscriber is added: the entry is complete before n counts it */
    int live;       /* its delegate is added */
    unsigned char delegate[T_DELEGATE_SIZE]; /* lives as long as the process: the engine keeps a pointer to it */
} Route;

static Route s_route[HLIB_EV_COUNT][2]; /* [event][HLIB_SIM, HLIB_PRESENT] */
static SRWLOCK s_bus_lock = SRWLOCK_INIT;
static volatile LONG s_dirty; /* a subscriber was taken since the last connect pass */

typedef struct {
    HlibEventFn fn;
    const void *payload;
} BusCall;
static void bus_one(void *p) { ((BusCall *)p)->fn(((BusCall *)p)->payload); }

/* the delegate's function: rcx the route (the delegate's object), rdx the event's payload */
static void bus_deliver(void *ctx, const void *payload) {
    Route *r = (Route *)ctx;
    for (int i = 0; i < r->n; i++) {
        BusCall c = {r->fn[i], payload};
        if (r->dead[i] || !hlib_module_open(r->module[i])) continue; /* open for all with the switch lifecycle off */
        if (!hlib_guarded(r->owner[i], bus_one, &c)) InterlockedExchange(&r->dead[i], 1);
    }
}

int hlib_on_engine_event(const char *owner, HlibEngineEvent ev, HlibLane lane, HlibEventFn fn) {
    if ((int)ev < 0 || ev >= HLIB_EV_COUNT || !fn || (lane != HLIB_SIM && lane != HLIB_PRESENT)) return 0;
    AcquireSRWLockExclusive(&s_bus_lock);
    Route *r = &s_route[ev][lane];
    int ok = r->n < BUS_MAX;
    if (ok) {
        int at = r->n;
        r->owner[at] = owner;
        r->module[at] = hlib_installing_module();
        r->fn[at] = fn;
        MemoryBarrier();
        r->n = at + 1; /* a route already live delivers to it from its next event; a new one is added by the next UI frame */
        InterlockedExchange(&s_dirty, 1);
    }
    ReleaseSRWLockExclusive(&s_bus_lock);
    if (!ok) hlib_logf("bus: %s's subscription to %s not taken (no room)", owner, s_name[ev]);
    return ok;
}

int hlib_bus_owned(int module) {
    int n = 0;
    for (int e = 0; e < HLIB_EV_COUNT; e++)
        for (int lane = HLIB_SIM; lane <= HLIB_PRESENT; lane++)
            for (int i = 0; i < s_route[e][lane].n; i++) n += s_route[e][lane].module[i] == module;
    return n;
}

int hlib_engine_event_live(HlibEngineEvent ev, HlibLane lane) {
    return (int)ev >= 0 && ev < HLIB_EV_COUNT && (lane == HLIB_SIM || lane == HLIB_PRESENT) && s_route[ev][lane].live > 0;
}

/* One listener add per route (event and lane) that has subscribers. The engine connects a listener at once only on
   the lane's own thread (or in its single-thread start); on any other thread the add is queued into the caller's
   section, and a thread the engine does not know stops it ("Invalid current section!" R88). The library's own thread
   is such a thread, so the adds are made from UI frames (the engine's UI thread, there from the title on). A route
   is added once, by the first frame after its first subscriber; a later subscriber of a live route is delivered to
   by the route's delegate from the next event. */
static int s_armed; /* hlib_bus_install asked once */

static void bus_connect(void) {
    AddFn add = (AddFn)hlib_target(T_EVENT_LISTENER_ADD);
    void **dispatcher = (void **)hlib_target(T_DATA_EVENT_DISPATCHER);
    void *invoker = hlib_target(T_DELEGATE_INVOKE_OBJECT);
    int count[HLIB_EV_COUNT][2], any = 0;
    AcquireSRWLockExclusive(&s_bus_lock);
    for (int e = 0; e < HLIB_EV_COUNT; e++)
        for (int lane = HLIB_SIM; lane <= HLIB_PRESENT; lane++) {
            count[e][lane] = s_route[e][lane].live ? 0 : s_route[e][lane].n;
            any |= count[e][lane] > 0;
        }
    ReleaseSRWLockExclusive(&s_bus_lock);
    if (!any) return;
    if (!add || !dispatcher || !*dispatcher || !invoker) {
        hlib_log("bus: the listener add did not resolve when the UI frame came, the subscriptions are not connected");
        return;
    }
    hlib_log("bus: connecting the subscriptions on the UI thread (a UI frame)");
    for (int e = 0; e < HLIB_EV_COUNT; e++)
        for (int lane = HLIB_SIM; lane <= HLIB_PRESENT; lane++) {
            Route *r = &s_route[e][lane];
            void *descriptor = hlib_target(s_descriptor[e]);
            if (!count[e][lane]) continue;
            if (!descriptor) {
                hlib_logf("bus: the %s event's descriptor is not on this build, %d subscriber(s) idle", s_name[e], count[e][lane]);
                r->live = -1; /* said once; its subscribers stay idle */
                continue;
            }
            *(void **)(r->delegate + T_OFF_DELEGATE_FN) = (void *)bus_deliver;
            *(void **)(r->delegate + T_OFF_DELEGATE_OBJECT) = r;
            *(void **)(r->delegate + T_OFF_DELEGATE_INVOKER) = invoker;
            unsigned long long id = (unsigned long long)(lane == HLIB_SIM ? T_EVENT_LANE_SIM : T_EVENT_LANE_UI) << 32 | 1;
            add(*dispatcher, id, descriptor, r->delegate); /* queued by the engine when the lane is not this thread's */
            r->live = 1;
            hlib_logf("bus: %s on the %s lane reaches %d subscriber(s)", s_name[e], lane == HLIB_SIM ? "simulation" : "UI",
                       count[e][lane]);
        }
}

/* the UI frame's listener: a frame after a new subscriber connects what is new; every other frame costs one exchange */
static void bus_frame(void *ui) {
    (void)ui;
    if (InterlockedCompareExchange(&s_dirty, 0, 1)) bus_connect();
}
/* called by the core's passes (any thread): arms the first-frame connect once there is a subscriber and the listener add
   resolved; on the final pass it says what stays unconnected */
void hlib_bus_install(int final) {
    if (s_armed) return;
    int wanted = 0;
    for (int e = 0; e < HLIB_EV_COUNT; e++) wanted += s_route[e][HLIB_SIM].n + s_route[e][HLIB_PRESENT].n;
    if (!hlib_target_ok(T_EVENT_LISTENER_ADD) || !hlib_target_ok(T_DATA_EVENT_DISPATCHER) || !hlib_target_ok(T_DELEGATE_INVOKE_OBJECT)) {
        if (!final) return;
        s_armed = 1;
        hlib_logf("bus: %d subscription(s) to engine events wait: the listener add did not resolve on this build, "
                   "their modules keep their older paths",
                   wanted);
        return;
    }
    if (!hlib_target_ok(T_UI_FRAME) && !final) return; /* the frame's own target is still polled */
    s_armed = 1;
    if (hlib_on_ui_frame("bus", bus_frame))
        hlib_logf("bus: %d subscription(s) so far, connected on UI frames (the library's own thread is not the engine's)", wanted);
    else
        hlib_logf("bus: %d subscription(s) to engine events wait: no UI frame to connect them from, their modules keep their "
                   "older paths",
                   wanted);
}
