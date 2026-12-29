/* Host test of the engine event bus (bus.c included: the test sets its state): the listener adds are made from the first
   UI frame and never by the pass that arms them (that runs on the library's own thread), once only; what subscribed before
   that frame is connected and delivered, what comes after is refused; a build without the listener add or without a UI
   frame connects nothing and says so. build.cmd test. */
#include "hlib.h"
#include "bus.c"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

static int s_have_add = 1, s_frame_takes = 1, s_no_desync, s_adds, s_calls_a, s_calls_b;
static HlibUiFrameFn s_frame_fn;
static void *s_dispatcher_obj = &s_adds, **s_dispatcher = &s_dispatcher_obj;
static char s_logged[2500];

static void fake_add(void *d, unsigned long long id, void *descriptor, void *delegate) {
    (void)d, (void)id, (void)descriptor, (void)delegate;
    s_adds++;
}
void *hlib_target(int id) {
    switch (id) {
    case T_EVENT_LISTENER_ADD: return s_have_add ? (void *)fake_add : NULL;
    case T_DATA_EVENT_DISPATCHER: return &s_dispatcher;
    case T_DELEGATE_INVOKE_OBJECT: return (void *)fake_add;
    case T_EVT_DESYNC: return s_no_desync ? NULL : &s_adds;
    case T_EVT_META_UNLOADED:
    case T_EVT_SESSION_LOADED: return &s_adds;
    case T_UI_FRAME: return (void *)fake_add;
    default: return NULL;
    }
}
int hlib_target_ok(int id) { return hlib_target(id) != NULL; }
int hlib_on_ui_frame(const char *owner, HlibUiFrameFn fn) { return (void)owner, s_frame_takes ? (s_frame_fn = fn, 1) : 0; }
int hlib_installing_module(void) { return -1; }
int hlib_module_open(int module) { return (void)module, 1; }
int hlib_guarded(const char *site, HlibThunk fn, void *ctx) { return (void)site, fn(ctx), 1; }
void hlib_log(const char *msg) { snprintf(s_logged + strlen(s_logged), sizeof s_logged - strlen(s_logged), "%s\n", msg); }
void hlib_logf(const char *fmt, ...) {
    char line[300];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    hlib_log(line);
}

/* a bus that was never armed: the routes, the arm and the log as at the start */
static void fresh(void) {
    memset(s_route, 0, sizeof s_route);
    s_dirty = 0, s_armed = 0, s_adds = 0, s_frame_fn = NULL, s_logged[0] = 0;
}

static void on_a(const void *p) { (void)p, s_calls_a++; }
static void on_b(const void *p) { (void)p, s_calls_b++; }

