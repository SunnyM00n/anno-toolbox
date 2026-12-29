/* The modules' locks: made once each, every entry from the engine run under its module's lock and the SEH guard
   (hlib_locked, hlib_locked_script), the session ends a busy lock keeps for its holder, and the cost meter whose
   busiest locks the watcher logs once per period (core_perf_report). */
#include "core_int.h"
#include "framework.h"

/* module locks and their cost meter; a lock past the table runs unmetered (logged) */
#define MAX_METERED 128
static HlibLock *s_metered[MAX_METERED];
static volatile LONG s_nmetered;
static LONG64 s_qpf;
static SRWLOCK s_lock_init = SRWLOCK_INIT;

/* once per lock even when two threads come at once: the second waits for the first, then finds it ready */
void hlib_lock_init(HlibLock *k, const char *name) {
    if (k->ready) return;
    AcquireSRWLockExclusive(&s_lock_init);
    if (!k->ready) {
        InitializeCriticalSection(&k->cs);
        k->name = name;
        k->dead = 0;
        k->module = hlib_installing_module(); /* the gate's module; -1 for a lock made outside an install */
        LONG i = InterlockedIncrement(&s_nmetered) - 1;
        if (i < MAX_METERED) s_metered[i] = k;
        else hlib_logf("core: the cost meter holds %d locks, %s is not metered", MAX_METERED, name);
        InterlockedExchange(&k->ready, 1);
    }
    ReleaseSRWLockExclusive(&s_lock_init);
}

/* A lock died (terminal): its module is faulted, and a pause owner that several modules share through it (energy and
   eco: one engine, one lock) gives its claims up whichever module the lock names. */
static void lock_died(HlibLock *k, int module, const char *site) {
    core_lc_fault(module, site);
    if (k->pause_owner) hlib_pause_release_owner(k->pause_owner);
}

int hlib_lock_fault(HlibLock *k, const char *why) {
    if (InterlockedExchange(&k->dead, 1)) return 0;
    hlib_logf("%s: off for this game: %s", k->ready ? k->name : "a module", why);
    lock_died(k, k->ready ? k->module : -1, why); /* a lock not made yet names no module */
    return 1;
}

int hlib_chunk_newer(HlibLock *k, const char *name, int version, int max) {
    if (version <= max) return 0;
    hlib_logf("%s: the save's block is version %d, newer than this library; the module stays off", name, version);
    if (0 == InterlockedExchange(&k->dead, 1)) lock_died(k, k->ready ? k->module : -1, "a save block newer than this library");
    return 1;
}

static LONG64 qpc(void) {
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    return t.QuadPart;
}

static void meter(HlibLock *k, LONG64 t0, LONG64 t1) {
    LONG64 inside = qpc() - t1;
    InterlockedIncrement64(&k->calls);
    InterlockedAdd64(&k->inside, inside);
    InterlockedAdd64(&k->wait, t1 - t0);
    if (inside > k->max) k->max = inside; /* a lost race only loses a maximum */
}

/* One log line per period: the busiest modules since the last one (perf_log=0: none; each client's own). */
void core_perf_report(int seconds) {
    HlibPerfRow rows[MAX_METERED];
    int n = 0;
    if (!s_qpf) {
        LARGE_INTEGER f;
        QueryPerformanceFrequency(&f);
        s_qpf = f.QuadPart ? f.QuadPart : 1;
    }
    for (int i = 0; i < s_nmetered && i < MAX_METERED; i++) {
        HlibLock *k = s_metered[i];
        if (!k) continue;
        rows[n].name = k->name;
        rows[n].calls = InterlockedExchange64(&k->calls, 0);
        rows[n].inside_us = InterlockedExchange64(&k->inside, 0) * 1000000 / s_qpf;
        rows[n].wait_us = InterlockedExchange64(&k->wait, 0) * 1000000 / s_qpf;
        rows[n].max_us = InterlockedExchange64(&k->max, 0) * 1000000 / s_qpf;
        n++;
    }
    char line[1000];
    if (hlib_perf_line(rows, n, 8, 1000, seconds, line, sizeof(line))) hlib_log(line);
    hlib_dispatch_budget(seconds);
}

