/* The command runner's one caller (luacmd.h). The records are the runner's own: an MSVC std::string for the command,
   and a 0x30-byte result the runner writes whole, so a smaller record would let it write over the stack cookie
   (session 2 died so, 2026-10-27). */
#include "hlib.h"
#include "luacmd.h"
#include "targets.h"
#include <stdio.h>
#include <string.h>

typedef struct {
    union {
        char buf[16];
        const char *ptr;
    } u;
    size_t size, cap; /* inline while the capacity is 15 */
} MsvcString;

typedef struct {
    void *ref;
    MsvcString text;
    uint64_t tail;
} ScriptResult;
typedef char script_result_size[sizeof(ScriptResult) == T_SCRIPT_RESULT_SIZE ? 1 : -1];

/* the result's text is freed by its own call since 3.0: without it every text over 15 characters would leak; the script
   engine's mutex and its unlock put a fault's left-over levels back (lock_restore) */
static const int g_need[] = {T_SCRIPT_RUN_COMMAND, T_SCRIPT_RESULT_FREE, T_RECRUIT_FREE_STR, T_DATA_SCRIPT_MANAGER,
                             T_DATA_SCRIPT_LOCK,   T_MTX_UNLOCK};

/* the value of a command, taken back from the script registry (read_value); the mutex of a fault's repair, the lock the call
   holds and the command source it puts back, which the link's start (it resolves only this list of the runner's) has to match too */
static const int g_text_need[] = {T_LUA_RAWGETI, T_LUA_TOLSTRING, T_LUA_SETTOP, T_DATA_SCRIPT_LOCK, T_MTX_UNLOCK,
                                       T_MTX_LOCK, T_DATA_SCRIPT_SOURCE};

const int *hlib_lua_text_targets(int *n) {
    *n = (int)(sizeof g_text_need / sizeof g_text_need[0]);
    return g_text_need;
}

int hlib_lua_run_ok(void) {
    for (size_t i = 0; i < sizeof g_need / sizeof g_need[0]; i++)
        if (!hlib_target_ok(g_need[i])) return 0;
    return 1;
}

const int *hlib_lua_run_targets(int *n) {
    *n = (int)(sizeof g_need / sizeof g_need[0]);
    return g_need;
}

/* The runner never fills the result's text: the value is only a Lua reference, a holder {L, ref} made by lua_ref. So
   the value is taken back from the registry and read as a string, then popped. Needs the three Lua targets, which a
   caller that wants text resolves; without them the text stays "". */
#define LUA_REGISTRYINDEX_117 (-10000)

/* Luau's type tags beyond build117.h's: what lua_rawgeti returns for the value it pushed ( R89, R90) */
#define LUA_TAG_FUNCTION 7
#define LUA_TAG_USERDATA_BOX 8
#define LUA_TAG_THREAD 9
#define LUA_TAG_FULL_USERDATA 10

typedef enum { RV_READ, RV_NO_REFERENCE, RV_NO_TARGETS, RV_NOT_A_STRING, RV_NO_VALUE } ReadVerdict;

/* strict: only a string is read (an error's message); else tolstring converts a number as a returned value needs. *tag
   is the pushed value's type tag, which rawgeti returns (-1: nothing pushed). */