int main(void) {
    /* two subscribers before the install: one per lane */
    CHECK(hlib_on_engine_event("a", HLIB_EV_META_GAME_UNLOADED, HLIB_SIM, on_a) == 1);
    CHECK(hlib_on_engine_event("b", HLIB_EV_SESSION_LOADED, HLIB_PRESENT, on_b) == 1);

    /* the pass that arms it (the library's thread) makes no listener add, only asks for the UI frame, once */
    hlib_bus_install(0);
    CHECK(s_adds == 0 && s_frame_fn == bus_frame && strstr(s_logged, "connected on UI frames"));
    s_frame_fn = NULL;
    hlib_bus_install(1);
    CHECK(s_adds == 0 && s_frame_fn == NULL); /* not armed twice */
    s_frame_fn = bus_frame;

    /* the first frame connects both routes (lane 8 simulation, lane 10 UI); the frames after it add nothing */
    s_frame_fn(NULL);
    CHECK(s_adds == 2 && strstr(s_logged, "connecting the subscriptions on the UI thread"));
    s_frame_fn(NULL);
    CHECK(s_adds == 2); /* no new subscriber: a frame adds nothing */
    CHECK(hlib_engine_event_live(HLIB_EV_META_GAME_UNLOADED, HLIB_SIM) && hlib_engine_event_live(HLIB_EV_SESSION_LOADED, HLIB_PRESENT));
    s_frame_fn(NULL), s_frame_fn(NULL);
    hlib_bus_install(1);
    CHECK(s_adds == 2);
    CHECK(strstr(s_logged, "SessionLoaded on the UI lane reaches 1") && strstr(s_logged, "MetaGameUnloaded on the simulation lane reaches 1"));

    /* what subscribed before the frame is delivered */
    bus_deliver(&s_route[HLIB_EV_META_GAME_UNLOADED][HLIB_SIM], NULL);
    bus_deliver(&s_route[HLIB_EV_SESSION_LOADED][HLIB_PRESENT], NULL);
    CHECK(s_calls_a == 1 && s_calls_b == 1);

    /* a module that settles later: on a live route it is delivered to by the same delegate, no second add; on a route
       with no listener yet the next frame adds one; a route that is full refuses */
    CHECK(hlib_on_engine_event("late", HLIB_EV_META_GAME_UNLOADED, HLIB_SIM, on_b) == 1);
    CHECK(hlib_on_engine_event("late", HLIB_EV_DESYNC_DETECTED, HLIB_SIM, on_a) == 1);
    bus_deliver(&s_route[HLIB_EV_META_GAME_UNLOADED][HLIB_SIM], NULL);
    CHECK(s_calls_a == 2 && s_calls_b == 2);
    s_frame_fn(NULL);
    CHECK(s_adds == 3 && hlib_engine_event_live(HLIB_EV_DESYNC_DETECTED, HLIB_SIM));
    s_frame_fn(NULL);
    CHECK(s_adds == 3);
    for (int i = 0; i < BUS_MAX; i++) hlib_on_engine_event("fill", HLIB_EV_DESYNC_DETECTED, HLIB_SIM, on_a);
    CHECK(hlib_on_engine_event("over", HLIB_EV_DESYNC_DETECTED, HLIB_SIM, on_a) == 0 && strstr(s_logged, "over's subscription to MPDeSyncDetected not taken"));

    /* a build with no UI frame to connect from: nothing is connected, and it is said */
    fresh();
    s_frame_takes = 0;
    CHECK(hlib_on_engine_event("a", HLIB_EV_META_GAME_UNLOADED, HLIB_SIM, on_a) == 1);
    hlib_bus_install(0);
    CHECK(s_adds == 0 && strstr(s_logged, "no UI frame to connect them from"));
    s_frame_takes = 1;

    /* a build whose listener add did not resolve: the final pass says so, no frame is asked for */
    fresh();
    s_have_add = 0;
    CHECK(hlib_on_engine_event("a", HLIB_EV_META_GAME_UNLOADED, HLIB_SIM, on_a) == 1);
    hlib_bus_install(0);
    CHECK(s_frame_fn == NULL && s_armed == 0); /* waits for the final pass */
    hlib_bus_install(1);
    CHECK(s_adds == 0 && s_frame_fn == NULL && strstr(s_logged, "listener add did not resolve on this build"));

    /* no subscribers yet: the frame is still asked for, so a module that settles later is connected */
    fresh();
    s_have_add = 1;
    hlib_bus_install(1);
    CHECK(s_frame_fn == bus_frame && s_armed == 1 && s_adds == 0);
    s_frame_fn(NULL);
    CHECK(s_adds == 0);
    CHECK(hlib_on_engine_event("a", HLIB_EV_META_GAME_UNLOADED, HLIB_SIM, on_a) == 1);
    s_frame_fn(NULL);
    CHECK(s_adds == 1);

    /* an event whose descriptor is missing on this build: its subscribers stay idle and it is not live (0, as the header says) */
    fresh();
    s_no_desync = 1;
    hlib_bus_install(1);
    CHECK(hlib_on_engine_event("a", HLIB_EV_DESYNC_DETECTED, HLIB_SIM, on_a) == 1);
    s_frame_fn(NULL);
    CHECK(s_adds == 0 && strstr(s_logged, "descriptor is not on this build") && hlib_engine_event_live(HLIB_EV_DESYNC_DETECTED, HLIB_SIM) == 0);
    HOSTTEST_END("bus_test");
}
