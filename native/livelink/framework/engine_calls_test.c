/* Host test of the engine calls made for a participant (engine_calls.c): the acting participant is set for the call and
   put back after it, also when the engine call faults; a call or manager that is not in the build answers as such;
   an effect stop-then-start and a story line's instance. build.cmd test. */
#include <windows.h>
#include "hlib.h"
#include "engine_calls.h"
#include "targets.h"
#include "hosttest.h"

static uint32_t s_acting = 7, s_during, s_calls, s_last_effect;
static int s_have = 1, s_fault, s_ok = 1;
static char s_mgr_block[32];
static void *s_holder = s_mgr_block + 8;
static void *fake_buildmode(void) { return s_mgr_block; }
static char s_island[8];
static int s_scope_area = -1, s_scope_left;
static uint64_t s_taken_amount;
int hlib_scope_enter(HlibScope *s, int area) { return (void)s, s_scope_area = area, 1; }
void hlib_scope_leave(const HlibScope *s) { (void)s, s_scope_left++; }
static uint64_t fake_take(void *slots, uint32_t item, uint32_t amount, char destroy) {
    (void)slots, (void)item;
    return destroy ? s_taken_amount + amount : 0;
}
static void *fake_imgr(void) { return s_mgr_block; }
static char *fake_find(void *m, short id) { return m == s_mgr_block && id == 5 ? s_island : NULL; }

uint32_t hlib_set_participant(uint32_t p) {
    uint32_t old = s_acting;
    s_acting = p;
    return old;
}
static unsigned long long fake_unlock(void *a, uint32_t guid, uint32_t owner, void *b) {
    (void)a, (void)guid, (void)owner, (void)b;
    s_during = s_acting, s_calls++;
    if (s_fault) RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL);
    return 1;
}
static void *fake_relock(void *a, uint32_t guid) { return (void)a, (void)guid, s_during = s_acting, s_calls++, NULL; }
static char fake_effect(void *mgr, uint32_t effect, unsigned long long *where, char on, uint32_t src) {
    (void)mgr, (void)where, (void)src;
    s_during = s_acting, s_calls++, s_last_effect = effect + (uint32_t)on;
    return s_ok;
}
static void *fake_story(void *qm, uint32_t *out, uint32_t who, uint32_t story, unsigned long long *where) {
    (void)qm, (void)who, (void)where;
    s_during = s_acting;
    if (story == 5) out[0] = 1, out[1] = 2, out[2] = 3;
    return NULL;
}
void *hlib_target(int id) {
    if (!s_have) return NULL;
    switch (id) {
    case T_UNLOCK_ASSET: return (void *)fake_unlock;
    case T_UNLOCK_RELOCK_NET: return (void *)fake_relock;
    case T_EFFECT_START_STOP: return (void *)fake_effect;
    case T_QUEST_START_STORYLINE: return (void *)fake_story;
    case T_BUILDMODE_MGR_GET: return (void *)fake_buildmode;
    case T_SESSION_ISLANDMGR: return (void *)fake_imgr;
    case T_ISLANDMGR_FIND: return (void *)fake_find;
    case T_ITEM_SLOTS_REMOVE: return (void *)fake_take;
    case T_DATA_EFFECT_MANAGER:
    case T_DATA_QUEST_MANAGER: return &s_holder;
    default: return NULL;
    }
}

int hlib_target_ok(int id) { return hlib_target(id) != NULL; }

int main(void) {
    /* the managers sit 8 bytes before the holder's pointer */
    CHECK(hlib_effect_manager() == s_mgr_block && hlib_quest_manager() == s_mgr_block);
    CHECK(hlib_buildmode_mgr() == s_mgr_block);
    CHECK(hlib_island_record(5) == s_island && hlib_island_record(6) == NULL);
    /* an item taken: the amount the engine says (low 32 bits), in the scope of the area for the _in form */
    s_taken_amount = 0x100000000ull;
    CHECK(hlib_slots_take(s_mgr_block, 9, 3) == 3 && hlib_slots_take(NULL, 9, 3) == 0);
    CHECK(hlib_slots_take_in(0x1234, s_mgr_block, 9, 2) == 2 && s_scope_area == 0x1234 && s_scope_left == 1);
    CHECK(hlib_slots_take_in(0x1234, NULL, 9, 2) == 0 && s_scope_left == 1);
    /* an unlock and a relock act for the participant and give the thread its own back */
    CHECK(hlib_unlock_asset(3, 99) == 1 && s_during == 3 && s_acting == 7);
    CHECK(hlib_relock_asset(4, 99) == 1 && s_during == 4 && s_acting == 7);
    /* a fault in the engine call: the participant is put back (the guard above catches the fault) */
    s_fault = 1;
    __try {
        hlib_unlock_asset(3, 99);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    CHECK(s_acting == 7);
    s_fault = 0;
    /* an effect: one call, or a stop and then a start; the engine's refusal is 0 */
    s_calls = 0;
    CHECK(hlib_effect_start_stop(3, 10, NULL, 1, 0) == 1 && s_calls == 1 && s_last_effect == 11 && s_acting == 7);
    s_calls = 0;
    CHECK(hlib_effect_start_stop(3, 10, NULL, 1, 1) == 1 && s_calls == 2);
    s_calls = 0;
    CHECK(hlib_effect_start_stop(3, 10, NULL, 0, 1) == 1 && s_calls == 1); /* a stop: only the stop */
    s_ok = 0;
    CHECK(hlib_effect_start_stop(3, 10, NULL, 1, 0) == 0);
    /* a story line: the instance of three ids, not started when they are not all there */
    uint32_t out[4];
    CHECK(hlib_story_start(3, 5, out) == 1 && out[2] == 3 && s_during == 3 && s_acting == 7);
    CHECK(hlib_story_start(3, 6, out) == 0);
    /* not in this build: -1 / 0, the participant untouched */
    s_have = 0;
    CHECK(hlib_unlock_asset(3, 99) == 0 && hlib_relock_asset(3, 99) == 0);
    CHECK(hlib_effect_start_stop(3, 10, NULL, 1, 0) == -1 && hlib_story_start(3, 5, out) == -1 && s_acting == 7);
    CHECK(hlib_effect_manager() == NULL && hlib_buildmode_mgr() == NULL && hlib_island_record(5) == NULL && hlib_slots_take(s_mgr_block, 9, 1) == 0);
    HOSTTEST_END("engine_calls_test");
}