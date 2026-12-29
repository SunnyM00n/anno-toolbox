/* Script binding layer. When the engine creates its script state, it registers its own globals and every class
   binding and then returns; an observer on that function's exit adds the library's tables to the fresh state, on the
   engine's thread and under the engine's own script lock, the same moment the game's own bindings appear. A new
   state (the engine creates it again) gets the tables again. Should the state exist before the observer is placed,
   the first script call of one of four common bindings hands it over instead. With the switch lifecycle on, a module
   that comes up after that gets its table on the next UI frame at the title, under the same lock. Start at
   hlib_luaapi_install. */
#include "core_int.h"
#include "framework.h"
#include "lifecycle_logic.h"
#include "luacmd.h"
#include "targets.h"
#include "luastack.h"
#include "script_api.h"

typedef void *(*MakeFn)(void *L, void *fn, const char *name, int nupvals, long long extra);
typedef void (*PushStr)(void *L, const char *s, unsigned long long len);
typedef void (*SetEntry)(void *L, int table_index);
typedef void *(*NewTable)(void *L, int narr, int nrec);
typedef void *(*PushValue)(void *L, int idx);
typedef int (*CheckStack)(void *L, int n);
typedef void (*SetTop)(void *L, int idx);
typedef void *(*Index2Adr)(void *L, int idx);
typedef const char *(*ToLString)(void *L, int idx, unsigned long long *len);
typedef int (*MtxFn)(void *mtx);

static int str_len(const char *s) {
    int n = 0;
    while (s[n]) n++;
    return n;
}

/* the stack helpers (the module side in hlib.h) */

static int new_table(void *L, int nrec) {
    NewTable nt = (NewTable)hlib_target(T_LUA_CREATETABLE);
    if (!L || !nt) return 0;
    nt(L, 0, nrec);
    return 1;
}

/* The globals table of a state, 0 when the pseudo index gives none. The engine refuses a store into a read-only
   table with a script error, which outside a protected call would end the game. */
static unsigned char *globals_table(void *L) {
    Index2Adr adr = (Index2Adr)hlib_target(T_LUA_INDEX2ADR);
    unsigned char *g = adr ? (unsigned char *)adr(L, T_LUA_GLOBALS_INDEX) : NULL;
    if (!g || *(int *)(g + T_LUA_OFF_TAG) != T_LUA_TAG_TABLE) return NULL;
    return *(unsigned char **)g;
}

static int globals_writable(void *L) {
    unsigned char *t = globals_table(L);
    return t && !t[T_LUA_OFF_TABLE_READONLY];
}

/* _G[name] = the table on top, which stays on the stack's top as it was */
static int set_global(void *L, const char *name) {
    PushStr push = (PushStr)hlib_target(T_LUA_PUSHLSTRING);
    PushValue pv = (PushValue)hlib_target(T_LUA_PUSHVALUE);
    SetEntry set = (SetEntry)hlib_target(T_LUA_SETTABLE_TOP);
    if (!L || !push || !pv || !set || !globals_writable(L)) return 0;
    push(L, name, (unsigned long long)str_len(name));
    pv(L, -2);
    set(L, T_LUA_GLOBALS_INDEX);
    return 1;
}

static int room(void *L, int n) {
    CheckStack cs = (CheckStack)hlib_target(T_LUA_CHECKSTACK);
    return ls_room(L, n) || (cs && cs(L, n));
}

int hlib_lua_pushnumber(void *L, double v) {
    if (!room(L, 1)) return 0;
    ls_push_number(L, v);
    return 1;
}

int hlib_lua_pushbool(void *L, int b) {
    if (!room(L, 1)) return 0;
    ls_push_bool(L, b);
    return 1;
}

