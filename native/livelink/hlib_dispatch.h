/* The helper library's dispatch at the game's safe points, its engine events and the game setup's readouts. hlib.h
   includes this file at its end; it uses the core's types. */
#ifndef HLIB_DISPATCH_H
#define HLIB_DISPATCH_H

#include "hlib.h"

/* Dispatch at 117's safe points (dispatch.c). A module subscribes a function of the point's type with the lane it
   works on: simulation (lockstep, the same on every peer) or presentation (each client's own, reads only). A
   simulation subscriber on a presentation point is refused. Subscribers run in the order they came, each guarded.
   The typed helpers below are the usual way in. */
typedef enum {
    HLIB_AT_AREA_STEP,    /* HlibTickFn: each island area's step, in its session's context (tick.c) */
    HLIB_AT_UPKEEP,       /* HlibBuildingsFn: the upkeep pass over a session's buildings (events.c) */
    HLIB_AT_META_STEP,    /* HlibMetaFn: once per meta step, game-wide, no session (events.c) */
    HLIB_AT_SESSION_STEP, /* HlibSessionStepFn: a session's step before its areas (tick.c, the manager's slot) */
    HLIB_AT_POST_SESSION, /* HlibSessionStepFn: after the session's areas, one thread (tick.c, the manager's slot) */
    HLIB_AT_FACTORY,      /* HlibFactoryFn: a factory cycle's start or end (events.c) */
    HLIB_AT_MAP_LOADED,   /* HlibMapFn: a new session's map (events.c) */
    HLIB_AT_COMMAND,      /* HlibCommandFn: a synced command, the first that takes it (events.c) */
    HLIB_AT_SESSION_END,  /* HlibSessionFn: a session key's session is over (session.c) */
    HLIB_AT_UI_FRAME,     /* HlibUiFrameFn: once per UI frame, UI thread, presentation only (uiframe.c) */
    HLIB_AT_GAME_STEP,    /* HlibMetaFn: game-wide work once per step (tick.c, events.c; hlib_on_game_step) */
    HLIB_AT_COUNT
} HlibPoint;
typedef enum { HLIB_SIM, HLIB_PRESENT } HlibLane;
int hlib_subscribe(const char *owner, HlibPoint at, HlibLane lane, void *fn); /* 1 taken */
/* 1 once the point's source is in place on this build (its subscribers are called); a module that keeps an older
   path for a point whose target may be planned asks this before it leaves that path */
int hlib_point_live(HlibPoint at);
/* The heartbeats (dispatch.c): when a point last ran (GetTickCount64 ms, 0 never) and on which thread; the present's
   beat comes from a module that wraps the swap chain's Present (0 when none does). The crash report's stall watch
   reads them from its own thread. */
uint64_t hlib_point_last(HlibPoint at, uint32_t *thread);
void hlib_present_beat(void);
uint64_t hlib_present_last(uint32_t *thread);
typedef void (*HlibSessionStepFn)(void *session_manager); /* the stepped session's game session manager */
/* Game-wide simulation work once per step, the same on every peer and outside the parallel area jobs: the first
   session's post-session step once it has run in its session's context, the meta step until then (lane 8; whether
   the meta step runs beside the session jobs is open). Replaces the "lead pass" inside an area job. */
void hlib_on_game_step(const char *owner, HlibMetaFn fn);
long long hlib_step_time_ms(void); /* game time where the game step runs: the session's there, else the meta clock */
/* A player's meta storage changed from an area job (the upkeep pass, the area step): the change is summed per player
   and product and paid in that session's post-session step, after its areas, in GUID order, so no two area jobs
   write one player's meta storage at once. Until that step is live the change is made at once, as hlib_meta_add. A
   module that pays this way calls hlib_meta_later_use in install(). 1 when queued or made. */
void hlib_meta_later_use(const char *owner);
int hlib_meta_add_later(uint32_t participant, uint32_t product, int amount);
/* Engine events as subscriptions (bus.c): the engine's own listener add delivers the event on a lane, the simulation's
   (8, every peer at the same point) or the UI's (10). Subscribe in install(); fn gets the event's payload, guarded.
   Where the listener add or a descriptor does not resolve nothing is delivered and hlib_engine_event_live says 0, so
   a module keeps its older path meanwhile. */
typedef enum { HLIB_EV_META_GAME_UNLOADED, HLIB_EV_SESSION_LOADED, HLIB_EV_DESYNC_DETECTED, HLIB_EV_COUNT } HlibEngineEvent;
typedef void (*HlibEventFn)(const void *payload);
int hlib_on_engine_event(const char *owner, HlibEngineEvent ev, HlibLane lane, HlibEventFn fn); /* 1 kept */
int hlib_engine_event_live(HlibEngineEvent ev, HlibLane lane);

/* The running game's difficulty setup (gamesetup.c, gamesetup_logic.h GS_*): the enum index of a choice the player made
   in 117's game setup, -1 when it is not readable; the same on every client. changed: the player moved it off the
   preset (1), did not (0), unknown (-1). */
int hlib_setup_value(int field);
int hlib_setup_changed(int field);
uint32_t hlib_setup_preset(void);
const char *hlib_setup_name(int field);
void hlib_setup_log(const char *why); /* one line with every choice, for the log */

#endif
