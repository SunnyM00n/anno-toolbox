/* Host test of the engine's unit calls (engine_units.c): the arguments each engine call gets and the answer when the
   call is not in the build. build.cmd test. */
#include "hlib.h"
#include "engine_units.h"
#include "targets.h"
#include "hosttest.h"

static int s_have = 1, s_owner, s_guid, s_reason, s_ctx, s_rot, s_flag, s_mode, s_calls;
static float s_x, s_z, s_at[3];
static void *s_obj;

static void fake_spawn(void *a, int64_t *id, float x, float z, int owner, int guid, int rot) {
    (void)a, (void)id, (void)rot;
    s_x = x, s_z = z, s_owner = owner, s_guid = guid, s_calls++;
}
static void fake_destruct(void *obj, int16_t ctx, int reason) { s_obj = obj, s_ctx = ctx, s_reason = reason, s_calls++; }
static void fake_move(void *obj, float *pos, int *rot, char flag, int mode) {
    s_obj = obj, s_rot = *rot, s_flag = flag, s_mode = mode, s_calls++;
    for (int i = 0; i < 3; i++) s_at[i] = pos[i];
    pos[0] = -1; /* the engine may write the position it is given: the caller's array is not that one */
}
void *hlib_target(int id) {
    if (!s_have) return NULL;
    return id == T_UNIT_SPAWN_NET ? (void *)fake_spawn : id == T_DESTRUCT_NEXT_TICK ? (void *)fake_destruct : id == T_OBJ_MOVE ? (void *)fake_move : NULL;
}

int main(void) {
    int thing = 0;
    const float pos[3] = {1, 2, 3};
    CHECK(hlib_unit_spawn(4.5f, 6.5f, 11, 22) == 1 && s_x == 4.5f && s_z == 6.5f && s_owner == 11 && s_guid == 22);
    CHECK(hlib_obj_destruct(&thing) == 1 && s_obj == &thing && s_ctx == 0 && s_reason == T_DESTRUCT_REASON);
    CHECK(hlib_obj_move(&thing, pos, 77) == 1 && s_at[0] == 1 && s_at[1] == 2 && s_at[2] == 3 && s_rot == 77 && s_flag == 0 && s_mode == 3);
    CHECK(pos[0] == 1); /* the caller's position is a copy */
    s_calls = 0;
    CHECK(hlib_obj_destruct(NULL) == 0 && hlib_obj_move(NULL, pos, 0) == 0 && s_calls == 0);
    s_have = 0;
    CHECK(hlib_unit_spawn(1, 1, 1, 1) == 0 && hlib_obj_destruct(&thing) == 0 && hlib_obj_move(&thing, pos, 0) == 0 && s_calls == 0);
    HOSTTEST_END("engine_units_test");
}