int hlib_lua_pushstring(void *L, const char *s, int len) {
    PushStr push = (PushStr)hlib_target(T_LUA_PUSHLSTRING);
    int taken = ls_ui_capture(L, s, len); /* the UI binding's own frame has no script state to push into */
    if (taken >= 0) return taken;
    if (!push || !s || len < 0 || !room(L, 1)) return 0;
    push(L, s, (unsigned long long)len);
    return 1;
}

int hlib_lua_arg(void *L, int n, double *out) { return ls_number(L, ls_first_arg(L) + n - 1, out); }

double hlib_lua_num(void *L, int n) {
    double v = 0;
    hlib_lua_arg(L, n, &v);
    return v;
}

int hlib_lua_argstring(void *L, int n, char *out, int cap) {
    ToLString tls = (ToLString)hlib_target(T_LUA_TOLSTRING);
    int i = ls_first_arg(L) + n - 1;
    if (cap < 1) return 0;
    out[0] = 0;
    if (hlib_script_from_ui() && ls_ui_text(L, i, out, cap)) return 1; /* a typed text from the UI binding */
    if (!tls || ls_tag(L, i) != T_LUA_TAG_STRING) return 0; /* a string only: no type change, no collection step */
    unsigned long long len = 0;
    const char *s = tls(L, i, &len);
    int k = 0;
    for (; s && k < cap - 1 && (unsigned long long)k < len; k++) out[k] = s[k];
    out[k] = 0;
    return 1;
}

/* the declared functions: bound C functions behind one guarded entry */

#define MAX_BOUND 768
typedef struct {
    int decl;
    HlibScriptFn fn;
    volatile LONG dead;
    int module; /* the function's own gate (script_api.h: its module, else its table's), -1 none (HelperLibrary, HelperLink) */
} Bound;
static Bound s_bound[MAX_BOUND];
static volatile int s_nbound;
static volatile LONG s_bound_lock; /* a bind and a registration both add entries */
#define MAX_TABLES HLIB_SCRIPT_TABLES_MAX /* the declarations' check fails above this (script_api.c) */
static volatile LONG s_revision[MAX_TABLES];

/* the modules that gate each table's functions, as registry indexes; the registry is complete before the first ask */
typedef struct {
    int n, core; /* core: a function without a gate, so the table is always there */
    int module[HLIB_SCRIPT_GATES_MAX];
} Gates;

static const Gates *table_gates(int t) {
    static Gates s_gates[MAX_TABLES];
    static volatile LONG s_done;
    if (!s_done) {
        for (int i = 0; i < hlib_script_table_count() && i < MAX_TABLES; i++) {
            const char *names[HLIB_SCRIPT_GATES_MAX];
            int core = 0, n = hlib_script_table_modules(i, names, HLIB_SCRIPT_GATES_MAX, &core);
            s_gates[i].n = n < HLIB_SCRIPT_GATES_MAX ? n : HLIB_SCRIPT_GATES_MAX; /* the check refuses more */
            s_gates[i].core = core;
            for (int k = 0; k < s_gates[i].n; k++) s_gates[i].module[k] = hlib_module_index(names[k]);
        }
        InterlockedExchange(&s_done, 1);
    }
    return t >= 0 && t < MAX_TABLES ? &s_gates[t] : NULL;
}

/* the per-call gate of a table's Revision: open when the table has an ungated function or any of its modules is open */
static int table_open(int t) {
    const Gates *g = table_gates(t);
    if (!g || g->core) return 1;
    for (int k = 0; k < g->n; k++)
        if (hlib_module_open(g->module[k])) return 1;
    return 0;
}

static int table_uses(int t, int module) {
    const Gates *g = table_gates(t);
    for (int k = 0; g && k < g->n; k++)
        if (g->module[k] == module) return 1;
    return 0;
}

static void bound_lock(void) {
    while (InterlockedCompareExchange(&s_bound_lock, 1, 0)) Sleep(0);
}
static void bound_unlock(void) { InterlockedExchange(&s_bound_lock, 0); }

