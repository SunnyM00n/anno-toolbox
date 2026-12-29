/* Host test of the framework: the layer registry (layer.c) and the dispatch (dispatch.c) on real calls, with the hook
   primitives and the guard stood in; the feature classes and the run-time switch (features_logic.c); the direct
   hit's damage record (health_logic.c); and the target table's update-stability rows (targets.h) against the build's
   rows. build.cmd test. Start at main. */
#include <windows.h>
/* the counting pool: a small stub cap, and an allocation the test can refuse */
#define LY_STUB_CAP 6
static int g_alloc_fail;
static void *test_alloc(void *at, size_t n, DWORD type, DWORD protect) {
    return g_alloc_fail ? NULL : VirtualAlloc(at, n, type, protect);
}
#define LY_ALLOC test_alloc
#include "layer.c"
#include "dispatch.c"
#include "ledger.c"
#include "movelog_logic.h"
#include "tick_logic.h"
#include "command_logic.h"
#include "features_logic.h"
#include "health_logic.h"
#include "util.h"
#include "vslot_logic.h"
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include "hosttest.h"

static int g_install_ok = 1, g_installs, g_logs;

/* the ledger's engine side stood in: the thread's session and the meta storage's add, recorded in call order */
static int g_sid = -1, g_nadds;
static struct {
    uint32_t p, product;
    int amount;
} g_adds[16];
int hlib_session_index(void) { return g_sid; }
static void *g_key;
void *hlib_session_key(void) { return g_key; }
int hlib_meta_add(uint32_t p, uint32_t product, int amount) {
    if (g_nadds < 16) g_adds[g_nadds].p = p, g_adds[g_nadds].product = product, g_adds[g_nadds++].amount = amount;
    return 1;
}
void hlib_log_once(volatile LONG *done, const char *fmt, ...) {
    (void)fmt;
    if (InterlockedIncrement(done) == 1) g_logs++;
}

void hlib_log(const char *m) {
    (void)m;
    g_logs++;
}
void hlib_logf(const char *f, ...) {
    (void)f;
    g_logs++;
}

/* the stand-in of the engine function and of its patched entry: the site calls whatever the first layer is */
static int g_orig_calls;
static int orig_add(int x) {
    g_orig_calls++;
    return x + 1;
}
static int (*g_entry)(int) = orig_add;

int hlib_install_entry_observers(const HlibEntry *e, int n) {
    if (!g_install_ok) return 0;
    for (int i = 0; i < n; i++) {
        *e[i].original = (void *)orig_add;
        g_entry = (int (*)(int))e[i].observer;
    }
    g_installs++;
    return 1;
}
static int g_thunks;
static int (*g_thunk)(int) = orig_add; /* the thunk's target as the re-pointed jump reaches it */
int hlib_thunk_retarget(int target, void *fn, void **next) {
    (void)target;
    if (!g_install_ok) return 0;
    *next = (void *)orig_add;
    g_thunk = (int (*)(int))fn;
    g_thunks++;
    return 1;
}
int hlib_patch_jump(int target, void *to, void **back) {
    (void)target, (void)to, (void)back;
    return g_install_ok;
}
int hlib_patch_bytes(const HlibPatch *p, int n) {
    (void)p, (void)n;
    return g_install_ok;
}
int hlib_guarded(const char *site, HlibThunk fn, void *ctx) {
    (void)site;
    __try {
        fn(ctx);
        return 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}

/* a class table of four slots in a stand-in image, and the core's slot write over it */
static unsigned char g_image[64];
static void *g_class_table[4];
static int g_slot_writes, g_slot_fail_at = -1; /* the write that fails */
static void *(*g_knows)(void *const *slot);
unsigned char *hlib_image_base(void) { return g_image; }
static void *g_site; /* the stand-in of a patch site's code, set by the test that reads it */
void *hlib_target(int id) { return id == T_AREA_TICK ? (void *)g_class_table : id == T_SESSION_GSM ? g_site : NULL; }
int hlib_redirect_slot_at(void **slot, void *replacement, void **previous) {
    if (g_slot_writes++ == g_slot_fail_at) return 0;
    if (previous) *previous = *slot;
    *slot = replacement;
    return 1;
}
void hlib_slot_chain_knows(void *(*original_of)(void *const *slot)) { g_knows = original_of; }

static void *g_next_a, *g_next_b;
static int g_ours_a, g_ours_b, g_theirs;

static void test_slot_layers(void) {
    HlibSlotLayer two[2] = {{T_AREA_TICK, 0, 8, &g_ours_a, &g_next_a}, {T_AREA_TICK, 2 * sizeof(void *), 16, &g_ours_b, &g_next_b}};
    int rows = s_nrows;
    g_class_table[0] = g_image + 8;
    g_class_table[2] = &g_theirs; /* another hook, or another build */
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, "test", two, 2));
    CHECK(g_class_table[0] == g_image + 8 && g_slot_writes == 0 && s_nrows == rows && !g_next_a);
    g_class_table[2] = g_image + 16;
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, NULL, two, 2)); /* a replace says why */
    CHECK(!hlib_slot_layers("s", 0, "test", two, 2));
    HlibSlotLayer gone = {T_UPKEEP_PASS, 0, 8, &g_ours_a, &g_next_a};
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, "test", &gone, 1)); /* its table is not resolved */
    HlibSlotLayer unknown[2] = {{-1, 0, 8, &g_ours_a, &g_next_a}, {T_COUNT, 0, 8, &g_ours_a, &g_next_a}};
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, "test", &unknown[0], 1)); /* the log names no table out of range */
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, "test", &unknown[1], 1));
    HlibSlotLayer twice[2] = {two[0], two[0]};
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, "test", twice, 2) && s_nrows == rows);
    /* the second write fails: the first is put back */
    g_slot_fail_at = 1;
    CHECK(!hlib_slot_layers("s", HLIB_REPLACES, "test", two, 2));
    CHECK(g_class_table[0] == g_image + 8 && g_class_table[2] == g_image + 16 && s_nrows == rows);
    g_slot_fail_at = -1;
    hlib_dispatch_module(5);
    CHECK(hlib_slot_layers("s", HLIB_REPLACES, "test", two, 2));
    hlib_dispatch_module(-1);
    CHECK(g_class_table[0] == &g_ours_a && g_class_table[2] == &g_ours_b && s_nrows == rows + 2);
    CHECK(g_next_a == g_image + 8 && g_next_b == g_image + 16);
    CHECK(!hlib_slot_layers("t", HLIB_REPLACES, "test", two, 1)); /* the slot is taken */
    CHECK(g_knows == hlib_slot_layer_original && g_knows(&g_class_table[2]) == g_image + 16 && !g_knows(&g_class_table[1]));
    /* the module's switch: originals back, then ours again; another module's switch leaves them */
    CHECK(hlib_slot_layers_withdraw(4, 1) == 0 && hlib_slot_layers_withdraw(-1, 1) == 0);
    CHECK(hlib_slot_layers_withdraw(5, 1) == 0 && g_class_table[0] == g_image + 8 && g_class_table[2] == g_image + 16);
    CHECK(hlib_slot_layers_withdraw(5, 1) == 0);
    CHECK(hlib_slot_layers_withdraw(5, 0) == 0 && g_class_table[0] == &g_ours_a && g_class_table[2] == &g_ours_b);
    /* a slot another hook took since is left to it, and counted */
    g_class_table[0] = &g_theirs;
    CHECK(hlib_slot_layers_withdraw(5, 1) == 1 && g_class_table[0] == &g_theirs && g_class_table[2] == g_image + 16);
    g_class_table[0] = &g_ours_a;
    CHECK(hlib_slot_layers_withdraw(5, 0) == 0 && g_class_table[2] == &g_ours_b);
    CHECK(hlib_slot_layers_restore() == 2 && g_class_table[0] == g_image + 8 && g_class_table[2] == g_image + 16);
    int logs = g_logs;
    hlib_layers_report();
    CHECK(g_logs >= logs + 3); /* the summary and a line per slot */
}