/* The session ends kept for the lock, run by its holder before its own work. A producer stores the key in a free slot
   and only then sets `pending`, so a holder that cleared the flag meanwhile finds the key on the next entry. */
static void run_ends(HlibLock *k) {
    if (!k->pending) return;
    InterlockedExchange(&k->pending, 0);
    for (int i = 0; i < HLIB_LOCK_ENDS; i++) {
        void *key = InterlockedExchangePointer(&k->ends[i], NULL);
        if (key && k->end_fn) hlib_guarded(k->name, (HlibThunk)k->end_fn, key);
    }
}

void hlib_locked_end(HlibLock *k, HlibSessionFn fn, void *key) {
    if (!k->ready || !key) return;
    InterlockedExchangePointer((void *volatile *)(void *)&k->end_fn, (void *)fn);
    if (TryEnterCriticalSection(&k->cs)) {
        __try {
            run_ends(k);
            hlib_guarded(k->name, (HlibThunk)fn, key);
        } __finally {
            LeaveCriticalSection(&k->cs);
        }
        return;
    }
    for (int i = 0; i < HLIB_LOCK_ENDS; i++) { /* another thread holds it: its next entry runs the end */
        if (NULL == InterlockedCompareExchangePointer(&k->ends[i], key, NULL)) {
            InterlockedExchange(&k->pending, 1);
            return;
        }
    }
    hlib_logf("%s: too many session ends at once, one is dropped", k->name);
}

int hlib_locked(HlibLock *k, const char *site, HlibThunk fn, void *ctx) {
    int ok = 0;
    if (!core_lc_lock_open(k)) return 0; /* with the switch lifecycle off: ready and not dead, as before */
    LONG64 t0 = qpc();
    EnterCriticalSection(&k->cs);
    LONG64 t1 = qpc();
    __try {
        run_ends(k);
        ok = hlib_guarded(site, fn, ctx);
    } __finally {
        meter(k, t0, t1);
        LeaveCriticalSection(&k->cs);
    }
    if (!ok && 0 == InterlockedExchange(&k->dead, 1)) {
        hlib_logf("%s: off for this game after a fault in %s", k->name, site);
        lock_died(k, k->module, site);
    }
    return ok;
}

typedef struct {
    HlibScriptFn fn;
    void *L;
    int n;
} ScriptCall;

static void script_run(void *p) {
    ScriptCall *c = (ScriptCall *)p;
    c->n = c->fn(c->L);
}

static int off_answer(void *L, HlibOffAnswer off) {
    if (off == HLIB_OFF_FLAG) return hlib_lua_pushbool(L, 0);
    if (off == HLIB_OFF_TEXT) return hlib_lua_pushstring(L, "", 0);
    return hlib_lua_pushnumber(L, 0);
}

int hlib_locked_script(HlibLock *k, HlibScriptFn fn, void *L, HlibOffAnswer off) {
    ScriptCall c = {fn, L, 0};
    char site[48];
    int ok = 0;
    if (!core_lc_lock_open(k)) return off_answer(L, off);
    hlib_format(site, sizeof(site), "%s script", k->name);
    LONG64 t0 = qpc();
    EnterCriticalSection(&k->cs);
    LONG64 t1 = qpc();
    __try {
        run_ends(k);
        ok = hlib_guarded(site, script_run, &c);
    } __finally {
        meter(k, t0, t1);
        LeaveCriticalSection(&k->cs);
    }
    if (ok) {
        k->faults = 0;
        return c.n;
    }
    if (InterlockedIncrement(&k->faults) >= HLIB_SCRIPT_MUTE_AFTER && 0 == InterlockedExchange(&k->dead, 1)) {
        hlib_logf("%s: off for this game after %d script faults in a row (last in %s)", k->name, HLIB_SCRIPT_MUTE_AFTER, site);
        lock_died(k, k->module, site);
    }
    return off_answer(L, off);
}