/* the entry of a declaration, made when there is none (its function unset); call under bound_lock */
static Bound *bound_of(int decl) {
    for (int i = 0; i < s_nbound; i++)
        if (s_bound[i].decl == decl) return &s_bound[i];
    if (s_nbound >= MAX_BOUND) return NULL;
    const char *m = hlib_script_fn_module(decl);
    s_bound[s_nbound].decl = decl;
    s_bound[s_nbound].fn = NULL;
    s_bound[s_nbound].module = m ? hlib_module_index(m) : -1;
    Bound *made = &s_bound[s_nbound];
    MemoryBarrier(); /* the entry is written before the count shows it: hlib_script_find reads the count without the lock */
    s_nbound = s_nbound + 1;
    return made;
}

int hlib_script_bind_rows(const char *table, const HlibScriptRow *rows, size_t n) {
    int bound = 0;
    for (size_t i = 0; i < n; i++) bound += hlib_script_bind(table, rows[i].name, rows[i].fn);
    return bound;
}

int hlib_script_bind(const char *table, const char *name, HlibScriptFn fn) {
    int d = hlib_script_fn_index(table, name);
    if (d < 0) {
        hlib_logf("script: %s.%s is not declared (script_api.h), not bound", table, name);
        return 0;
    }
    bound_lock();
    Bound *b = bound_of(d);
    if (b) b->fn = fn;
    bound_unlock();
    return b != NULL;
}

void hlib_script_changed(const char *table) {
    int t = hlib_script_table_index(table);
    if (t >= 0 && t < MAX_TABLES) InterlockedIncrement(&s_revision[t]);
}

/* as a script sees it: the function only while its own module runs, none once it was muted */
HlibScriptFn hlib_script_find(const char *table, const char *name) {
    int d = hlib_script_fn_index(table, name);
    if (d < 0 || !hlib_script_fn_exposed(d, hlib_module_active)) return NULL;
    for (int i = 0; i < s_nbound; i++)
        if (s_bound[i].decl == d) return s_bound[i].dead || !hlib_module_open(s_bound[i].module) ? NULL : s_bound[i].fn;
    return NULL;
}

long hlib_script_revision(const char *table) {
    int t = hlib_script_table_index(table);
    return t >= 0 && t < MAX_TABLES ? s_revision[t] : 0;
}

static __declspec(thread) int t_ui_call; /* the UI binding's click is calling a script action on this thread */
int hlib_script_ui_call(int on) {
    int was = t_ui_call;
    t_ui_call = on != 0;
    return was;
}
int hlib_script_from_ui(void) { return t_ui_call; }

static void *upvalue_1(void *L) {
    Index2Adr adr = (Index2Adr)hlib_target(T_LUA_INDEX2ADR);
    unsigned char *v = adr ? (unsigned char *)adr(L, T_LUA_UPVALUE_1) : NULL;
    return v && *(int *)(v + T_LUA_OFF_TAG) == T_LUA_TAG_LIGHTUD ? *(void **)v : NULL;
}

/* A script error travels as a C++ exception; it passes through (the core's filter), every other fault stops here. A
   table stays in the state after its module stopped: the gate (open for all with the switch lifecycle off) mutes it. */
static int call_bound(void *L) {
    Bound *b = (Bound *)upvalue_1(L);
    int top = ls_gettop(L), n = 0;
    if (!b || !b->fn || b->dead || !hlib_module_open(b->module)) return 0;
    __try {
        n = b->fn(L);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        if (0 == InterlockedExchange(&b->dead, 1))
            hlib_logf("script: fault in %s.%s, it answers nothing from now on", hlib_script_fn(b->decl)->table,
                       hlib_script_fn(b->decl)->name);
        ls_settop(L, top);
        return 0;
    }
    return n < 0 || n > ls_gettop(L) - top ? 0 : n;
}