/* three modules' layers on one target */
static int (*n_a)(int), (*n_b)(int), (*n_c)(int), (*n_x)(int);
static int layer_a(int x) { return n_a(x * 2); }      /* before: doubles the input */
static int layer_b(int x) { return n_b(x) + 100; }    /* after: adds to the result */
static int layer_c(int x) { return n_c(x) * 10; }     /* after, in a later batch */
static int (*n_t1)(int), (*n_t2)(int);
static int layer_t1(int x) { return n_t1(x * 2); } /* the thunk's layers */
static int layer_t2(int x) { return n_t2(x) * 10; }
static int layer_x(int x) { return x < 0 ? 0 : n_x(x); } /* skips the original for a negative input */

static void test_layers(void) {
    HlibLayer ab[2] = {{T_AREA_TICK, HLIB_BEFORE, (void *)layer_a, (void **)&n_a, 0},
                        {T_AREA_TICK, HLIB_AFTER, (void *)layer_b, (void **)&n_b, 0}};
    CHECK(hlib_layers("a", ab, 2));
    CHECK(g_installs == 1); /* one site for the batch's two layers */
    CHECK(g_entry(3) == 107 && g_orig_calls == 1);
    HlibLayer c = {T_AREA_TICK, HLIB_AFTER, (void *)layer_c, (void **)&n_c, 0};
    CHECK(hlib_layers("c", &c, 1));
    CHECK(g_installs == 1); /* spliced in behind b, no second site */
    g_orig_calls = 0;
    CHECK(g_entry(3) == 170 && g_orig_calls == 1); /* a(3) -> b(6) -> c(6) -> orig(6) = 7; *10; +100 */
    CHECK(!hlib_layers("c", &c, 1));             /* the same layer twice */

    /* a skip must say why; without it nothing goes in, with it the declaration is listed */
    HlibLayer x = {T_UPKEEP_PASS, HLIB_SKIPS, (void *)layer_x, (void **)&n_x, 0};
    int rows = s_nrows;
    CHECK(!hlib_layers("x", &x, 1) && s_nrows == rows && !n_x);
    x.why = "a negative input is not the engine's";
    CHECK(hlib_layers("x", &x, 1) && s_nrows == rows + 1);
    HlibLayer bad = {T_FACTORY_START, 0, (void *)layer_a, (void **)&n_a, 0};
    CHECK(!hlib_layers("bad", &bad, 1)); /* no kind */

    /* all or nothing: a refused site leaves the table and the layer's next as they were */
    static int (*n_y)(int);
    HlibLayer y = {T_FACTORY_FINISH, HLIB_AFTER, (void *)layer_c, (void **)&n_y, 0};
    g_install_ok = 0;
    rows = s_nrows;
    CHECK(!hlib_layers("y", &y, 1) && s_nrows == rows && !n_y);
    g_install_ok = 1;

    /* patches: never on a layered target, never two on one; recorded with their kind */
    static const unsigned char nop = 0x90;
    HlibPatch p = {T_AREA_TICK, 0, &nop, 1};
    CHECK(!hlib_site_bytes("p", &p, 1, HLIB_REPLACES, "test"));
    CHECK(hlib_site_jump("j", T_SESSION_GSM, HLIB_SKIPS, (void *)layer_a, NULL, "test"));
    CHECK(!hlib_site_jump("j", T_SESSION_GSM, HLIB_SKIPS, (void *)layer_b, NULL, "test"));
    HlibLayer z = {T_SESSION_GSM, HLIB_AFTER, (void *)layer_b, (void **)&n_b, 0};
    CHECK(!hlib_layers("z", &z, 1));
    /* a thunk layer: the first re-points the thunk, a second is spliced in behind it, a patch stays refused */
    HlibLayer t1 = {T_SESSION_REGROW, HLIB_BEFORE, (void *)layer_t1, (void **)&n_t1, 0};
    HlibLayer t2 = {T_SESSION_REGROW, HLIB_AFTER, (void *)layer_t2, (void **)&n_t2, 0};
    CHECK(hlib_thunk_layer("t", &t1) && g_thunks == 1);
    CHECK(hlib_thunk_layer("t", &t2) && g_thunks == 1);
    g_orig_calls = 0;
    CHECK(g_thunk(3) == 70 && g_orig_calls == 1 && n_t1 == layer_t2); /* t1(3) -> t2(6) -> orig = 7, *10 */
    CHECK(!hlib_thunk_layer("t", &t2));
    HlibPatch tp = {T_SESSION_REGROW, 0, &nop, 1};
    CHECK(!hlib_site_bytes("tp", &tp, 1, HLIB_REPLACES, "test"));
    int logs = g_logs;
    hlib_layers_report();
    CHECK(g_logs > logs);
}