static ReadVerdict read_value(const ScriptResult *out, char *text, int cap, int *tag, int strict) {
    typedef int (*RawGetI)(void *L, int idx, int n);
    typedef const char *(*ToLString)(void *L, int idx, size_t *len);
    typedef void (*SetTop)(void *L, int idx);
    int t;
    RawGetI rawgeti = (RawGetI)hlib_target(T_LUA_RAWGETI);
    ToLString tolstring = (ToLString)hlib_target(T_LUA_TOLSTRING);
    SetTop settop = (SetTop)hlib_target(T_LUA_SETTOP);
    const char *holder = (const char *)out->ref;
    size_t len = 0;
    ReadVerdict verdict = RV_NOT_A_STRING;
    *tag = -1;
    if (!rawgeti || !tolstring || !settop) return RV_NO_TARGETS;
    if (!holder) return RV_NO_REFERENCE;
    void *L = *(void *const *)holder;
    int ref = *(const int *)(holder + sizeof(void *));
    if (ref <= 0) return RV_NOT_A_STRING; /* luaL_ref keeps no registry entry for nil (-1): a command that returned nothing */
    t = rawgeti(L, LUA_REGISTRYINDEX_117, ref);
    *tag = t;
    if (t < 0) return RV_NO_VALUE; /* nothing was pushed: nothing to pop */
    __try {
        const char *s = !strict || t == T_LUA_TAG_STRING ? tolstring(L, -1, &len) : NULL;
        if (s) {
            size_t n = len < (size_t)cap - 1 ? len : (size_t)cap - 1;
            memcpy(text, s, n), text[n] = 0;
            verdict = RV_READ;
        }
    } __finally {
        settop(L, -2); /* the value pushed above is popped on a fault too */
    }
    return verdict;
}

/* A message for the log: printable ASCII and well-formed UTF-8 stay, any other byte (a control character, a lone or
   truncated multi-byte lead, an overlong or surrogate form) becomes '?'. A cap that cut a sequence leaves it cut: also '?'. */
static void printable_utf8(char *s) {
    unsigned char *p = (unsigned char *)s;
    while (*p) {
        int extra = *p >= 0xF0 && *p <= 0xF4 ? 3 : *p >= 0xE0 ? 2 : *p >= 0xC2 && *p <= 0xDF ? 1 : 0;
        if (*p >= 0x20 && *p < 0x7F) {
            p++;
        } else if (*p >= 0xC2 && *p <= 0xF4 && extra) {
            int ok = 1;
            for (int i = 1; ok && i <= extra; i++) ok = (p[i] & 0xC0) == 0x80;
            if (ok && extra == 2 && p[0] == 0xE0 && p[1] < 0xA0) ok = 0; /* overlong */
            if (ok && extra == 2 && p[0] == 0xED && p[1] >= 0xA0) ok = 0; /* a surrogate */
            if (ok && extra == 3 && ((p[0] == 0xF0 && p[1] < 0x90) || (p[0] == 0xF4 && p[1] >= 0x90))) ok = 0;
            if (ok) {
                p += extra + 1;
            } else {
                *p++ = '?';
            }
        } else {
            *p++ = '?';
        }
    }
}

/* what the log says when the error is no string we could read: the reason, and the value's type by its tag (error(x)
   raises any type; the tags are Luau's, the same as luaapi.c reads) */
static void unreadable_message(char *out, int cap, ReadVerdict why, int tag) {
    static const char *const reason[] = {"", "no message was kept (an empty or unreadable file, or a memory error)",
                                          "the library's Lua reads are not resolved", "", "the engine pushed no value"};
    const char *type = tag == T_LUA_TAG_NIL            ? "nil"
                       : tag == T_LUA_TAG_BOOLEAN      ? "a boolean"
                       : tag == T_LUA_TAG_LIGHTUD      ? "a light userdata"
                       : tag == T_LUA_TAG_NUMBER       ? "a number"
                       : tag == T_LUA_TAG_TABLE        ? "a table"
                       : tag == LUA_TAG_FUNCTION       ? "a function"
                       : tag == LUA_TAG_USERDATA_BOX   ? "a userdata box"
                       : tag == LUA_TAG_THREAD         ? "a thread"
                       : tag == LUA_TAG_FULL_USERDATA  ? "a userdata"
                                                       : NULL;
    if (why == RV_NOT_A_STRING && type) snprintf(out, (size_t)cap, "a Lua error (its message was not read: the error's value is %s)", type);
    else if (why == RV_NOT_A_STRING) snprintf(out, (size_t)cap, "a Lua error (its message was not read: the error's value has the Lua type tag %d)", tag);
    else snprintf(out, (size_t)cap, "a Lua error (its message was not read: %s)", reason[why]);
}
/* The runner catches a Lua error itself (Luau throws it as a C++ exception, caught in the protected call) and
   returns as for a value: it keeps the message as the result's reference and sets the result's last word. The
   message of the last failed command of this thread is kept here. */
