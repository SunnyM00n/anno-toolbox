/* The engine's unit calls (engine_units.c): the synced spawn of a unit, the removal of an object as the engine removes
   one, and the move of an object to a place. Each answers 0 when the engine call is not in this build. Who sends a
   spawn (the lead peer, the owner's own client) and the scope of the area stay with the caller. */
#ifndef HLIB_ENGINE_UNITS_H
#define HLIB_ENGINE_UNITS_H

#include <stdint.h>

int hlib_unit_spawn(float x, float z, uint32_t owner, uint32_t guid); /* 1 called */
int hlib_obj_destruct(void *obj);                                     /* on every peer, at the next game tick */
/* pos[3] x, y, z; rotation is the word the move compares as a float in radians (0 none) */
int hlib_obj_move(void *obj, const float pos[3], int rotation);

#endif