/* dispatch: order, lanes, muting, the first taker */
static int g_order[8], g_norder, g_boom_calls;
static void tick_1(void *a) {
    (void)a;
    g_order[g_norder++] = 1;
}
static void tick_2(void *a) {
    (void)a;
    g_order[g_norder++] = 2;
}
static void tick_boom(void *a) {
    (void)a;
    g_boom_calls++;
    *(volatile int *)0 = 1; /* a fault inside a subscriber */
}
static int run_tick(void *fn, void *ctx) {
    ((HlibTickFn)fn)(ctx);
    return 0;
}
static int take_2(short area, int32_t code, const int32_t arg[4]) {
    (void)area, (void)arg;
    return code == 2;
}
static int g_after_taker;
static int take_any(short area, int32_t code, const int32_t arg[4]) {
    (void)area, (void)code, (void)arg;
    g_after_taker++;
    return 1;
}
static int run_cmd(void *fn, void *ctx) { return ((HlibCommandFn)fn)(0, *(int32_t *)ctx, NULL); }

static void test_dispatch(void) {
    CHECK(hlib_subscribe("one", HLIB_AT_AREA_STEP, HLIB_SIM, (void *)tick_1));
    CHECK(hlib_subscribe("boom", HLIB_AT_AREA_STEP, HLIB_SIM, (void *)tick_boom));
    CHECK(hlib_subscribe("two", HLIB_AT_AREA_STEP, HLIB_PRESENT, (void *)tick_2)); /* a reader on a sim point */
    CHECK(!hlib_subscribe("rule", HLIB_AT_UI_FRAME, HLIB_SIM, (void *)tick_1));   /* a sim rule on a frame */
    CHECK(hlib_subscribers(HLIB_AT_AREA_STEP) == 3 && hlib_subscribers(HLIB_AT_UI_FRAME) == 0);
    hlib_dispatch(HLIB_AT_AREA_STEP, run_tick, NULL);
    hlib_dispatch(HLIB_AT_AREA_STEP, run_tick, NULL);
    CHECK(g_norder == 4 && g_order[0] == 1 && g_order[1] == 2 && g_order[2] == 1 && g_order[3] == 2);
    CHECK(g_boom_calls == 1); /* muted after its fault on a simulation point */
    CHECK(hlib_subscribe("boom", HLIB_AT_UI_FRAME, HLIB_PRESENT, (void *)tick_boom));
    hlib_dispatch(HLIB_AT_UI_FRAME, run_tick, NULL);
    hlib_dispatch(HLIB_AT_UI_FRAME, run_tick, NULL);
    CHECK(g_boom_calls == 3); /* the frame does not mute */
    uint64_t totals[HLIB_AT_COUNT];
    CHECK(hlib_dispatch_totals(totals, HLIB_AT_COUNT) == HLIB_AT_COUNT && totals[HLIB_AT_AREA_STEP] == 2 && totals[HLIB_AT_UI_FRAME] == 2);
    CHECK(hlib_dispatch_totals(totals, 1) == 1);  /* a short buffer is cut, not overrun */
    CHECK(hlib_subscribe("two", HLIB_AT_COMMAND, HLIB_SIM, (void *)take_2));
    CHECK(hlib_subscribe("any", HLIB_AT_COMMAND, HLIB_SIM, (void *)take_any));
    int32_t code = 2;
    CHECK(hlib_dispatch(HLIB_AT_COMMAND, run_cmd, &code) == 1 && g_after_taker == 0);
    code = 5;
    CHECK(hlib_dispatch(HLIB_AT_COMMAND, run_cmd, &code) == 1 && g_after_taker == 1);
    for (int i = 0; i < DP_MAX + 2; i++) hlib_subscribe("many", HLIB_AT_META_STEP, HLIB_SIM, (void *)tick_1);
    CHECK(hlib_subscribers(HLIB_AT_META_STEP) == DP_MAX);
    hlib_dispatch_report();
    CHECK(hlib_dispatch_totals(totals, HLIB_AT_COUNT) > 0 && totals[HLIB_AT_AREA_STEP] == 2); /* the report resets the run counters, not these */
}

/* the deferred meta storage changes: at once until the post-session step is live, then summed per session, player
   and product and paid by the flush in GUID order whatever order the area jobs came in */
static void test_ledger(void) {
    hlib_meta_later_use("test");
    CHECK(hlib_meta_later_users() == 1);
    g_sid = 0;
    CHECK(hlib_meta_add_later(9, 1, 5) && g_nadds == 1); /* not live: at once */
    g_nadds = 0;
    hlib_point_set_live(HLIB_AT_POST_SESSION);
    CHECK(hlib_point_live(HLIB_AT_POST_SESSION) && !hlib_point_live(HLIB_AT_SESSION_STEP));
    g_sid = -1;
    CHECK(hlib_meta_add_later(9, 1, 5) && g_nadds == 1); /* no session in the thread: at once */
    g_nadds = 0;
    g_sid = 1;
    hlib_meta_add_later(9, 1, 5);
    hlib_meta_add_later(3, 2, -4);
    hlib_meta_add_later(9, 1, 7);
    hlib_meta_add_later(3, 1, 2);
    g_sid = 2;
    hlib_meta_add_later(3, 1, 100);
    hlib_meta_add_later(5, 1, 0); /* nothing to pay */
    CHECK(g_nadds == 0);
    hlib_meta_later_flush(1);
    CHECK(g_nadds == 3);
    CHECK(g_adds[0].p == 3 && g_adds[0].product == 1 && g_adds[0].amount == 2);
    CHECK(g_adds[1].p == 3 && g_adds[1].product == 2 && g_adds[1].amount == -4);
    CHECK(g_adds[2].p == 9 && g_adds[2].product == 1 && g_adds[2].amount == 12);
    hlib_meta_later_flush(1);
    CHECK(g_nadds == 3); /* paid once */
    hlib_meta_later_flush(2);
    CHECK(g_nadds == 4 && g_adds[3].amount == 100);
    hlib_dispatch_budget(60); /* the budget line over what the dispatch measured */

    /* a session's unpaid sums go with the session: the next game's session of the same index is not paid them */
    static int key_a, key_b;
    g_nadds = 0, g_sid = 4, g_key = &key_a;
    hlib_meta_add_later(9, 1, 50);
    g_sid = 5, g_key = &key_b;
    hlib_meta_add_later(9, 1, 60);
    hlib_meta_later_drop(&key_a, 4);
    hlib_meta_later_flush(4);
    CHECK(g_nadds == 0);
    hlib_meta_later_flush(5);
    CHECK(g_nadds == 1 && g_adds[0].amount == 60); /* another session's rows stay */
    g_nadds = 0, g_sid = 6;
    hlib_meta_add_later(9, 1, 70);
    hlib_meta_later_drop(NULL, -1); /* a load: every session's */
    hlib_meta_later_flush(6);
    CHECK(g_nadds == 0);
    /* the next game's session of the same index is not touched by the end of an older key, and keeps its own rows */
    g_nadds = 0, g_sid = 4, g_key = &key_a;
    hlib_meta_add_later(9, 1, 11);
    g_key = &key_b;
    hlib_meta_add_later(9, 1, 22);
    hlib_meta_later_drop(&key_a, 4);
    hlib_meta_later_flush(4);
    CHECK(g_nadds == 1 && g_adds[0].amount == 22);
    g_key = NULL;
}