static __declspec(thread) char t_error[240];
/* the lock depth this thread had when its running command began, -1 outside one: what a fault's repair keeps */
static __declspec(thread) int t_run_held = -1;
static volatile LONG s_poisoned, s_poison_said;

#define POISON_TEXT "the command runner faulted earlier; restart the game"

const char *hlib_lua_error(void) { return t_error[0] ? t_error : NULL; }

int hlib_lua_poisoned(void) { return InterlockedCompareExchange(&s_poisoned, 0, 0) != 0; }

/* The runner gives the script engine's recursive mutex back in a C++ destructor, which an SEH fault in a binding
   skips: the mutex stays held and the render thread hangs (LINK-0). The handler releases the levels this call took,
   each unlock lowering the depth by one, and stops if one does not. Layout (owner and count):; the engine's own
   paths leave no level held. */
static int lock_depth(void) {
    const unsigned char *m = (const unsigned char *)hlib_target(T_DATA_SCRIPT_LOCK);
    volatile int n = 0;
    if (!m || !hlib_target(T_MTX_UNLOCK)) return 0;
    __try { /* the lock's address comes from a table: a bad one must not take the thread down */
        if (*(const volatile DWORD *)(m + T_OFF_SCRIPTLOCK_OWNER) == GetCurrentThreadId())
            n = *(const volatile int *)(m + T_OFF_SCRIPTLOCK_COUNT);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        n = 0;
    }
    return n > 0 && n < 64 ? n : 0;
}

static void lock_restore(int held) {
    void (*unlock)(void *) = (void (*)(void *))hlib_target(T_MTX_UNLOCK);
    void *m = hlib_target(T_DATA_SCRIPT_LOCK);
    int now = lock_depth(), extra = now - held, freed = 0;
    if (!unlock || !m || extra <= 0) return;
    for (int i = 0; i < extra; i++) { /* the surplus once, each unlock lowering the depth by exactly one */
        int before = now;
        unlock(m);
        now = lock_depth();
        if (now != before - 1) {
            hlib_log("lua command: the lock's layout is not as read, the release stops");
            break;
        }
        freed++;
    }
    if (freed) hlib_logf("lua command: the fault left the script engine's lock held (%d level(s)): released", freed);
}

/* The script lock around the whole call ( R90, R90b): the runner writes the command source outside the lock and the
   evaluator reads it under it, and the value is read and freed on the Lua state the lock guards. The lock is the
   engine's own recursive one, so the evaluator's take inside is fine. Without its targets the call runs unlocked,
   said once. */
static int take_script_lock(void) {
    int (*lock)(void *) = (int (*)(void *))hlib_target(T_MTX_LOCK);
    void *m = hlib_target(T_DATA_SCRIPT_LOCK);
    static volatile LONG said;
    if (!lock || !m || !hlib_target(T_MTX_UNLOCK)) {
        if (0 == InterlockedExchange(&said, 1)) hlib_log("lua command: the script lock is not resolved, a command runs without it");
        return 0;
    }
    lock(m);
    return 1;
}

static void give_script_lock(void) {
    void (*unlock)(void *) = (void (*)(void *))hlib_target(T_MTX_UNLOCK);
    if (unlock) unlock(hlib_target(T_DATA_SCRIPT_LOCK));
}

/* the command source the engine's runner leaves 0: what a trigger file waiting for the lock wrote is put back */
static void put_back_source(volatile int *cell, int value) {
    __try {
        if (cell) *cell = value;
    } __except (hlib_fault_filter(GetExceptionCode())) {
        hlib_log("lua command: the command source could not be put back");
    }
}

/* One guarded call of the engine's runner (a command string or an archived file: the same record and key): the depth read,
   the fault's repair and the poison flag are shared. After a fault in the runner every later call is refused for the
   session: the state it left is half unwound. */
