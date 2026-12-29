/* Host test of the command runner's one caller (luacmd.c, the runner, the Lua reads and the script engine's mutex stood in):
   a value is handed back as text; a script error is a failure with its message and no value; a fault in the runner is a
   failure that poisons the runner for the session and gives back the levels the runner took, each unlock lowering the
   depth by one. build.cmd test. */
#include "hlib.h"
#include "luacmd.c"
#include "targets.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

/* 0 a value, 1 a Lua error, 2 a fault, 3 a nested failing run, 4 a fault with the mutex taken once, 5 twice */
#define FILE_TARGET 9999 /* the file runner's id is the caller's own */
static int g_mode;
static unsigned char g_mtx[128]; /* the script engine's mutex: owner at +0x48, levels at +0x4c */
#define MTX_OWNER (*(DWORD *)(g_mtx + T_OFF_SCRIPTLOCK_OWNER))
#define MTX_COUNT (*(int *)(g_mtx + T_OFF_SCRIPTLOCK_COUNT))
static char g_logged[1200]; /* every line since fresh() */
static int g_unlocks, g_locks, g_runs, g_unlock_noop, g_bad_lock, g_file_target = 1, g_no_lock, g_depth_in_run, g_source;
static int fake_lock(void *m) {
    (void)m;
    g_locks++;
    MTX_OWNER = GetCurrentThreadId();
    MTX_COUNT++;
    return 0;
}
static void fake_unlock(void *m) {
    (void)m;
    g_unlocks++;
    if (g_unlock_noop) return;
    if (--MTX_COUNT == 0) MTX_OWNER = 0xFFFFFFFFu;
}
static void take(int n) {
    MTX_OWNER = GetCurrentThreadId();
    MTX_COUNT += n;
}
static void drop_all(void) { MTX_COUNT = 0, MTX_OWNER = 0xFFFFFFFFu; }
static unsigned char g_manager[256];
static void *g_manager_ptr = g_manager + 64;
static struct {
    void *L;
    int ref;
} g_holder = {&g_holder, 7};

static const char *g_text = "42"; /* the value on the Lua stack; NULL: one that is no string (tolstring answers 0) */
static int g_no_ref, g_rawgeti_calls, g_tag = 5; /* g_tag: what lua_rawgeti answers, the pushed value's type tag */

static void *fake_run(void *mgr, void *out, void *in, int key) {
    (void)mgr, (void)in, (void)key;
    g_runs++;
    g_depth_in_run = MTX_COUNT; /* the lock is held before the runner */
    g_source = 2;               /* the runner writes the source outside the lock, then clears it */
    if (g_mode == 2) RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL);
    if (g_mode == 4 || g_mode == 5) {
        take(g_mode - 3);
        RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL);
    }
    if (g_mode == 3) {
        g_mode = 1;
        hlib_lua_run("inner()", NULL, 0);
        g_mode = 0;
    }
    g_source = 0;
    *(void **)out = g_no_ref ? NULL : &g_holder;
    *(uint64_t *)((char *)out + 0x28) = g_mode != 1; /* the result's last word: its low byte is 1 once the call ran, 0 after an error */
    return out;
}
static void fake_drop(void *out) { (void)out; }

static int fake_rawgeti(void *L, int idx, int n) { return (void)L, (void)idx, (void)n, g_rawgeti_calls++, g_tag; }
static const char *fake_tolstring(void *L, int idx, size_t *len) {
    (void)L, (void)idx;
    if (!g_text) return NULL;
    *len = strlen(g_text);
    return g_text;
}
static void fake_settop(void *L, int idx) { (void)L, (void)idx; }

void *hlib_target(int id) {
    switch (id) {
    case T_SCRIPT_RUN_COMMAND: return (void *)fake_run;
    case FILE_TARGET: return g_file_target ? (void *)fake_run : NULL;
    case T_SCRIPT_RESULT_FREE: case T_RECRUIT_FREE_STR: return (void *)fake_drop;
    case T_DATA_SCRIPT_MANAGER: return &g_manager_ptr;
    case T_DATA_SCRIPT_LOCK: return g_bad_lock ? (void *)(uintptr_t)16 : (void *)g_mtx;
    case T_MTX_UNLOCK: return (void *)fake_unlock;
    case T_MTX_LOCK: return g_no_lock ? NULL : (void *)fake_lock;
    case T_DATA_SCRIPT_SOURCE: return &g_source;
    case T_LUA_RAWGETI: return (void *)fake_rawgeti;
    case T_LUA_TOLSTRING: return (void *)fake_tolstring;
    case T_LUA_SETTOP: return (void *)fake_settop;
    default: return NULL;
    }
}
int hlib_target_ok(int id) { return hlib_target(id) != NULL; }
int hlib_fault_filter(unsigned long code) { return code == EXCEPTION_ACCESS_VIOLATION ? EXCEPTION_EXECUTE_HANDLER : EXCEPTION_CONTINUE_SEARCH; }
void hlib_log(const char *msg) { snprintf(g_logged + strlen(g_logged), sizeof g_logged - strlen(g_logged), "%s\n", msg); }
void hlib_logf(const char *fmt, ...) {
    char line[300];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    hlib_log(line);
}