/* a synced command is written only into a buffer the engine gave this thread: off the lane there is none */
static void test_command_gate(void) {
    int buffer;
    CHECK(hlib_command_gate(&buffer, 1, 1) == HLIB_CMD_OK);
    CHECK(hlib_command_gate(NULL, 1, 1) == HLIB_CMD_OFF_LANE);
    CHECK(hlib_command_gate(&buffer, 0, 1) == HLIB_CMD_NO_CARRIER && hlib_command_gate(&buffer, 1, 0) == HLIB_CMD_NO_TARGETS);
}

/* the arguments of a synced command: an object id in four 12-bit arguments, a 32-bit id in three slots of 12, 12 and 8 bits */
static void test_command_args(void) {
    int32_t arg[4] = {0};
    long long oid = 0x123456789abcLL;
    hlib_oid_args(oid, arg);
    CHECK(arg[0] == 0xabc && arg[1] == 0x789 && arg[2] == 0x456 && arg[3] == 0x123 && hlib_oid_of(arg) == oid);
    memset(arg, 0, sizeof arg);
    hlib_u32_args(0xdeadbeefu, arg, 0, 1, 2); /* the layout of the disaster and session commands */
    CHECK(arg[0] == 0xeef && arg[1] == 0xadb && arg[2] == 0xde && arg[3] == 0 && (hlib_u32_from_args(arg, 0, 1, 2) == 0xdeadbeefu));
    arg[2] = 7, arg[3] = 0;
    hlib_u32_args(0x01234567u, arg, 0, 1, 3); /* the layout of the item and propaganda commands: slot 2 is theirs */
    CHECK(arg[2] == 7 && arg[3] == 0x01 && (hlib_u32_from_args(arg, 0, 1, 3) == 0x01234567u));
    arg[0] = 0x1fff, arg[1] = -1, arg[3] = 0x1ff; /* a wider value is cut to its field: no bit lands in another's */
    CHECK((hlib_u32_from_args(arg, 0, 1, 3) == (0xfffu | 0xfffu << 12 | 0xffu << 24)));
}

/* an island area id and the placement record it is read from: parts masked, the transform in the engine's order */
static void test_area_ids_and_placement(void) {
    int a = hlib_area_make(5, 2);
    CHECK(a == (T_AREA_ISLAND_FLAG | 5 << T_AREA_ISLAND_SHIFT | 2) && hlib_area_island(a) == 5 && hlib_area_sid(a) == 2);
    CHECK(hlib_area_make(0x7f + 1, 64) == T_AREA_ISLAND_FLAG); /* out of range: no bit lands in another field */
    unsigned char rec[0x80] = {0};
    float f[7] = {1, 2, 3, 4, 5, 6, 0.5f}, e[3] = {7, 8, 9};
    memcpy(rec + T_OFF_PLACE_POS, f, sizeof f);
    memcpy(rec + T_OFF_PLACE_EXTRA, e, sizeof e);
    *(int16_t *)(rec + T_OFF_PLACE_ISLAND) = 9, *(int16_t *)(rec + T_OFF_PLACE_SESSION) = 3;
    HlibPlace pl;
    hlib_place_read(rec, &pl);
    CHECK(pl.island == 9 && pl.session == 3 && pl.area == hlib_area_make(9, 3));
    CHECK(pl.pos[2] == 3 && pl.pivot[0] == 4 && pl.angle == 0.5f && pl.extra[1] == 8);
}/* the game step runs once per simulation step whichever carrier asks first, in either order, and again at the next step */
static void test_game_step_once(void) {
    HlibStepMark m = {0, 0};
    CHECK(hlib_step_claim(&m, 5000) && !hlib_step_claim(&m, 5000)); /* the meta step first, the post-session step skips */
    CHECK(hlib_step_claim(&m, 5100) && !hlib_step_claim(&m, 5100)); /* the post-session step first, the meta step skips */
    CHECK(hlib_step_claim(&m, 5200));
    CHECK(hlib_step_claim(&m, -1) && hlib_step_claim(&m, -1)); /* an unknown time cannot be told apart: it runs */
    CHECK(hlib_step_claim(&m, 5200)); /* after an unknown time the mark is clear */
    CHECK(!hlib_step_claim(&m, 5200));
    hlib_step_reset(&m); /* the same save read again, at the same step: its first step runs */
    CHECK(hlib_step_claim(&m, 5200) && !hlib_step_claim(&m, 5200));
}

/* the move log keeps 16 pairs, the oldest goes first, and a repeated pair (either way round) is told once */
static void test_movelog(void) {
    HlibMoveLog log;
    int key;
    memset(&log, 0, sizeof log);
    CHECK(hlib_movelog_new(&log, &key, 0, 1) && !hlib_movelog_new(&log, &key, 1, 0));
    for (int i = 2; i < 2 + HLIB_MOVELOG_N - 1; i++) CHECK(hlib_movelog_new(&log, &key, 0, i)); /* the ring is full */
    CHECK(!hlib_movelog_new(&log, &key, 0, 1)); /* the first pair is still held */
    CHECK(hlib_movelog_new(&log, &key, 0, 40)); /* a new pair overwrites the oldest, not slot 0 over and over */
    CHECK(hlib_movelog_new(&log, &key, 0, 41));
    CHECK(hlib_movelog_new(&log, &key, 0, 1)); /* the oldest two went: told again */
    CHECK(!hlib_movelog_new(&log, &key, 0, 41) && !hlib_movelog_new(&log, &key, 0, 40)); /* later ones were not overwritten */
}