/* a stopped module's table stays in the state and answers nothing, its Revision too (the gate, open with the switch off) */
static int call_revision(void *L) {
    volatile LONG *r = (volatile LONG *)upvalue_1(L);
    if (!r || !table_open((int)(r - s_revision))) return 0;
    return hlib_lua_pushnumber(L, (double)*r);
}

/* t[name] = closure(fn, upvalue p), for the table on top */
static int add_closure(void *L, const char *name, void *fn, void *p) {
    PushStr push = (PushStr)hlib_target(T_LUA_PUSHLSTRING);
    MakeFn make = (MakeFn)hlib_target(T_LUA_REGISTER_CFUNCTION);
    SetEntry set = (SetEntry)hlib_target(T_LUA_SETTABLE_TOP);
    if (!push || !make || !set || !room(L, 3)) return 0;
    push(L, name, (unsigned long long)str_len(name));
    ls_push_lightud(L, p);
    make(L, fn, name, 1, 0);
    set(L, -3);
    return 1;
}

/* the core's own table */

static int nat_version(void *L) { return hlib_lua_pushnumber(L, HLIB_SCRIPT_VERSION); }
static int nat_available(void *L) { return hlib_lua_pushbool(L, 1); }
static int nat_enabled(void *L) {
    char key[64];
    return hlib_lua_pushbool(L, hlib_lua_argstring(L, 1, key, sizeof(key)) && hlib_module_active(key));
}
static int nat_local_owner(void *L) { return hlib_lua_pushnumber(L, hlib_local_participant()); }
static int nat_participant_count(void *L) { return hlib_lua_pushnumber(L, hlib_participant_count(NULL)); }
static int nat_participant_at(void *L) {
    double i = 0;
    HlibParticipant p;
    if (!hlib_lua_arg(L, 1, &i) || !hlib_participant_info(NULL, (int)i - 1, &p)) return 0;
    hlib_lua_pushnumber(L, p.guid);
    hlib_lua_pushnumber(L, p.kind);
    hlib_lua_pushbool(L, p.is_ai);
    hlib_lua_pushnumber(L, p.difficulty);
    return 4;
}

static void bind_native(void) {
    hlib_script_bind("HelperLibrary", "Version", nat_version);
    hlib_script_bind("HelperLibrary", "Available", nat_available);
    hlib_script_bind("HelperLibrary", "Enabled", nat_enabled);
    hlib_script_bind("HelperLibrary", "LocalOwner", nat_local_owner);
    hlib_script_bind("HelperLibrary", "ParticipantCount", nat_participant_count);
    hlib_script_bind("HelperLibrary", "ParticipantAt", nat_participant_at);
}

/* registration on a state */

static unsigned char s_present[MAX_TABLES];   /* the table went into the current state (the late add's view) */
static volatile LONG s_late_asked;            /* a module came up or a state was made: the late add looks again */
static volatile LONG s_announced[MAX_TABLES]; /* its module came up, its functions bound (the core said so) */

/* at a state's creation: whether table t goes in now (mlc_creation_takes) */
static int creation_takes(int t) {
    const Gates *g = table_gates(t);
    MlcScriptTable s = {t < MAX_TABLES && s_announced[t], hlib_script_table_exposed(t, hlib_module_active), 0};
    return mlc_creation_takes(hlib_lifecycle_enabled(), !g || g->core, &s);
}