/* a fresh runner: not poisoned, the mutex free, nothing logged */
static void fresh(void) {
    s_poisoned = 0, s_poison_said = 0, g_no_ref = 0, g_rawgeti_calls = 0, g_tag = 5, g_holder.ref = 7;
    g_mode = 0, g_unlocks = 0, g_locks = 0, g_no_lock = 0, g_runs = 0, g_unlock_noop = 0, g_bad_lock = 0, g_logged[0] = 0;
    drop_all();
}

int main(void) {
    char text[64];
    fresh();
    g_text = "42";
    CHECK(hlib_lua_run("return 42", text, sizeof text) == 1 && !strcmp(text, "42") && hlib_lua_error() == NULL);
    g_mode = 1;
    g_text = "[string]:1: attempt to call a nil value";
    CHECK(hlib_lua_run("nothing()", text, sizeof text) == 0); /* the runner returned normally, the script did not */
    CHECK(text[0] == 0); /* the message is no value */
    CHECK(hlib_lua_error() && strstr(hlib_lua_error(), "attempt to call a nil value"));
    CHECK(hlib_lua_run("nothing()", NULL, 0) == 0 && hlib_lua_error()); /* with no buffer too */
    g_mode = 0;
    CHECK(hlib_lua_run("return 42", NULL, 0) == 1 && hlib_lua_error() == NULL); /* the next command forgets it */
    g_mode = 3; /* a run whose script runs a failing command inside, then succeeds itself */
    CHECK(hlib_lua_run("outer()", NULL, 0) == 1 && hlib_lua_error() == NULL); /* the inner message does not leak out */
    CHECK(!hlib_lua_poisoned()); /* a Lua error is no fault */

    /* a command that returns nothing ran: no error, no text (the value is nil, tolstring answers 0) */
    fresh(), g_text = NULL, g_holder.ref = -1; /* luaL_ref of nil */
    CHECK(hlib_lua_run("Selection:SelectIslandKontor()", NULL, 0) == 1 && hlib_lua_error() == NULL);
    text[0] = 'x', text[1] = 0;
    CHECK(hlib_lua_run("SessionCamera:SetDefaultRotation()", text, sizeof text) == 1 && text[0] == 0 && hlib_lua_error() == NULL);
    CHECK(g_rawgeti_calls == 0); /* a nil reference: the Lua state is not touched */
    /* a real error: its message, as the log gets it; a control byte and a broken UTF-8 byte are shown as ?, a good one stays */
    fresh(), g_mode = 1, g_text = "[string]:1: bad \x01 and \xC3\xA9 and \xE9 end";
    CHECK(hlib_lua_run("boom()", NULL, 0) == 0 && hlib_lua_error() && !strcmp(hlib_lua_error(), "[string]:1: bad ? and \xC3\xA9 and ? end"));
    /* error(x) with a value that is no string: named by the tag lua_rawgeti answers, and the text is not read at all */
    static const struct {
        int tag;
        const char *name;
    } k_tags[] = {{T_LUA_TAG_NIL, "is nil"},       {T_LUA_TAG_BOOLEAN, "a boolean"},  {T_LUA_TAG_LIGHTUD, "a light userdata"},
                  {T_LUA_TAG_NUMBER, "a number"},  {T_LUA_TAG_TABLE, "a table"},      {LUA_TAG_FUNCTION, "a function"},
                  {LUA_TAG_USERDATA_BOX, "a userdata box"}, {LUA_TAG_THREAD, "a thread"}, {LUA_TAG_FULL_USERDATA, "a userdata"},
                  {4, "type tag 4"},               {12, "type tag 12"}};
    fresh(), g_mode = 1, g_text = "42"; /* tolstring would convert a number: a non-string tag must not reach it */
    for (size_t k = 0; k < sizeof k_tags / sizeof k_tags[0]; k++) {
        g_tag = k_tags[k].tag;
        CHECK(hlib_lua_run("error(x)", NULL, 0) == 0 && strstr(hlib_lua_error(), "its message was not read"));
        CHECK(strstr(hlib_lua_error(), k_tags[k].name) || (k_tags[k].tag == T_LUA_TAG_NIL && strstr(hlib_lua_error(), "nil")));
    }
    g_tag = -1; /* the engine pushed nothing */
    CHECK(hlib_lua_run("error(x)", NULL, 0) == 0 && strstr(hlib_lua_error(), "pushed no value"));
    g_tag = T_LUA_TAG_STRING, g_text = "boom"; /* a string: read as it is */
    CHECK(hlib_lua_run("error(x)", NULL, 0) == 0 && !strcmp(hlib_lua_error(), "boom"));
    g_no_ref = 1;
    CHECK(hlib_lua_run("boom()", NULL, 0) == 0 && strstr(hlib_lua_error(), "no message was kept"));

    /* the script lock is held before the runner and given back on every path; the command source a waiting trigger
       wrote is put back ( R90, R90b) */
    for (int mode = 0; mode <= 5; mode++) {
        fresh(), g_mode = mode, g_text = "x", g_source = 10; /* a trigger file wrote 10 and waits for the lock */
        if (mode == 3) g_source = 10;
        hlib_lua_run("c()", NULL, 0);
        CHECK(g_source == 10 && MTX_COUNT == 0 && g_locks >= 1 && g_unlocks >= 1 && g_depth_in_run >= 1);
    }
    fresh(), g_holder.ref = -1, g_source = 10;
    CHECK(hlib_lua_run("c()", NULL, 0) == 1 && g_source == 10 && g_locks == 1 && g_unlocks == 1 && MTX_COUNT == 0); /* nothing returned */
    fresh(), g_mode = 1, g_no_ref = 1, g_source = 10;
    CHECK(hlib_lua_run("c()", NULL, 0) == 0 && g_source == 10 && g_locks == 1 && g_unlocks == 1 && MTX_COUNT == 0);
    fresh(), g_no_lock = 1, g_source = 10; /* the lock row is not resolved: today's run, said once */
    CHECK(hlib_lua_run("c()", NULL, 0) == 1 && g_locks == 0 && g_unlocks == 0 && g_depth_in_run == 0 && strstr(g_logged, "script lock is not resolved"));
    g_logged[0] = 0;
    CHECK(hlib_lua_run("c()", NULL, 0) == 1 && !strstr(g_logged, "not resolved")); /* once */

    /* a guarded read: a bad lock address is a depth of 0, no crash */
    fresh(), g_bad_lock = 1;
    CHECK(hlib_lua_run("return 1", NULL, 0) == 1 && lock_depth() == 0);

    /* the repair releases what the fault left, once per level, each unlock lowering the depth by one, and the levels the
       caller held before the call stay */
    fresh(), g_mode = 4;
    CHECK(hlib_lua_run("select()", NULL, 0) == 0 && MTX_COUNT == 0 && g_unlocks == 2); /* the runner's level and ours */
    CHECK(hlib_lua_poisoned());
    CHECK(MTX_COUNT == 0 && MTX_OWNER == 0xFFFFFFFFu && strstr(g_logged, "2 level(s)): released"));
    fresh(), take(2), g_mode = 5;
    CHECK(hlib_lua_run("select()", NULL, 0) == 0 && MTX_COUNT == 2 && MTX_OWNER == GetCurrentThreadId() && g_unlocks == 3);

    /* an unlock that changes nothing (a layout that is not as read): stopped after one call */
    fresh(), g_unlock_noop = 1, g_mode = 5;
    CHECK(hlib_lua_run("select()", NULL, 0) == 0 && g_unlocks == 1);
    CHECK(strstr(g_logged, "not as read") && hlib_lua_poisoned());

    /* a fault with no mutex taken: nothing released; the runner is poisoned all the same */
    fresh(), g_mode = 2;
    CHECK(hlib_lua_run("boom()", text, sizeof text) == 0 && g_unlocks == 1 && MTX_COUNT == 0 && hlib_lua_poisoned());
    CHECK(hlib_lua_error() == NULL); /* a fault is no Lua error */

    /* poisoned: every later command and file run is refused without calling the runner */
    g_mode = 0, g_runs = 0;
    CHECK(hlib_lua_run("return 1", text, sizeof text) == 0 && g_runs == 0);
    CHECK(hlib_lua_error() && strstr(hlib_lua_error(), "restart the game"));
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 0 && g_runs == 0);

    /* the file run: the same guard, depth read and poison */
    fresh();
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 1 && g_runs == 1 && hlib_lua_error() == NULL);
    g_file_target = 0;
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 0); /* no file runner in this build */
    g_file_target = 1;
    /* the file run reads the same byte: an error with its message, and a failure that kept no holder says so; a file that ran
       and returned nothing leaves no holder either, and is no error */
    g_mode = 1, g_text = "a.lua:3: boom";
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 0 && !strcmp(hlib_lua_error(), "a.lua:3: boom") && !hlib_lua_poisoned());
    g_no_ref = 1;
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 0 && strstr(hlib_lua_error(), "no message was kept"));
    g_mode = 0;
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 1 && hlib_lua_error() == NULL);
    g_no_ref = 0;
    fresh(), g_mode = 4;
    CHECK(hlib_lua_run_file(FILE_TARGET, "mods/x/a.lua") == 0 && MTX_COUNT == 0 && hlib_lua_poisoned());
    HOSTTEST_END("luacmd_test");
}