/* the stability table against the build's rows: every target classed, planned ones without an address, patched
   ones low, data never hooked */

static void test_target_meta(void) {
    int planned = 0, hand = 0;
    for (int id = 0; id < T_COUNT; id++) {
        const HlibTargetMeta *m = &g_target_meta[id];
        CHECK(m->kind >= TK_ENTRY && m->kind <= TK_THUNK);
        CHECK(m->stability >= TS_HIGH && m->stability <= TS_PLANNED);
        if (m->stability == TS_PLANNED) {
            planned++;
            CHECK(g_targets[id].rva == 0);
        } else if (hlib_target_is_open(id)) {
            CHECK(g_targets[id].rva == 0); /* open on purpose: it stays unplaced until someone places it */
        } else {
            CHECK(g_targets[id].rva != 0);
        }
        if (m->kind == TK_SITE || m->kind == TK_BYTES || m->kind == TK_STUB) {
            hand++;
            CHECK(m->stability == TS_LOW);
        }
        if (m->kind == TK_THUNK && !hlib_target_is_open(id)) { /* a `jmp rel32` the thunk layer re-points, no entry redirect */
            CHECK(!g_targets[id].is_entry_hook && g_targets[id].verify_len == 5 && g_targets[id].verify[0] == 0xe9);
        }
        if (m->kind == TK_DATA) CHECK(!g_targets[id].is_entry_hook); /* a pinned read-only value may carry bytes */
        if (m->kind == TK_ENTRY && m->stability != TS_PLANNED && !hlib_target_is_open(id)) CHECK(g_targets[id].is_entry_hook);
    }
    CHECK(planned == 1 && hand >= 10); /* T_META_TICKABLE_ADD; the steps and the bus got their rows 2026-11-14 */
}

/* the step slots' table (vslot_logic.h): two manager classes, each wrapper finding its own class's original */
static long long orig_s0(void *o) { (void)o; return 10; }
static long long orig_p0(void *o) { (void)o; return 11; }
static long long orig_s1(void *o) { (void)o; return 20; }
static void test_vslots(void) {
    static void *vt_a[4], *vt_b[4];
    void *obj_a = vt_a, *obj_b = vt_b, *obj_c = vt_b + 1; /* an object is a pointer to its vtable */
    VSlotTable t = {0};
    void *oa[VS_MAX_SLOTS] = {(void *)orig_s0, (void *)orig_p0}, *ob[VS_MAX_SLOTS] = {(void *)orig_s1, NULL};
    CHECK(vs_original(&t, &obj_a, 0) == NULL);
    CHECK(vs_add(&t, (void *const *)vt_a, oa) == 0);
    CHECK(vs_add(&t, (void *const *)vt_a, oa) == -1); /* wrapped once */
    CHECK(vs_add(&t, (void *const *)vt_b, ob) == 1);
    CHECK(((long long (*)(void *))vs_original(&t, &obj_a, 0))(NULL) == 10);
    CHECK(((long long (*)(void *))vs_original(&t, &obj_a, 1))(NULL) == 11);
    CHECK(((long long (*)(void *))vs_original(&t, &obj_b, 0))(NULL) == 20);
    CHECK(vs_original(&t, &obj_b, 1) == NULL && vs_original(&t, &obj_c, 0) == NULL);
    CHECK(vs_original(&t, &obj_a, 2) == NULL && vs_original(&t, NULL, 0) == NULL);
    CHECK(vs_add(&t, NULL, oa) == -1);
    static void *vt_more[VS_MAX_CLASSES + 1][1];
    VSlotTable full = {0};
    for (int i = 0; i < VS_MAX_CLASSES; i++) CHECK(vs_add(&full, (void *const *)vt_more[i], oa) == i);
    CHECK(vs_add(&full, (void *const *)vt_more[VS_MAX_CLASSES], oa) == -1 && full.n == VS_MAX_CLASSES);
    /* only engine functions are wrapped: one outside the image, a missing one or one of ours is refused */
    static char image[64];
    void *in[VS_MAX_SLOTS] = {image + 8, image + 16}, *ours[VS_MAX_SLOTS] = {image + 40, image + 48};
    void *outside[VS_MAX_SLOTS] = {image + 8, image + 64}, *gone[VS_MAX_SLOTS] = {NULL, image + 16};
    void *wrapped[VS_MAX_SLOTS] = {image + 8, image + 48};
    CHECK(vs_wrappable(in, ours, image, image + 64));
    CHECK(!vs_wrappable(outside, ours, image, image + 64) && !vs_wrappable(gone, ours, image, image + 64));
    CHECK(!vs_wrappable(wrapped, ours, image, image + 64));
}

/* feature classes (features_logic.c): each class's default, the ini over it both ways, a word that is no switch, the
   framework's own switches, an unclassed name off */