static int register_table(void *L, int t) {
    const HlibScriptTableDecl *d = hlib_script_table(t);
    int nfn = 0, missing = 0;
    if (t >= MAX_TABLES) {
        hlib_logf("script: table %s is past the %d the binding keeps, not registered", d->table, MAX_TABLES);
        return 0;
    }
    if (!new_table(L, 8)) return 0;
    add_closure(L, HLIB_SCRIPT_REVISION, (void *)call_revision, (void *)&s_revision[t]);
    const Gates *gates = table_gates(t);
    int shared = gates && gates->n + gates->core > 1; /* several modules fill it: one may bind after the table went in */
    for (int i = 0; i < hlib_script_fn_count(); i++) {
        if (lstrcmpA(hlib_script_fn(i)->table, d->table) != 0) continue;
        Bound *b = NULL;
        bound_lock();
        for (int k = 0; k < s_nbound; k++)
            if (s_bound[k].decl == i) b = &s_bound[k];
        if (!b && shared) b = bound_of(i); /* its closure answers nothing until the module binds it */
        bound_unlock();
        if (!b || (!b->fn && !shared)) {
            missing++;
            continue;
        }
        nfn += add_closure(L, hlib_script_fn(i)->name, (void *)call_bound, b);
    }
    char published[HLIB_SCRIPT_NAME_CAP];
    const char *global = hlib_script_global(t, published, sizeof(published)); /* the branch's prefix */
    int ok = set_global(L, global);
    ls_settop(L, ls_gettop(L) - 1);
    if (ok) {
        s_present[t] = 1;
        hlib_logf("script: %s registered, Revision and %d function(s)%s", global, nfn,
                   missing ? " (some declared ones are not bound)" : "");
    }
    return ok;
}

static void *s_state;     /* the state the tables went into last */
static void *s_main;      /* the engine's own state at that moment (s_state may be a script's thread) */
static volatile LONG s_generation;

typedef struct {
    void *L;
    int top, may_open;
    const unsigned char *late; /* the late add's tables; 0 at a state's creation: every active module's */
} RegCall;

/* The engine's sandbox makes the main state's globals read-only once its own globals are in (a script's thread reads
   them through its own environment); at the state's creation, under the script lock, the library opens them for its
   tables and closes them again, as the late add does under the same lock. A state met late, inside a script call, is
   left as it is. */
static void register_work(void *p) {
    RegCall *c = (RegCall *)p;
    void *L = c->L;
    int tables = 0;
    c->top = ls_gettop(L);
    unsigned char *g = globals_table(L);
    if (!room(L, 8) || !g) {
        hlib_logf("script: the state has %s, no tables added", g ? "no room on its stack" : "no globals table");
        return;
    }
    unsigned char closed = g[T_LUA_OFF_TABLE_READONLY];
    if (closed && !c->may_open) {
        hlib_log("script: the state's globals are read-only (the engine's sandbox), no tables added");
        return;
    }
    if (closed) g[T_LUA_OFF_TABLE_READONLY] = 0;
    __try {
        for (int t = 0; t < hlib_script_table_count(); t++)
            if (c->late ? c->late[t] && !s_present[t] : creation_takes(t)) tables += register_table(L, t);
    } __finally {
        if (closed) g[T_LUA_OFF_TABLE_READONLY] = closed;
    }
    hlib_logf(c->late ? "script: %d table(s) added late to state %d (lifecycle)%s" : "script: %d table(s) on state %d%s",
              tables, (int)s_generation, closed ? " (its read-only globals opened for them and closed again)" : "");
    if (!c->late) hlib_dispatch_lua(L);
}

static void run_registration(RegCall *c, const char *site) {
    SetTop settop = (SetTop)hlib_target(T_LUA_SETTOP);
    hlib_guarded(site, register_work, c);
    if (settop && c->top >= 0 && ls_gettop(c->L) != c->top) settop(c->L, c->top); /* the stack as the engine had it */
}

static void *engine_state(void *engine) { return engine ? *(void **)((char *)engine + T_OFF_ENGINE_STATE) : NULL; }

/* the script manager's engine, 0 none yet */
static void *script_engine(void) {
    void **g = (void **)hlib_target(T_DATA_SCRIPT_MANAGER);
    void *engine = NULL;
    __try {
        char *mgr = g && *g ? (char *)*g - T_OFF_SCRIPTMGR_HOLDER : NULL;
        engine = mgr ? *(void **)(mgr + T_OFF_SCRIPTMGR_ENGINE) : NULL;
    } __except (hlib_fault_filter(GetExceptionCode())) {
        engine = NULL;
    }
    return engine;
}

