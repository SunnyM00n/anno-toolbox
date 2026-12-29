/* The engine's quest and effect managers and the calls made for one participant (engine_calls.c): the acting participant
   is set for the call and put back after it, also when the engine call faults. */
#ifndef HLIB_ENGINE_CALLS_H
#define HLIB_ENGINE_CALLS_H

#include <stdint.h>

/* the build mode manager (the one the construction menu and the local build tool use), 0 not in this build */
void *hlib_buildmode_mgr(void);
/* the island record of an island id in the session manager, 0 none or not in this build */
char *hlib_island_record(int island_id);
/* an item stack taken from an item storage (an object's or an island's slots), destroyed; the amount taken, 0 when the
   call or the slots are not there. The _in form does it inside the scope of an island area. */
uint32_t hlib_slots_take(void *slots, uint32_t item, uint32_t amount);
uint32_t hlib_slots_take_in(int area_id, void *slots, uint32_t item, uint32_t amount);
void *hlib_quest_manager(void); /* the engine's quest manager, 0 not located */
void *hlib_effect_manager(void); /* the engine's effect manager, 0 not located */
/* 1 done, 0 the call is not in this build */
int hlib_unlock_asset(uint32_t participant, uint32_t guid);
int hlib_relock_asset(uint32_t participant, uint32_t guid);
/* an effect started (on) or stopped at a place (where, may be 0; the call reads it): 1 the engine did it, 0 refused, -1 the call
   or the manager is not in this build; stop_first stops it before starting (a start does not look for a running one) */
int hlib_effect_start_stop(uint32_t participant, uint32_t effect, unsigned long long *where, int on, int stop_first);
/* a story line started for a participant, in its own place: 1 started (out[0..2] the instance), 0 not started,
   -1 the call or the manager is not in this build */
int hlib_story_start(uint32_t participant, uint32_t storyline, uint32_t out[4]);

#endif