static void test_classes(void) {
    CHECK(fc_default(HLIB_GAME) == 1 && fc_default(HLIB_DEV) == 0 && fc_default(HLIB_EXPERIMENTAL) == 0);
    CHECK(fc_default(0) == 0 && !fc_class_ok(0) && !fc_class_ok(4) && fc_class_ok(HLIB_EXPERIMENTAL));
    CHECK(fc_decide(HLIB_GAME, -1) == 1 && fc_decide(HLIB_GAME, hlib_ini_bool("0")) == 0);
    CHECK(fc_decide(HLIB_GAME, hlib_ini_bool("off")) == 0 && fc_decide(HLIB_GAME, hlib_ini_bool("1")) == 1);
    CHECK(fc_decide(HLIB_DEV, -1) == 0 && fc_decide(HLIB_DEV, hlib_ini_bool("yes")) == 1 && fc_decide(HLIB_DEV, 0) == 0);
    CHECK(fc_decide(HLIB_EXPERIMENTAL, -1) == 0 && fc_decide(HLIB_EXPERIMENTAL, hlib_ini_bool("1")) == 1);
    CHECK(fc_decide(HLIB_EXPERIMENTAL, hlib_ini_bool("maybe")) == 0 && fc_decide(HLIB_GAME, hlib_ini_bool("2")) == 1);
    CHECK(fc_switch_class("dormant") == HLIB_GAME && fc_switch_class("Mode_Switch_Button") == 0);
    static const HlibSwitch edition[] = {{"mode_switch_button", HLIB_GAME}, {"branch_fs", HLIB_EXPERIMENTAL}, {0, 0}};
    CHECK(fc_listed_class(edition, "Mode_Switch_Button") == HLIB_GAME && fc_listed_class(edition, "branch_fs") == HLIB_EXPERIMENTAL);
    CHECK(fc_listed_class(edition, "trees") == 0 && fc_listed_class(NULL, "branch_fs") == 0 && fc_listed_class(edition, NULL) == 0);
    CHECK(fc_switch_class("safe_mode") == HLIB_DEV && fc_switch_class("trees") == 0 && fc_switch_class(NULL) == 0);
    CHECK(fc_decide(fc_switch_class("unknown_key"), -1) == 0);
    /* The branch's start decision (watcher: config, then the mode decision, then the modules' registration) reads a switch of a module that is not registered yet: no class (0), so only the ini's line turns it on, as branch_fs does. */
    CHECK(fc_decide(fc_switch_class("accountguard"), 1) == 1 && fc_decide(fc_switch_class("accountguard"), -1) == 0);
    CHECK(fc_decide(fc_listed_class(NULL, "accountguard"), 1) == 1 && fc_decide(fc_listed_class(NULL, "accountguard"), 0) == 0);
    /* the lifecycle is off unless the ini turns it on: the game runs as before it */
    CHECK(fc_switch_class("lifecycle") == HLIB_EXPERIMENTAL && fc_decide(fc_switch_class("lifecycle"), -1) == 0);
    CHECK(fc_decide(fc_switch_class("lifecycle"), 1) == 1);
    CHECK(!strcmp(fc_class_name(HLIB_GAME), "game") && !strcmp(fc_class_name(HLIB_EXPERIMENTAL), "experimental") &&
          !strcmp(fc_class_name(9), "none"));
}

/* the run-time switch's rules (features_logic.c) and the dispatch's withdrawal by module */
static void test_toggle(void) {
    FcToggle t = {1, 1, HLIB_SIM, 1, 0, 1, 0, 0};
    int noop;
    CHECK(fc_toggle_check(&t, 0, &noop) == NULL && !noop);
    CHECK(fc_toggle_check(&t, 1, &noop) == NULL && noop); /* already on */
    t.humans = 2;
    CHECK(fc_toggle_check(&t, 0, &noop) != NULL); /* a simulation module in a game of several players */
    t.lane = HLIB_PRESENT;
    CHECK(fc_toggle_check(&t, 0, &noop) == NULL && !noop); /* a reader may switch there */
    t.toggles = 0;
    CHECK(fc_toggle_check(&t, 0, &noop) != NULL);
    t.toggles = 1, t.dead = 1;
    CHECK(fc_toggle_check(&t, 0, &noop) != NULL);
    t.dead = 0, t.registered = 0;
    CHECK(fc_toggle_check(&t, 0, &noop) != NULL);
    t.registered = 1, t.safe_mode = 1;
    CHECK(fc_toggle_check(&t, 1, &noop) != NULL);
    t.safe_mode = 0, t.dormant = 1;
    CHECK(fc_toggle_check(&t, 1, &noop) != NULL);

    g_norder = 0;
    hlib_dispatch_module(7);
    CHECK(hlib_subscribe("mod7", HLIB_AT_SESSION_STEP, HLIB_SIM, (void *)tick_1));
    CHECK(hlib_subscribe("mod7", HLIB_AT_POST_SESSION, HLIB_SIM, (void *)tick_2));
    hlib_dispatch_module(-1);
    CHECK(hlib_subscribe("other", HLIB_AT_SESSION_STEP, HLIB_SIM, (void *)tick_2));
    hlib_dispatch(HLIB_AT_SESSION_STEP, run_tick, NULL);
    CHECK(g_norder == 2);
    CHECK(hlib_dispatch_withdraw(7, 1) == 2 && hlib_dispatch_withdraw(-1, 1) == 0);
    hlib_dispatch(HLIB_AT_SESSION_STEP, run_tick, NULL);
    CHECK(g_norder == 3 && g_order[2] == 2); /* the other module still runs */
    int n = hlib_subscribers(HLIB_AT_SESSION_STEP);
    CHECK(hlib_subscribe("mod7", HLIB_AT_SESSION_STEP, HLIB_SIM, (void *)tick_1)); /* given back in place */
    CHECK(hlib_subscribers(HLIB_AT_SESSION_STEP) == n);
    hlib_dispatch(HLIB_AT_SESSION_STEP, run_tick, NULL);
    CHECK(g_norder == 5 && g_order[3] == 1);
    HlibPoint missing = HLIB_AT_COUNT;
    CHECK(!hlib_dispatch_module_ready(7, &missing) && missing == HLIB_AT_SESSION_STEP); /* that source is not live */
    hlib_point_set_live(HLIB_AT_SESSION_STEP);
    CHECK(hlib_dispatch_withdraw(7, 0) == 2 && hlib_dispatch_module_ready(7, &missing)); /* post-session live (ledger) */
}

/* the direct hit's damage record (health_logic.c): owner first, actor, where, source, the rest 0 */
static void test_damage_record(void) {
    unsigned char rec[T_DMGREC_SIZE];
    HlibHit hit = {10000.0f, T_PARTICIPANT_NEUTRAL, 0x0001000200000123LL, 512.5f, -3.0f, T_HP_SOURCE_INCIDENT};
    uint32_t owner;
    long long actor;
    float x, z;
    uint16_t source;
    int rest = 0;
    memset(rec, 0xcc, sizeof(rec));
    hh_damage_record(rec, &hit);
    memcpy(&owner, rec, 4), memcpy(&actor, rec + T_OFF_DMGREC_ATTACKER, 8);
    memcpy(&x, rec + T_OFF_DMGREC_X, 4), memcpy(&z, rec + T_OFF_DMGREC_X + 4, 4);
    memcpy(&source, rec + T_OFF_DMGREC_SOURCE, 2);
    CHECK(owner == T_PARTICIPANT_NEUTRAL && actor == hit.actor && x == 512.5f && z == -3.0f && source == T_HP_SOURCE_INCIDENT);
    for (int i = 4; i < T_OFF_DMGREC_ATTACKER; i++) rest |= rec[i];
    for (int i = T_OFF_DMGREC_ATTACKER + 8; i < (int)T_OFF_DMGREC_X; i++) rest |= rec[i];
    for (int i = T_OFF_DMGREC_SOURCE + 2; i < T_DMGREC_SIZE; i++) rest |= rec[i];
    CHECK(rest == 0); /* nothing of an earlier record left in the gaps */
}