static void *current_state(void) {
    void *engine = script_engine(), *L = NULL;
    __try {
        L = engine_state(engine);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        L = NULL;
    }
    return L;
}

static void register_all(void *L, const char *how, int may_open) {
    RegCall c = {L, -1, may_open, NULL};
    LONG gen = InterlockedIncrement(&s_generation);
    hlib_logf("script: state %d %s", (int)gen, how);
    s_state = L;
    s_main = current_state();
    if (!s_main) s_main = L;
    for (int t = 0; t < MAX_TABLES; t++) s_present[t] = 0; /* a new state: none of ours in it yet */
    run_registration(&c, "script");
    if (hlib_lifecycle_enabled()) InterlockedIncrement(&s_late_asked); /* a table it could not take comes at the title */
}

/* the capture */

static long long (*o_init)(void *engine);

static long long init_observer(void *engine) {
    long long r = o_init(engine);
    void *L = NULL;
    __try {
        L = engine_state(engine);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        L = NULL;
    }
    if (!L) {
        hlib_log("script: the engine created no state, nothing added");
        return r;
    }
    void *lock = hlib_target(T_DATA_SCRIPT_LOCK);
    MtxFn mlock = (MtxFn)hlib_target(T_MTX_LOCK), munlock = (MtxFn)hlib_target(T_MTX_UNLOCK);
    int locked = lock && mlock && munlock;
    if (locked) mlock(lock);
    __try {
        register_all(L, "created by the engine, adding the tables", 1);
    } __finally {
        if (locked) munlock(lock); /* an engine exception travelling out must not leave the script mutex held */
    }
    return r;
}

/* The late path: a binding's validity check runs inside a script call, so its argument is the running
   state; it hands over the state once, and only when the engine's creation was missed. */
static volatile LONG s_late_claimed;
static int s_takeover_wanted;
static void late_claim(void *L) {
    if (L && !s_state && 0 == InterlockedCompareExchange(&s_late_claimed, 1, 0))
        register_all(L, "met in a script call (it existed before the library was up), adding the tables", 0);
}

/* The frame path: the validity checks run only for scripts of their classes, so a branch start that never ran one (LINK-0,
   start 2) had no tables. A UI frame, outside a script call, takes the state under the script lock as the late add does
   (the rule: lifecycle_logic.c mlc_takeover; one claim with the call path). */
static void take_lock(void) { ((MtxFn)hlib_target(T_MTX_LOCK))(hlib_target(T_DATA_SCRIPT_LOCK)); }
static void take_unlock(void) { ((MtxFn)hlib_target(T_MTX_UNLOCK))(hlib_target(T_DATA_SCRIPT_LOCK)); }
static int take_have(void) { return s_state != NULL; }
static int take_claim(void) { return 0 == InterlockedCompareExchange(&s_late_claimed, 1, 0); }
static void take_release(void) { InterlockedExchange(&s_late_claimed, 0); }
static int take_register(void *L) {
    int ok = 1;
    __try {
        register_all(L, "taken on a UI frame (the engine's state existed before the library), adding the tables", 1);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        ok = 0;
        hlib_log("script: a fault while the tables were added to the state taken on a UI frame");
    }
    return ok;
}

static void takeover_frame(void *ui) {
    static ULONGLONG s_retry_at;
    static int s_tries, s_said;
    (void)ui;
    if (s_state || InterlockedCompareExchange(&s_late_claimed, 0, 0) || GetTickCount64() < s_retry_at) return;
    s_retry_at = GetTickCount64() + 500;
    MlcTakeEnv env = {hlib_lua_poisoned, hlib_target(T_DATA_SCRIPT_LOCK) && hlib_target(T_MTX_LOCK) && hlib_target(T_MTX_UNLOCK),
                      take_lock, take_unlock, current_state, take_have, take_claim, take_release, take_register};
    int r = mlc_takeover_run(&env, &s_tries);
    if (r == MLC_TAKE_NOLOCK && 0 == s_said++) hlib_log("script: the engine's script lock is not resolved: the state taken over by a UI frame is left alone");
    if (r == MLC_TAKE_GAVE_UP) hlib_log("script: the tables could not be added to the state taken on a UI frame (three faults); this start has none");
}