static int run_guarded(int target, const char *cmd, char *text, int cap) {
    void *(*run)(void *, ScriptResult *, MsvcString *, int) = (void *(*)(void *, ScriptResult *, MsvcString *, int))hlib_target(target);
    void (*drop)(ScriptResult *) = (void (*)(ScriptResult *))hlib_target(T_SCRIPT_RESULT_FREE);
    void (*drop_text)(MsvcString *) = (void (*)(MsvcString *))hlib_target(T_RECRUIT_FREE_STR);
    void **g = (void **)hlib_target(T_DATA_SCRIPT_MANAGER);
    MsvcString in = {0};
    ScriptResult out = {0};
    size_t len = cmd ? strlen(cmd) : 0;
    volatile int ran = 0, failed = 0, faulted = 0, locked = 0, have_source = 0, saved_source = 0;
    volatile int *source = (volatile int *)hlib_target(T_DATA_SCRIPT_SOURCE);
    int outer = t_run_held;
    t_error[0] = 0;
    if (text && cap > 0) text[0] = 0;
    if (InterlockedCompareExchange(&s_poisoned, 0, 0)) {
        memcpy(t_error, POISON_TEXT, sizeof POISON_TEXT);
        if (0 == InterlockedExchange(&s_poison_said, 1)) hlib_log("lua command: refused, " POISON_TEXT);
        return 0;
    }
    if (!len || !run || !drop || !drop_text || !g || !*g) return 0;
    if (len < 16) memcpy(in.u.buf, cmd, len + 1), in.cap = 15;
    else in.u.ptr = cmd, in.cap = len; /* read only: the runner copies it into its own "return ..." */
    in.size = len;
    out.text.cap = 15;
    t_run_held = lock_depth();
    __try {
        locked = take_script_lock();
        if (locked && source) saved_source = *source, have_source = 1;
        run((char *)*g - T_OFF_SCRIPTMGR_HOLDER, &out, &in, T_SCRIPT_SOURCE_KEY);
        ran = 1;
        if ((out.tail & 0xff) == 0) { /* a Lua error (the byte is 1 once the call ran, a file that yielded too): the value is the message */
            int tag;
            ReadVerdict why = read_value(&out, t_error, (int)sizeof t_error, &tag, 1);
            failed = 1;
            if (why == RV_READ) printable_utf8(t_error);
            else unreadable_message(t_error, (int)sizeof t_error, why, tag);
        } else if (text && cap > 0 && out.text.size && out.text.size < 1u << 20) {
            const char *p = out.text.cap > 15 ? out.text.u.ptr : out.text.u.buf;
            size_t n = out.text.size < (size_t)cap - 1 ? out.text.size : (size_t)cap - 1;
            memcpy(text, p, n), text[n] = 0;
        } else if (text && cap > 0) {
            int tag;
            read_value(&out, text, cap, &tag, 0);
        }
        drop(&out); /* as the key binding does: the Lua reference, then the text (its own call since 3.0) */
        drop_text(&out.text);
        if (have_source) put_back_source(source, saved_source), have_source = 0;
        if (locked) give_script_lock(), locked = 0;
    } __except (hlib_fault_filter(GetExceptionCode())) {
        faulted = 1;
        hlib_log("lua command: a fault in the runner");
        if (have_source) put_back_source(source, saved_source);
        lock_restore(t_run_held); /* our own level is among the surplus */
    }
    t_run_held = outer;
    if (faulted) {
        InterlockedExchange(&s_poisoned, 1);
        InterlockedExchange(&s_poison_said, 1);
        hlib_log("lua command: " POISON_TEXT);
    }
    if (ran && !failed) t_error[0] = 0; /* a nested run's failed message must not outlive this success */
    return ran && !failed;
}

int hlib_lua_run(const char *cmd, char *text, int cap) { return run_guarded(T_SCRIPT_RUN_COMMAND, cmd, text, cap); }

int hlib_lua_run_file(int run_target, const char *path) { return run_guarded(run_target, path, NULL, 0); }