/* the game's session keys: noted once, the game over when the last is dropped; the shared uint32_t order */
static void test_keys(void) {
    void *keys[2] = {0};
    int a, b, c;
    uint32_t v[3] = {3000000000u, 1, 7};
    hlib_keys_note(keys, 2, &a);
    hlib_keys_note(keys, 2, &a);
    hlib_keys_note(keys, 2, NULL);
    CHECK(keys[0] == &a && !keys[1]);
    hlib_keys_note(keys, 2, &b);
    hlib_keys_note(keys, 2, &c); /* full: not kept */
    CHECK(keys[1] == &b && hlib_keys_drop(keys, 2, &c) == 2);
    CHECK(hlib_keys_drop(keys, 2, &a) == 1 && !keys[0] && hlib_keys_drop(keys, 2, &b) == 0);
    qsort(v, 3, sizeof(v[0]), hlib_cmp_u32);
    CHECK(v[0] == 1 && v[1] == 7 && v[2] == 3000000000u);
}

/* the bounded wait: again while tries are left, then give up; a ready answer ends it at once */
static void test_wait(void) {
    int tries = 0;
    CHECK(hlib_wait_step(0, &tries, 3) == HLIB_WAIT_AGAIN && hlib_wait_step(0, &tries, 3) == HLIB_WAIT_AGAIN);
    CHECK(hlib_wait_step(1, &tries, 3) == HLIB_WAIT_READY && tries == 2);
    CHECK(hlib_wait_step(0, &tries, 3) == HLIB_WAIT_GIVE_UP && tries == 3);
}

/* the multiplayer refusals' human count and the asset reload's pending state (util.h's pure rules) */
static void test_link_guards(void) {
    CHECK(hlib_human_tally(0, 1, 0) == 1 && hlib_human_tally(0, 0, 0) == 0); /* single player, no game */
    CHECK(hlib_human_tally(0, 0, 7) == 7); /* every participant unread (an asset reload holds): not single player */
    CHECK(hlib_human_tally(0, 1, 1) == 2 && hlib_human_tally(0, 2, 0) == 2);
    CHECK(hlib_human_tally(1, 0, 0) == 2); /* the list is there but cannot be read */
    CHECK(!hlib_reload_holds(0, 0, 1000, 1000, 90000) && !hlib_reload_holds(0, 1, 1000, 1000, 90000));
    CHECK(hlib_reload_holds(1, 0, 1000, 1000 + 89999, 90000));
    CHECK(!hlib_reload_holds(1, 0, 1000, 1000 + 90000, 90000)); /* no start line: lapses after the limit */
    CHECK(hlib_reload_holds(1, 1, 1000, 1000 + 900000, 90000));  /* the engine began: only its end line ends it */
    CHECK(hlib_reload_holds(1, 0, 5000, 1000, 90000));           /* a clock read before the begin: still held */
}

/* target_check=live: the entry and what is forwarded to the original are counted, the same result with counting on, the
   placement is judged, hlib_hit counts only while counting; a refused install, a short pool and a failed allocation leave
   the layers working uncounted */