#define CAPTURE(n)                        \
    static long long (*o_cap##n)(void *); \
    static long long cap##n(void *L) {    \
        late_claim(L);                    \
        return o_cap##n(L);               \
    }
CAPTURE(0)
CAPTURE(1)
CAPTURE(2)
CAPTURE(3)

/* the script engine as it is now: 0 none yet, 1 constructed, 2 its state exists */
static int engine_now(void) {
    void *engine = script_engine();
    int st = 0;
    __try {
        st = !engine ? 0 : engine_state(engine) ? 2 : 1;
    } __except (hlib_fault_filter(GetExceptionCode())) {
        st = 0;
    }
    return st;
}

static const int s_need[] = {T_LUA_REGISTER_CFUNCTION, T_LUA_PUSHLSTRING, T_LUA_SETTABLE_TOP, T_LUA_CREATETABLE,
                             T_LUA_PUSHVALUE, T_LUA_CHECKSTACK, T_LUA_SETTOP, T_LUA_INDEX2ADR,
                             T_LUA_TOLSTRING, T_LUA_ENGINE_INIT};

/* Called on every pass of the target resolution until it returns 1, so the observer is in place as
   early as its own targets allow. final: the last pass, log what is missing. */
int hlib_luaapi_install(int final) {
    for (int i = 0; i < (int)(sizeof(s_need) / sizeof(s_need[0])); i++)
        if (!hlib_target_ok(s_need[i])) {
            if (final) hlib_log("script: binding helpers not resolved on this build, no script functions added");
            return final;
        }
    bind_native();
    HlibLayer e = {T_LUA_ENGINE_INIT, HLIB_AFTER, (void *)init_observer, (void **)&o_init, 0};
    if (!hlib_layers("script", &e, 1)) {
        hlib_log("script: the state's creation could not be observed, no script functions added");
        return 1;
    }
    int now = engine_now();
    if (!hlib_target_ok(T_MTX_LOCK) || !hlib_target_ok(T_MTX_UNLOCK) || !hlib_target_ok(T_DATA_SCRIPT_LOCK))
        hlib_log("script: the engine's script lock is not resolved, tables are added without it");
    if (now == 0) {
        hlib_log("script: observing the state's creation (no script engine yet)");
        return 1;
    }
    const HlibLayer late[4] = {{T_LUA_CAPTURE_0, HLIB_BEFORE, (void *)cap0, (void **)&o_cap0, 0},
                                {T_LUA_CAPTURE_1, HLIB_BEFORE, (void *)cap1, (void **)&o_cap1, 0},
                                {T_LUA_CAPTURE_2, HLIB_BEFORE, (void *)cap2, (void **)&o_cap2, 0},
                                {T_LUA_CAPTURE_3, HLIB_BEFORE, (void *)cap3, (void **)&o_cap3, 0}};
    s_takeover_wanted = 1; /* hlib_luaapi_late_install subscribes the frame */
    int ok = 1;
    for (int i = 0; i < 4; i++) ok &= hlib_target_ok(late[i].target);
    if (ok && hlib_layers("script", late, 4))
        hlib_logf("script: the script engine was up before the library (%s); the next script call hands over the state",
                   now == 2 ? "its state exists" : "constructed");
    else
        hlib_log("script: the script engine was up before the library and the late capture is not available; "
                  "the tables come with the next state");
    return 1;
}

/* The late table add: a module that comes up after the state got our tables gets its own on a UI frame at the title,
   under the engine's script lock, its globals opened and closed again as at the state's creation. A stopped module's
   table stays and answers nothing. Nothing of it runs with the switch lifecycle off. */
