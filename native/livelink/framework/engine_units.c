/* The engine's unit calls: spawn, destruct and move, cast once here. Start at hlib_unit_spawn. */
#include "hlib.h"
#include "engine_units.h"
#include "targets.h"

int hlib_unit_spawn(float x, float z, uint32_t owner, uint32_t guid) {
    typedef void (*SpawnFn)(void *, int64_t *, float, float, int, int, int);
    SpawnFn spawn = (SpawnFn)hlib_target(T_UNIT_SPAWN_NET);
    int64_t id = 0;
    if (!spawn) return 0;
    spawn(NULL, &id, x, z, (int)owner, (int)guid, 0);
    return 1;
}

int hlib_obj_destruct(void *obj) {
    typedef void (*DestructFn)(void *, int16_t, int);
    DestructFn destruct = (DestructFn)hlib_target(T_DESTRUCT_NEXT_TICK);
    if (!destruct || !obj) return 0;
    destruct(obj, 0, T_DESTRUCT_REASON);
    return 1;
}

int hlib_obj_move(void *obj, const float pos[3], int rotation) {
    typedef void (*MoveFn)(void *, float *, int *, char, int);
    MoveFn move = (MoveFn)hlib_target(T_OBJ_MOVE);
    float at[3] = {pos[0], pos[1], pos[2]};
    if (!move || !obj) return 0;
    move(obj, at, &rotation, 0, 3);
    return 1;
}