static int (*n_ca)(int), (*n_cb)(int);
static int count_a(int x) { return n_ca(x) + 1; }
static int count_b(int x) { return n_cb(x) * 2; }
#define EXTRA_LAYER(name)               \
    static int (*name##_next)(int);     \
    static int name(int x) { return name##_next(x) + 1; }
EXTRA_LAYER(ex_a)
EXTRA_LAYER(ex_b)
EXTRA_LAYER(ex_c)
EXTRA_LAYER(ex_d)
EXTRA_LAYER(ex_e)
EXTRA_LAYER(ex_f)

static LcntRow g_rows[LY_MAX];
static const LcntRow *row_of(const char *owner, int *count) {
    int n = hlib_layers_snapshot(g_rows, LY_MAX);
    if (count) *count = n;
    for (int i = 0; i < n; i++)
        if (!strcmp(g_rows[i].owner, owner)) return &g_rows[i];
    return NULL;
}

static void counting_when_the_pool_is_missing(void) {
    HlibLayer l = {T_LUA_PUSHLSTRING, HLIB_BEFORE, (void *)ex_a, (void **)&ex_a_next, 0};
    g_alloc_fail = 1;
    CHECK(hlib_layers("nopool", &l, 1) && s_nstubs == 0 && !s_pool); /* placed, uncounted */
    CHECK(g_entry(1) == 3); /* orig_add(1) = 2, the layer adds 1 */
    const LcntRow *r = row_of("nopool", NULL);
    CHECK(r && !r->is_counted);
    g_alloc_fail = 0;
}

static void counting_judges_and_counts(void) {
    uint64_t hits[T_COUNT];
    HlibLayer two[2] = {{T_LODE_GET_CURRENT, HLIB_BEFORE, (void *)count_a, (void **)&n_ca, 0},
                        {T_LODE_GET_CURRENT, HLIB_AFTER, (void *)count_b, (void **)&n_cb, 0}};
    CHECK(hlib_layers("count", two, 2));
    g_orig_calls = 0;
    CHECK(g_entry(3) == 9 && g_entry(1) == 5 && g_orig_calls == 2); /* the same answers as without counting */
    int n, first = -1;
    row_of("count", &n);
    for (int i = 0; i < n; i++)
        if (!strcmp(g_rows[i].owner, "count") && first < 0) first = i;
    CHECK(first >= 0 && first + 1 < n);
    if (first < 0 || first + 1 >= n) return;
    CHECK(g_rows[first].is_counted && g_rows[first].entered == 2 && g_rows[first].forwarded == 2);
    CHECK(g_rows[first + 1].is_counted && g_rows[first + 1].entered == 2 && g_rows[first + 1].forwarded == 0);
    CHECK(g_rows[first].is_first && !g_rows[first + 1].is_first); /* only the row that placed the site counts the forwarding */
    CHECK(g_rows[first + 1].state == LCNT_OURS);     /* the first layer's next is this one */
    CHECK(g_rows[first].state == LCNT_UNREADABLE);   /* the stand-in has no site to read */
    void *held = *s_rows[first].next; /* the chain was changed behind our back */
    *s_rows[first].next = (void *)orig_add;
    hlib_layers_snapshot(g_rows, LY_MAX);
    CHECK(g_rows[first + 1].state == LCNT_CHANGED);
    *s_rows[first].next = held;
    hlib_hit(T_AREA_TICK);
    hlib_hit(T_AREA_TICK);
    hlib_hits_read(hits, T_COUNT);
    CHECK(hits[T_AREA_TICK] == 2);
}

static void a_refused_install_gives_its_stubs_back(void) {
    HlibLayer l = {T_LUA_SETTABLE_TOP, HLIB_BEFORE, (void *)ex_b, (void **)&ex_b_next, 0};
    int stubs = s_nstubs, rows = s_nrows;
    g_install_ok = 0;
    CHECK(!hlib_layers("refused", &l, 1) && s_nstubs == stubs && s_nrows == rows);
    HlibLayer t = {T_LUA_REGISTER_CFUNCTION, HLIB_BEFORE, (void *)ex_c, (void **)&ex_c_next, 0};
    CHECK(!hlib_thunk_layer("refused", &t) && s_nstubs == stubs && s_nrows == rows);
    g_install_ok = 1;
}

static void a_thunk_layer_is_counted(void) {
    HlibLayer t = {T_LUA_REGISTER_CFUNCTION, HLIB_BEFORE, (void *)ex_c, (void **)&ex_c_next, 0};
    CHECK(hlib_thunk_layer("thunk", &t));
    CHECK(g_thunk(2) == 4); /* orig_add(2) = 3, the layer adds 1: the thunk now reaches the counting stub */
    const LcntRow *r = row_of("thunk", NULL);
    CHECK(r && r->is_counted && r->entered == 1 && r->forwarded == 1 && r->state == LCNT_UNCHECKED);
}

static void the_placement_walk_names_a_takeover(void) {
    unsigned char site[16] = {0xFF, 0x25};
    void *mine = (void *)layer_a, *other = (void *)layer_b;
    const char *owner = "j"; /* test_layers placed a jump on this target, with layer_a */
    CHECK(row_of(owner, NULL));
    memcpy(site + 6, &mine, sizeof(mine));
    g_site = site;
    const LcntRow *r = row_of(owner, NULL);
    CHECK(r && r->state == LCNT_OURS);
    memcpy(site + 6, &other, sizeof(other));
    r = row_of(owner, NULL);
    CHECK(r && r->state == LCNT_TAKEN && r->landing == (uint64_t)(uintptr_t)other); /* a real landing */
    site[0] = 0xE9; /* not a jump of ours any more */
    r = row_of(owner, NULL);
    CHECK(r && r->state == LCNT_CHANGED);
    g_site = (void *)(uintptr_t)8; /* unmapped: unreadable, not a fault */
    r = row_of(owner, NULL);
    CHECK(r && r->state == LCNT_UNREADABLE);
    g_site = NULL;
}

static void a_slot_is_ours_taken_or_withdrawn(void) {
    static int g_slot_ours;
    static void *g_slot_next;
    g_class_table[3] = g_image + 24;
    HlibSlotLayer one = {T_AREA_TICK, 3 * sizeof(void *), 24, &g_slot_ours, &g_slot_next};
    CHECK(hlib_slot_layers("slotwalk", HLIB_BEFORE, "test", &one, 1));
    const LcntRow *r = row_of("slotwalk", NULL);
    CHECK(r && r->state == LCNT_OURS);
    void *mine = g_class_table[3];
    g_class_table[3] = (void *)g_image; /* another tool wrote the slot */
    r = row_of("slotwalk", NULL);
    CHECK(r && r->state == LCNT_TAKEN && r->landing == (uint64_t)(uintptr_t)g_image);
    g_class_table[3] = mine;
    for (int i = 0; i < s_nrows; i++)
        if (s_rows[i].placed == PLACED_SLOT && !strcmp(s_rows[i].owner, "slotwalk")) s_rows[i].withdrawn = 1;
    r = row_of("slotwalk", NULL);
    CHECK(r && r->state == LCNT_UNCHECKED); /* its original is back: nothing to judge */
    g_slot_writes = 0;                      /* the slot tests after this count their own writes */
}

static void a_short_pool_leaves_later_layers_uncounted(void) {
    HlibLayer l[3] = {{T_LUA_CHECKSTACK, HLIB_BEFORE, (void *)ex_d, (void **)&ex_d_next, 0},
                      {T_LUA_CREATETABLE, HLIB_BEFORE, (void *)ex_e, (void **)&ex_e_next, 0},
                      {T_LUA_INDEX2ADR, HLIB_BEFORE, (void *)ex_f, (void **)&ex_f_next, 0}};
    for (int i = 0; i < 3; i++) CHECK(hlib_layers("fill", &l[i], 1)); /* each takes two stubs while the cap lasts */
    CHECK(s_nstubs <= LY_STUB_CAP);
    int counted = 0, n;
    row_of("fill", &n);
    for (int i = 0; i < n; i++) counted += !strcmp(g_rows[i].owner, "fill") && g_rows[i].is_counted;
    CHECK(counted >= 1 && counted < 3); /* the pool ran out: a layer or two run uncounted, none refused */
}

static void test_counting(void) {
    uint64_t hits[T_COUNT];
    hlib_hit(T_AREA_TICK);
    hlib_hits_read(hits, T_COUNT);
    CHECK(hits[T_AREA_TICK] == 0); /* not counting: nothing counted */
    hlib_layers_counting(1);
    counting_when_the_pool_is_missing();
    counting_judges_and_counts();
    a_refused_install_gives_its_stubs_back();
    a_thunk_layer_is_counted();
    the_placement_walk_names_a_takeover();
    a_slot_is_ours_taken_or_withdrawn();
    a_short_pool_leaves_later_layers_uncounted();
    hlib_layers_counting(0);
    hlib_hit(T_AREA_TICK);
    hlib_hits_read(hits, T_COUNT);
    CHECK(hits[T_AREA_TICK] == 2);
}
int main(void) {
    test_layers();
    test_counting();
    test_slot_layers();
    test_link_guards();
    test_keys();
    test_wait();
    test_dispatch();
    test_ledger();
    test_classes();
    test_toggle();
    test_damage_record();
    test_target_meta();
    test_vslots();
    test_movelog();
    test_game_step_once();
    test_command_gate();
    test_command_args();
    test_area_ids_and_placement();
    HOSTTEST_END("framework_test");
}