static LONG s_late_seen, s_wait_seen;
static int s_late_lines;

void hlib_script_module_started(int module) {
    int any = 0;
    if (!hlib_lifecycle_enabled() || module < 0) return;
    for (int t = 0; t < hlib_script_table_count(); t++)
        if (table_uses(t, module)) InterlockedExchange(&s_announced[t], 1), any = 1;
    if (any) InterlockedIncrement(&s_late_asked);
}

/* the plan over what the binding knows now; MLC_LATE_* */
static int late_plan(int lock, unsigned char *add, int *count, const char **why) {
    MlcScriptTable t[MAX_TABLES];
    MlcLateFacts f = {hlib_lifecycle_enabled(), s_state != NULL, hlib_sessions_live() > 0, lock};
    int n = hlib_script_table_count(); /* never past MAX_TABLES */
    for (int i = 0; i < n; i++) {
        const Gates *g = table_gates(i);
        t[i].announced = s_announced[i] != 0;
        t[i].active = 0; /* any module of the table runs */
        for (int k = 0; g && k < g->n; k++) {
            int m = g->module[k];
            t[i].active |= m >= 0 && m < s_module_count && s_module_active[m];
        }
        t[i].present = s_present[i];
    }
    return mlc_late_tables(&f, t, n, add, count, why);
}

static void late_frame(void *ui) {
    static ULONGLONG s_retry_at;
    unsigned char add[MAX_TABLES] = {0};
    const char *why;
    int count;
    LONG asked = s_late_asked;
    void *lock = hlib_target(T_DATA_SCRIPT_LOCK);
    MtxFn mlock = (MtxFn)hlib_target(T_MTX_LOCK), munlock = (MtxFn)hlib_target(T_MTX_UNLOCK);
    (void)ui;
    if (asked == s_late_seen || GetTickCount64() < s_retry_at) return;
    int plan = late_plan(lock && mlock && munlock && hlib_target_ok(T_DATA_SCRIPT_MANAGER), add, &count, &why);
    if (plan == MLC_LATE_WAIT) {
        s_retry_at = GetTickCount64() + 1000; /* a session lasts: asked again once a second, not every frame */
        if (s_wait_seen != asked) { /* one line per module that came up, not one a second */
            s_wait_seen = asked;
            hlib_log_n(&s_late_lines, 16, "script: %d table(s) of modules that came up later wait: %s", count, why);
        }
        return;
    }
    if (plan == MLC_LATE_ADD) {
        mlock(lock);
        __try {
            void *L = current_state();
            RegCall c = {L, -1, 1, add};
            if (L && L == s_main) run_registration(&c, "script late");
            else hlib_log_n(&s_late_lines, 16, "script: the engine's state is not the one our tables went into; its "
                                               "creation adds the tables of the active modules");
        } __finally {
            munlock(lock); /* a fault travelling out must not leave the script mutex held */
        }
    }
    s_late_seen = asked;
}

void hlib_luaapi_late_install(int final) {
    static int s_tried, s_take_tried;
    if (s_takeover_wanted && !s_take_tried && (hlib_target_ok(T_UI_FRAME) || final)) {
        s_take_tried = 1;
        if (!hlib_on_ui_frame("script takeover", takeover_frame))
            hlib_log("script: the UI frame is not in place, so only a script call hands over the state that existed before the library");
    }
    if (s_tried || !hlib_lifecycle_enabled()) return;
    if (!hlib_target_ok(T_UI_FRAME) && !final) return; /* its target is still polled */
    s_tried = 1; /* once: a second call would subscribe twice */
    if (hlib_on_ui_frame("script", late_frame))
        hlib_log("script: a module that comes up after the state got its tables gets its own at the title (lifecycle)");
    else
        hlib_log("script: the UI frame is not in place, so a module that comes up later gets no table before the next "
                 "state (lifecycle)");
}
